"""AS1 (experiments/as1/as1.py) : loi du nombre d'heures mouillées et modèle à deux états."""

from math import comb

import numpy as np
import pandas as pd
import pytest

from experiments.as1 import as1
from src import transitions
from src.data import read_dir
from tests.test_data import write_kit_dir


def test_loi_independante_est_binomiale():
    p = 0.3
    A = np.full((1, 24), p)
    loi = as1.loi_du_jour(A, A.copy(), A.copy(), A.copy())   # a = b : heures indépendantes
    attendu = [comb(24, k) * p ** k * (1 - p) ** (24 - k) for k in range(25)]
    assert loi[0] == pytest.approx(attendu, abs=1e-9)
    assert loi.sum() == pytest.approx(1.0)


def test_persistance_et_jour_manquant():
    A = np.vstack([np.full(24, 1.0), np.full(24, np.nan)])   # mouillé reste mouillé ; 2e jour sans heures
    B = np.vstack([np.full(24, 1.0), np.full(24, np.nan)])   # sec devient mouillé
    vide = np.full((2, 24), np.nan)
    loi = as1.loi_du_jour(A, B, vide, vide)
    assert loi[0, 24] == pytest.approx(1.0)
    assert np.isnan(loi[1]).all()
    r = as1.resumer(loi)
    assert r[0].tolist() == pytest.approx([24.0, 24.0, 0.0, 1.0, 24.0, 24.0])
    assert np.isnan(r[1]).all()


def test_mediane_d_une_loi_a_deux_bosses():
    loi = np.zeros((1, 25))
    loi[0, 0], loi[0, 20] = 0.55, 0.45
    med = as1.resumer(loi)[0, as1.COLONNES_JOUR.index("tr_med")]
    moy = as1.resumer(loi)[0, as1.COLONNES_JOUR.index("tr_moy")]
    assert med == 0.0 and moy == pytest.approx(9.0)   # la médiane garde le jour sec, l'espérance non


def test_creneau_retrouve_l_heure_du_kit():
    heure = np.arange(1, 25)
    x = pd.DataFrame({"h_sin": np.sin(2 * np.pi * (heure % 24) / 24), "h_cos": np.cos(2 * np.pi * (heure % 24) / 24)})
    assert as1._creneau(x).tolist() == heure.tolist()


@pytest.fixture
def kit_as1(tmp_path):
    train, test = tmp_path / "train", tmp_path / "test"
    write_kit_dir(train, [(1, "StationA"), (2, "StationB"), (3, "StationC")], pd.date_range("2025-01-01", "2025-01-08"))
    write_kit_dir(test, [(4, "StationD")], pd.date_range("2026-01-01", "2026-01-04"), with_target=False, sep=",")
    return train, test


def test_ajustement_hors_pli_et_prediction_sans_h(kit_as1, monkeypatch):
    monkeypatch.setattr(transitions, "HP_AS1", {"n_estimators": 5, "max_leaves": 7})
    monkeypatch.setattr("src.gpu.device_xgb", lambda: "cpu")
    raw = read_dir(kit_as1[0], for_training=True)
    m = as1.ModeleTransitions(n_plis=3)
    var = m.fit_hors_pli(raw.hourly, raw.daily)
    assert len(var) == len(raw.daily) and list(var.columns) == as1.COLONNES_JOUR
    assert var["tr_moy"].between(0, 24).all() and var["tr_p0"].between(0, 1).all()
    test = read_dir(kit_as1[1], for_training=False)
    pred = m.variables(test.hourly.assign(h=99.0), test.daily)   # h du test jamais lue
    pred_sans_h = m.variables(test.hourly.drop(columns=["h"]), test.daily)
    assert np.allclose(pred.to_numpy(), pred_sans_h.to_numpy(), equal_nan=True)
    X = as1.joindre(test.daily, pred)
    assert X[as1.COLONNES_JOUR].notna().all().all()


def test_model_as1_empile_bout_en_bout(kit_as1, monkeypatch):
    monkeypatch.setattr(transitions, "HP_AS1", {"n_estimators": 5, "max_leaves": 7})
    monkeypatch.setattr("src.gpu.device_xgb", lambda: "cpu")
    params = {**as1.D3_1G, "use_ensemble": False, "use_reseau_horaire": False, "n_plis_horaire": 2,
              "transitions_n_plis": 2, "n_graines": 2}
    m = as1.ModelAS1(**params).fit(str(kit_as1[0]))
    assert all(isinstance(g, as1.ModelAS1) and g.as1_transitions_ is not None for g in m.graines_)
    assert all(c in g.feature_names_ for g in m.graines_ for c in as1.COLONNES_JOUR)
    pred = m.predict(str(kit_as1[1]))
    assert len(pred) == 4 and pred["dh"].between(0, 24).all()
