"""Model(use_transitions=True) : variables tr_* d'AS1 (src/transitions.py) et mélange avec la médiane tr_med."""

import numpy as np
import pandas as pd
import pytest

from src import transitions
from src.data import TARGET, add_blocks, read_dir
from src.model import Model
from tests.test_data import write_kit_dir

PETIT = {"n_estimators": 5, "max_leaves": 7}
D3_1G = {"use_rupture_continue": False, "use_glissant": False, "n_graines": 1, "reseau_canaux_d1": True}
BASE = {**D3_1G, "use_ensemble": False, "use_reseau_horaire": False, "n_plis_horaire": 2,
        "use_melange_as1": False, "use_hiver": False}
AS1 = {**BASE, "use_transitions": True, "n_plis_transitions": 2}


@pytest.fixture
def kit(tmp_path):
    train, test = tmp_path / "train", tmp_path / "test"
    write_kit_dir(train, [(1, "StationA"), (2, "StationB"), (3, "StationC")], pd.date_range("2025-01-01", "2025-01-08"))
    write_kit_dir(test, [(4, "StationD")], pd.date_range("2026-01-01", "2026-01-04"), with_target=False, sep=",")
    return str(train), str(test)


@pytest.fixture(autouse=True)
def xgb_leger(monkeypatch):
    monkeypatch.setattr(transitions, "HP_AS1", PETIT)
    monkeypatch.setattr("src.gpu.device_xgb", lambda: "cpu")


def _test_frame(m: Model, test_dir: str):
    raw = m.ecreter_hr(read_dir(test_dir, for_training=False))
    return add_blocks(raw, m._blocks()).drop(columns=[TARGET], errors="ignore"), raw.hourly


def test_inactif_par_defaut_et_desactivable(kit):
    assert Model().use_transitions is False and Model().poids_transitions == 0.5   # D3 reste la version retenue (17/12)
    m = Model(**BASE, use_transitions=False).fit(kit[0])
    assert m.transitions_ is None
    assert not set(transitions.COLONNES_JOUR) & set(m.feature_names_)


def test_poids_nul_reproduit_as1_empile(kit):
    as1 = pytest.importorskip("experiments.as1.as1")   # script des mesures de la nuit du 16 au 17/12
    ref = as1.ModelAS1(**BASE, transitions_n_plis=2).fit(kit[0])
    m = Model(**AS1, poids_transitions=0.0).fit(kit[0])
    assert m.feature_names_ == ref.feature_names_
    assert set(transitions.COLONNES_JOUR) <= set(m.feature_names_)
    assert np.allclose(m.predict(kit[1])["dh"], ref.predict(kit[1])["dh"])


def test_melange_avec_la_mediane(kit):
    m = Model(**AS1, poids_transitions=0.5).fit(kit[0])
    X, hourly = _test_frame(m, kit[1])
    melange = m.predict_frame(X, hourly=hourly)
    m.poids_transitions = 0.0
    journalier = m.predict_frame(X, hourly=hourly)
    med = transitions.joindre(X, m.transitions_.variables(hourly, X))["tr_med"].to_numpy()
    assert not np.isnan(med).any()
    assert np.allclose(melange, np.clip(0.5 * journalier + 0.5 * med, 0, 24))
    assert not np.allclose(melange, journalier)


def test_jour_sans_heures_garde_le_journalier(kit):
    m = Model(**AS1, poids_transitions=0.5).fit(kit[0])
    X, hourly = _test_frame(m, kit[1])
    jour = X["date"].iloc[1]
    sans = hourly[hourly["date"] != jour]
    med = transitions.joindre(X, m.transitions_.variables(sans, X))["tr_med"].to_numpy()
    assert np.isnan(med[1]) and not np.isnan(med[[0, 2, 3]]).any()
    melange = m.predict_frame(X, hourly=sans)
    m.poids_transitions = 0.0
    journalier = m.predict_frame(X, hourly=sans)
    assert melange[1] == pytest.approx(journalier[1])
    assert np.allclose(melange[[0, 2, 3]], np.clip(0.5 * journalier[[0, 2, 3]] + 0.5 * med[[0, 2, 3]], 0, 24))


def test_graines_ont_chacune_leurs_transitions(kit):
    m = Model(**{**AS1, "n_graines": 2}).fit(kit[0])
    assert m.transitions_ is None and len(m.graines_) == 2
    assert all(g.transitions_ is not None and g.poids_transitions == 0.5 for g in m.graines_)
    X, hourly = _test_frame(m, kit[1])
    attendu = np.mean([g.predict_frame(X, hourly=hourly) for g in m.graines_], axis=0)
    assert np.allclose(m.predict_frame(X, hourly=hourly), attendu)


def test_demande_les_heures(kit):
    raw = read_dir(kit[0], for_training=True)
    m = Model(**{**AS1, "use_horaire": False, "use_nettoyage": False})
    df = add_blocks(raw, m._blocks()).dropna(subset=[TARGET])
    with pytest.raises(ValueError, match="use_transitions"):
        m.fit_frame(df.drop(columns=[TARGET]), df[TARGET], hourly=None)


def test_hyperparametres_des_transitions(kit):
    m = Model(**AS1, hp_transitions={"n_estimators": 3}).fit(kit[0])
    assert m.transitions_.modele_.get_params()["n_estimators"] == 3
    assert Model(**AS1).fit(kit[0]).transitions_.modele_.get_params()["n_estimators"] == PETIT["n_estimators"]


def test_composantes_du_csv_integre(kit):
    from experiments.as1 import csv_integre
    m = Model(**{**AS1, "n_graines": 2}).fit(kit[0])
    X, hourly = _test_frame(m, kit[1])
    journalier, med = csv_integre.composantes(m, X, hourly)
    assert all(g.poids_transitions == 0.5 for g in m.graines_)
    assert np.allclose(m.predict_frame(X, hourly=hourly), csv_integre.melanger(journalier, med, 0.5))


def test_poids_des_annees_des_transitions():
    annees = np.array([2016, 2018, 2019, 2020, 2022])
    assert np.allclose(Model(**AS1)._poids_transitions()(annees), [0.5, 0.5, 1, 1, 1])   # ceux de D3
    m = Model(**AS1, poids_anciens_transitions=0.25, annee_poids_plein_transitions=2021)
    assert np.allclose(m._poids_transitions()(annees), [0.25, 0.25, 0.25, 0.25, 1])
    assert Model(**AS1, poids_anciens=1.0)._poids_transitions() is None
    assert Model(**{**AS1, "poids_anciens": 1.0}, poids_anciens_transitions=0.5)._poids_transitions() is not None
