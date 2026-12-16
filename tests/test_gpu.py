"""Choix GPU/CPU sûr (src/gpu.py) : essai isolé, repli CPU, reprise sur CPU en cours de fit."""

import numpy as np
import pandas as pd
import pytest

from src import gpu, horaire_v2


@pytest.fixture(autouse=True)
def cache_vide(monkeypatch):
    monkeypatch.setattr(gpu, "_cache", {})


def test_sans_gpu_tout_sur_cpu(monkeypatch):
    monkeypatch.setattr(gpu, "gpu_visible", lambda: False)
    assert gpu.device_xgb() == "cpu"
    assert gpu.device_torch() == "cpu"


def test_essai_qui_tue_le_processus_donne_un_echec():
    ok, motif = gpu._essai("import os; os.abort()")
    assert not ok and "code de retour" in motif


def test_essai_reussi_meme_si_python_plante_en_sortant():
    # Cas Windows (src/cv.py) : le calcul GPU a réussi, seul l'arrêt de Python plante.
    ok, _ = gpu._essai("import os; print('ESSAI_GPU_OK', flush=True); os._exit(3)")
    assert ok


def test_essai_bloque_expire(monkeypatch):
    monkeypatch.setattr(gpu, "DELAI_ESSAI_S", 1)
    ok, motif = gpu._essai("import time; time.sleep(30)")
    assert not ok and "sans réponse" in motif


def test_gpu_visible_mais_essai_rate_repli_cpu_une_seule_fois(monkeypatch):
    appels = []
    monkeypatch.setattr(gpu, "gpu_visible", lambda: True)
    monkeypatch.setattr(gpu, "_essai", lambda code: appels.append(code) or (False, "cuMemCreate"))
    with pytest.warns(RuntimeWarning, match="cuMemCreate"):
        assert gpu.device_xgb() == "cpu"
    assert gpu.device_xgb() == "cpu"     # résultat gardé : pas de second essai
    assert len(appels) == 1


def test_gpu_visible_et_essai_reussi(monkeypatch):
    monkeypatch.setattr(gpu, "gpu_visible", lambda: True)
    monkeypatch.setattr(gpu, "_essai", lambda code: (True, ""))
    assert gpu.device_xgb() == "cuda"
    assert gpu.device_torch() == "cuda"


def test_horaire_v2_reprend_sur_cpu_si_le_gpu_echoue_en_cours_de_fit(monkeypatch):
    xgb = pytest.importorskip("xgboost")
    vrai_fit = xgb.XGBRegressor.fit
    devices = []

    def fit_espion(self, *a, **k):
        devices.append(self.get_params()["device"])
        if self.get_params()["device"] == "cuda":
            raise xgb.core.XGBoostError("CUDA driver error: cuMemCreate")
        return vrai_fit(self, *a, **k)

    monkeypatch.setattr(xgb.XGBRegressor, "fit", fit_espion)
    m = horaire_v2.ModeleHoraireV2(moteur="xgb", hp={"n_estimators": 3})
    m.moteur_, m.device_ = "xgb", "cuda"
    X = pd.DataFrame({"a": np.linspace(0, 1, 50), "b": np.linspace(1, 0, 50)})
    with pytest.warns(RuntimeWarning, match="reprise sur CPU"):
        modele = m._ajuster(X, np.linspace(0, 1, 50), None)
    assert devices == ["cuda", "cpu"] and m.device_ == "cpu"
    assert gpu._cache["xgboost"] == "cpu"
    assert np.isfinite(m._predire(modele, X)).all()


def test_horaire_v2_erreur_sur_cpu_non_masquee(monkeypatch):
    xgb = pytest.importorskip("xgboost")

    def fit_casse(self, *a, **k):
        raise ValueError("données invalides")

    monkeypatch.setattr(xgb.XGBRegressor, "fit", fit_casse)
    m = horaire_v2.ModeleHoraireV2(moteur="xgb")
    m.moteur_, m.device_ = "xgb", "cpu"
    with pytest.raises(ValueError, match="données invalides"):
        m._ajuster(pd.DataFrame({"a": [0.0, 1.0]}), np.array([0.0, 1.0]), None)


def test_reseau_reprend_sur_cpu_si_le_gpu_echoue(monkeypatch):
    pytest.importorskip("torch")
    from src import reseau
    monkeypatch.setattr(reseau, "HP", {**reseau.HP, "epoques": 1, "largeur": 8})
    r = reseau.ReseauHoraire()
    r.hp, r.device_ = dict(reseau.HP), "cuda"
    vrai = r._entrainer_sur
    devices = []

    def espion(Z, dh, H, dev):
        devices.append(dev)
        if dev == "cuda":
            raise RuntimeError("CUDA error: no kernel image is available for execution on the device")
        return vrai(Z, dh, H, dev)

    monkeypatch.setattr(r, "_entrainer_sur", espion)
    rng = np.random.default_rng(0)
    Z = rng.normal(size=(40, 48, 6)).astype("float32")
    H = rng.random((40, 24))
    with pytest.warns(RuntimeWarning, match="reprise sur CPU"):
        net = r._entrainer(Z, H.sum(axis=1), H)
    assert devices == ["cuda", "cpu"] and r.device_ == "cpu"
    p = r._predire(net, Z)
    assert p.shape == (40, 24) and np.isfinite(p).all()
