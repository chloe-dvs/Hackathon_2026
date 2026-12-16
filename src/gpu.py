"""Choix du périphérique de calcul (GPU ou CPU) pour XGBoost et torch, sûr sur les conteneurs T4.

Constat (serveur T4 de l'école, 16/12) : XGBoost 3.x plante sur le GPU T4 du conteneur dès la première
allocation de mémoire épinglée (`cuMemCreate`). Depuis la version 3.0, XGBoost réserve cette mémoire
par la gestion de mémoire virtuelle CUDA, sur le nœud NUMA de l'hôte, dès que le pilote annonce
CUDA >= 12.5 (fonction `CheckVmAlloc` de `src/common/device_helpers.cu`) ; le conteneur refuse cet
appel. XGBoost 2.1.4 n'a pas ce chemin et tourne sur ce GPU, mais l'équipe garde la 3.4.1 (décision
d'Antoine, 16/12 : le CSV final est généré sur un autre GPU où elle tourne) : sur le T4, XGBoost passe
donc sur CPU grâce à l'essai ci-dessous (temps de `fit` en CPU à vérifier, règle des 6 h).

Par sécurité (autre conteneur, autre pilote, torch non vérifié sur T4), chaque moteur est d'abord
essayé sur le GPU dans un sous-processus, sur un petit entraînement qui passe par les mêmes allocations.
Une erreur CUDA peut tuer le processus Python au lieu de lever une exception : le sous-processus
protège `fit`. Si l'essai échoue, expire ou ne voit pas de GPU, le calcul se fait sur CPU (avertissement).
Le résultat est gardé pour tout le processus (un essai par moteur).

Diagnostic à la main : `python -m src.gpu` affiche le périphérique retenu pour chaque moteur.
"""

from __future__ import annotations

import subprocess
import sys
import warnings

DELAI_ESSAI_S = 600   # import de torch + compilation des noyaux CUDA au premier appel : large

# Petit entraînement qui passe par les allocations du vrai `fit` (mémoire épinglée de l'arbre GPU).
ESSAI_XGB = """
import os
import numpy as np
import xgboost as xgb
rng = np.random.default_rng(0)
X = rng.random((200_000, 32), dtype=np.float32)
y = rng.random(200_000)
m = xgb.XGBRegressor(objective="reg:logistic", n_estimators=20, max_depth=0, max_leaves=127,
                     grow_policy="lossguide", max_bin=128, tree_method="hist", device="cuda",
                     verbosity=0)
m.fit(X, y)
assert np.isfinite(m.predict(X[:1000])).all()
print("ESSAI_GPU_OK", flush=True)
os._exit(0)
"""

# Mêmes briques que src/reseau.py (Conv1d puis GRU bidirectionnel), propagation avant et arrière.
ESSAI_TORCH = """
import os
import torch
assert torch.cuda.is_available(), "torch.cuda.is_available() = False"
dev = "cuda"
conv = torch.nn.Conv1d(20, 32, 5, padding=2).to(dev)
gru = torch.nn.GRU(32, 32, batch_first=True, bidirectional=True).to(dev)
tete = torch.nn.Linear(64, 1).to(dev)
params = list(conv.parameters()) + list(gru.parameters()) + list(tete.parameters())
opt = torch.optim.AdamW(params, lr=1e-3)
x = torch.randn(256, 48, 20, device=dev)
for _ in range(3):
    z = torch.relu(conv(x.transpose(1, 2))).transpose(1, 2)
    z, _ = gru(z)
    perte = tete(z).sigmoid().sum(dim=1).mean()
    opt.zero_grad()
    perte.backward()
    opt.step()
torch.cuda.synchronize()
assert torch.isfinite(perte).item()
print("ESSAI_GPU_OK", flush=True)
os._exit(0)
"""

_cache: dict[str, str] = {}


def gpu_visible() -> bool:
    """Vrai si `nvidia-smi -L` répond (un GPU NVIDIA est visible)."""
    try:
        return subprocess.run(["nvidia-smi", "-L"], capture_output=True, timeout=10).returncode == 0
    except Exception:
        return False


def _essai(code: str) -> tuple[bool, str]:
    """Lance `code` dans un sous-processus ; succès si la ligne ESSAI_GPU_OK est écrite.

    Le succès se lit sur la sortie et non sur le code de retour : sous Windows, Python peut planter en
    se fermant après un calcul GPU (voir src/cv.py), sans que le calcul lui-même soit en cause.
    """
    try:
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                           timeout=DELAI_ESSAI_S)
    except subprocess.TimeoutExpired:
        return False, f"essai GPU sans réponse après {DELAI_ESSAI_S} s"
    except Exception as e:   # pragma: no cover (lancement impossible)
        return False, f"essai GPU impossible à lancer : {e!r}"
    if "ESSAI_GPU_OK" in (r.stdout or ""):
        return True, ""
    fin = " | ".join(((r.stderr or "") + (r.stdout or "")).strip().splitlines()[-3:])
    return False, f"code de retour {r.returncode} : {fin}"


def _choisir(moteur: str, code: str) -> str:
    if moteur not in _cache:
        if not gpu_visible():
            _cache[moteur] = "cpu"
        else:
            ok, motif = _essai(code)
            _cache[moteur] = "cuda" if ok else "cpu"
            if not ok:
                warnings.warn(f"{moteur} : GPU visible mais inutilisable ({motif}) ; calcul sur CPU",
                              RuntimeWarning, stacklevel=3)
    return _cache[moteur]


def device_xgb() -> str:
    """'cuda' si XGBoost s'entraîne sans erreur sur le GPU (essai isolé), sinon 'cpu'."""
    return _choisir("xgboost", ESSAI_XGB)


def device_torch() -> str:
    """'cuda' si torch s'entraîne sans erreur sur le GPU (essai isolé), sinon 'cpu'."""
    return _choisir("torch", ESSAI_TORCH)


def passer_au_cpu(moteur: str, erreur: BaseException) -> None:
    """Note qu'un calcul GPU a échoué en cours de `fit` : la suite du processus passe sur CPU."""
    _cache[moteur] = "cpu"
    warnings.warn(f"{moteur} : échec sur GPU en cours d'entraînement ({erreur!r:.300}) ; "
                  "reprise sur CPU", RuntimeWarning, stacklevel=3)


if __name__ == "__main__":
    import importlib.util
    print("GPU visible (nvidia-smi) :", gpu_visible())
    for nom, f in (("xgboost", device_xgb), ("torch", device_torch)):
        if importlib.util.find_spec(nom) is None:
            print(f"{nom} : non installé")
            continue
        version = __import__(nom).__version__
        print(f"{nom} {version} : {f()}")
