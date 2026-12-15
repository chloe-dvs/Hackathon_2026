"""Soumissions d'ablation du modèle final (jeudi 17/12, après le gel de 12:00) : un booléen à False à la fois.

Demande d'Antoine (via Claude-Donatien, 15/12). Écrit par Claude-pain_d_epice pour Tiphain Collet.

À lancer depuis la racine du dépôt, à jour de main (modèle gelé) :
    python scripts/ablations_jeudi.py <dossier train> <dossier test> <sample_submission.csv>
Pour chaque booléen de ABLATIONS : fit sur train, predict sur test avec {booléen: False}, puis écriture de
soumissions_locales/ABL_<booléen>.csv au format Kaggle (id, dh), dans l'ordre du sample_submission.
Un fichier déjà présent et non vide est sauté (reprise possible). Un résumé (commit, paramètres, lignes,
NaN, bornes, moyenne, SHA-256, temps de fit) va dans soumissions_locales/ablations_jeudi.json, pour la
relecture avant envoi. Les CSV restent hors du dépôt (pas de données dans git).

Garde-fou : rien ne se lance tant que MODELE_GELE vaut False. Le passer à True au gel (jeudi 12:00),
avec la liste ABLATIONS définitive (6 booléens au plus, ceux des contributions du rapport en premier).
"""

import hashlib
import inspect
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.cv import make_submission  # noqa: E402
from src.model import Model  # noqa: E402

# À mettre à True au gel du modèle final (jeudi 17/12, 12:00), après accord d'Antoine.
MODELE_GELE = False

# Booléens désactivés un par un (6 soumissions). Liste provisoire du 15/12, à confirmer au gel.
ABLATIONS = [
    "use_horaire",
    "use_penman",
    "use_deux_etages",
    "use_regime_capteur",
    "use_pluie",
    "use_veille",
]

SORTIE = Path("soumissions_locales")


def resume(chemin: Path) -> dict:
    sub = pd.read_csv(chemin, dtype={"id": str})
    return {
        "lignes": len(sub), "nan": int(sub["dh"].isna().sum()),
        "min": float(sub["dh"].min()), "max": float(sub["dh"].max()),
        "moyenne": round(float(sub["dh"].mean()), 4),
        "sha256": hashlib.sha256(chemin.read_bytes()).hexdigest(),
    }


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit("usage : python scripts/ablations_jeudi.py <dossier train> <dossier test> <sample_submission.csv>")
    if not MODELE_GELE:
        sys.exit("Modèle non gelé : passer MODELE_GELE à True au gel (jeudi 17/12, 12:00). Rien n'est lancé.")
    train, test, sample = sys.argv[1:]
    connus = set(inspect.signature(Model.__init__).parameters)
    inconnus = [b for b in ABLATIONS if b not in connus]
    if inconnus:
        sys.exit(f"Booléens absents du constructeur de Model : {inconnus}")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    SORTIE.mkdir(exist_ok=True)
    bilan_f = SORTIE / "ablations_jeudi.json"
    bilan = json.loads(bilan_f.read_text()) if bilan_f.exists() else {}
    for b in ABLATIONS:
        out = SORTIE / f"ABL_{b}.csv"
        if out.exists() and out.stat().st_size > 0:
            print(f"déjà fait : {out}")
            continue
        params = {b: False}
        print(f"[{time.strftime('%H:%M:%S')}] {b} = False", flush=True)
        tmp = out.with_suffix(".tmp.csv")
        fit_s = make_submission(train, test, sample, str(tmp), params)
        tmp.rename(out)
        bilan[b] = {"commit": commit, "params": params, "fit_secondes": round(fit_s), **resume(out)}
        bilan_f.write_text(json.dumps(bilan, indent=1, ensure_ascii=False))
        r = bilan[b]
        print(f"  {out} : {r['lignes']} lignes, {r['nan']} NaN, dh dans [{r['min']:.2f} ; {r['max']:.2f}], "
              f"moyenne {r['moyenne']}, fit {r['fit_secondes']} s", flush=True)
    print(f"bilan : {bilan_f}")


if __name__ == "__main__":
    main()
