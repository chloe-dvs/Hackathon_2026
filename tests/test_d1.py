"""Version D1 : modèle horaire v2, poids des années anciennes, ensemble de boostings, réseau horaire."""

import numpy as np
import pandas as pd
import pytest

from src import horaire_v2
from src.ensemble import Ensemble
from src.model import Model
from tests.test_data import write_kit_dir


@pytest.fixture
def kit_d1(tmp_path):
    train, test = tmp_path / "train", tmp_path / "test"
    write_kit_dir(train, [(1, "StationA"), (2, "StationB"), (3, "StationC"), (6, "StationF")],
                  pd.date_range("2017-12-20", "2018-01-10"))
    write_kit_dir(test, [(4, "StationD"), (5, "StationE")], pd.date_range("2026-01-01", "2026-01-10"),
                  with_target=False, sep=",")
    return train, test


def test_elevation_solaire_jour_et_nuit():
    t = pd.Series(pd.to_datetime(["2025-06-21 12:30", "2025-06-21 00:30", "2025-12-21 12:30"]))
    el = horaire_v2.elevation_solaire(np.full(3, 45.0), np.full(3, 0.0), t)
    assert 65 < el[0] < 70          # midi solaire au solstice d'été, 45° N : environ 68,4°
    assert el[1] < -15              # minuit
    assert 18 < el[2] < 24          # solstice d'hiver : environ 21,6°


def test_table_v2_ne_traverse_pas_les_trous():
    dt = pd.DatetimeIndex(list(pd.date_range("2023-12-31 20:00", periods=4, freq="h"))
                          + list(pd.date_range("2025-01-01 01:00", periods=4, freq="h")))
    hourly = pd.DataFrame({"station_id": 1, "datetime": dt, "date": (dt - pd.Timedelta(hours=1)).normalize(),
                           "t": 5.0, "u": np.arange(8) * 10.0, "rr": 1.0, "i5": 4.0})
    jours = pd.DataFrame({"station_id": 1, "date": pd.to_datetime(["2023-12-31", "2025-01-01"]),
                          "latitude": 45.0, "longitude": 2.0})
    x = horaire_v2.table_v2(hourly, jours)
    apres_trou = 4                                            # première heure de 2025
    assert np.isnan(x.loc[apres_trou, "u_m1"])                  # pas de décalage à travers le trou
    assert x.loc[apres_trou, "rr_24h"] == pytest.approx(1.0)    # cumul repart à zéro
    assert x.loc[3, "rr_av3h"] == pytest.approx(1.0)            # cumul vers l'avant coupé au trou


def test_poids_anciens_applique_avant_2019():
    m = Model(poids_anciens=0.3)
    assert m._poids_annees(np.array([2015, 2018, 2019, 2025])).tolist() == [0.3, 0.3, 1.0, 1.0]
    assert Model()._poids_annees(np.array([2015, 2019])).tolist() == [0.5, 1.0]   # défaut D1
    assert Model(poids_anciens=1.0)._poids_annees(np.array([2015])).tolist() == [1.0]


def test_ensemble_mediane():
    class Cst:
        def __init__(self, v): self.v = v
        def fit(self, X, y, sample_weight=None): return self
        def predict(self, X): return np.full(len(X), self.v)
    e = Ensemble(Cst(1.0), membres=())
    e.modeles_ = [("a", Cst(5.0)), ("b", Cst(2.0))]
    assert e.predict(pd.DataFrame({"x": [0.0, 1.0]})).tolist() == [2.0, 2.0]


def test_d1_complet_fit_predict(kit_d1):
    pytest.importorskip("torch")
    train, test = kit_d1
    m = Model(use_reseau_horaire=True, poids_anciens=0.5).fit(str(train))
    assert isinstance(m.horaire_, horaire_v2.ModeleHoraireV2)
    assert m.ensemble_ is not None and {"nn_somme", "hor_somme"} <= set(m.feature_names_)
    out = m.predict(str(test))
    assert len(out) == 2 * 10 and out["dh"].between(0, 24).all()


def test_d1_desactivable(kit_d1):
    train, _ = kit_d1
    m = Model(use_horaire_v2=False, use_ensemble=False).fit(str(train))
    assert m.ensemble_ is None and not isinstance(m.horaire_, horaire_v2.ModeleHoraireV2)


def test_reglages_horaire_et_plis_par_params(kit_d1, monkeypatch):
    """D3 : n_plis, passe 2 et hyperparamètres XGBoost de l'horaire v2 réglables par --params ;
    défauts = D1 (aucune surcharge, 4 plis, passe 2 active)."""
    assert Model()._hp_horaire() == {}
    assert Model(horaire_n_estimators=700, horaire_learning_rate=0.08)._hp_horaire() == {
        "n_estimators": 700, "learning_rate": 0.08}
    vus = {}
    vrai_init = horaire_v2.ModeleHoraireV2.__init__

    def espion(self, *a, **k):
        vus.update(k)
        vrai_init(self, *a, **k)
    monkeypatch.setattr(horaire_v2.ModeleHoraireV2, "__init__", espion)
    train, _ = kit_d1
    Model(use_ensemble=False, use_reseau_horaire=False).fit(train)
    assert vus["n_plis"] == 4 and vus["passe2"] is True and vus["hp"] is None
    Model(use_ensemble=False, use_reseau_horaire=False, n_plis_horaire=3, horaire_passe2=False,
          horaire_n_estimators=6).fit(train)
    assert vus["n_plis"] == 3 and vus["passe2"] is False and vus["hp"] == {"n_estimators": 6}


def test_repli_hgb_traduit_n_estimators():
    m = horaire_v2.ModeleHoraireV2(moteur="hgb", hp={"n_estimators": 3, "learning_rate": 0.2,
                                                     "max_leaves": 7})
    m.moteur_ = "hgb"
    X = pd.DataFrame({"a": np.arange(40.0)})
    est = m._ajuster(X, (np.arange(40) % 2).astype(float), None)
    assert est.max_iter == 3 and est.learning_rate == 0.2


def test_hr_plafond_ecrete_u_et_defaut_inchange(kit_d1):
    from src.data import RawData
    raw = RawData(daily=pd.DataFrame({"um": [80.0, 99.0], "ux": [100.0, 96.0], "un": [50.0, 97.0]}),
                  hourly=pd.DataFrame({"u": [100.0, 94.0, np.nan]}))
    assert Model().ecreter_hr(raw) is raw                       # défaut D1 : aucun effet
    e = Model(hr_plafond=95).ecreter_hr(raw)
    assert e.hourly["u"].tolist()[:2] == [95.0, 94.0] and np.isnan(e.hourly["u"].iloc[2])
    assert e.daily["ux"].tolist() == [95.0, 95.0] and e.daily["um"].tolist() == [80.0, 95.0]
    assert raw.hourly["u"].iloc[0] == 100.0                      # l'original n'est pas modifié
    train, test = kit_d1
    pred = Model(hr_plafond=95, use_ensemble=False, use_reseau_horaire=False).fit(train).predict(test)
    assert pred["dh"].between(0, 24).all()


def test_moyenne_de_graines(kit_d1):
    train, test = kit_d1
    params = dict(use_reseau_horaire=False, use_ensemble=False)
    m = Model(n_graines=3, random_state=7, **params).fit(str(train))
    assert [g.random_state for g in m.graines_] == [7, 8, 9]
    assert all(g.n_graines == 1 and g.graines_ is None for g in m.graines_)
    out = m.predict(str(test))
    seules = [g.predict(str(test))["dh"].to_numpy() for g in m.graines_]
    np.testing.assert_allclose(out["dh"].to_numpy(), np.mean(seules, axis=0))
    assert Model(**params).fit(str(train)).graines_ is None    # défaut : un seul modèle


def test_reseau_canaux_d1(kit_d1, monkeypatch):
    """reseau_canaux_d1=True redonne au réseau les deux canaux de régime du D1 soumis (avant la PR #63)."""
    from src import reseau

    vus = []

    class Faux:
        def __init__(self, **kw):
            vus.append(kw)

        def fit_hors_pli(self, hourly, X):
            raise RuntimeError("stop")

    monkeypatch.setattr(reseau, "_torch", lambda: None)
    monkeypatch.setattr(reseau, "ReseauHoraire", Faux)
    train, _ = kit_d1
    for d1 in (False, True):
        with pytest.raises(RuntimeError, match="stop"):
            Model(use_rupture_continue=False, use_ensemble=False, reseau_canaux_d1=d1).fit(str(train))
    assert (vus[0]["regime"], vus[0]["rupture_continue"]) == (True, False)
    assert (vus[1]["regime"], vus[1]["rupture_continue"]) == (True, True)
    assert reseau.canaux_actifs(True, True)[-2:] == ["regime_post2018", "regime_part_reseau"]


def test_table_v2_gel():
    """horaire_gel : indicatrices de gel et de givre, NaN si l'entrée manque, absentes par défaut."""
    dt = pd.date_range("2024-01-01 01:00", periods=6, freq="h")
    hourly = pd.DataFrame({"station_id": 1, "datetime": dt, "date": (dt - pd.Timedelta(hours=1)).normalize(),
                           "t": [3.0, 0.5, -0.5, -2.0, np.nan, 1.0], "u": [80, 96, 97, 90, 98, 99.0],
                           "rr": 0.0, "i5": [2.0, -0.2, -1.0, -3.0, -1.0, np.nan]})
    jours = pd.DataFrame({"station_id": 1, "date": pd.to_datetime(["2024-01-01"]), "latitude": 45.0,
                          "longitude": 2.0})
    assert "gel_t" not in horaire_v2.table_v2(hourly, jours).columns
    x = horaire_v2.table_v2(hourly, jours, gel=True)
    np.testing.assert_array_equal(x["gel_t"].to_numpy()[:4], [0, 0, 1, 1])
    np.testing.assert_array_equal(x["givre"].to_numpy()[:4], [0, 0, 1, 0])
    assert np.isnan(x.loc[4, "gel_t"]) and np.isnan(x.loc[5, "gel_i5"])
    assert x.loc[3, "gel_t_6h"] == 2 and x.loc[4, "gel_t_6h"] == 2   # NaN compté 0 dans les cumuls


def test_horaire_gel_passe_au_modele(kit_d1, monkeypatch):
    vus = {}
    vrai_init = horaire_v2.ModeleHoraireV2.__init__

    def espion(self, *a, **k):
        vus.update(k)
        vrai_init(self, *a, **k)
    monkeypatch.setattr(horaire_v2.ModeleHoraireV2, "__init__", espion)
    train, test = kit_d1
    Model(use_ensemble=False, use_reseau_horaire=False).fit(train)
    assert vus["gel"] is False
    m = Model(use_ensemble=False, use_reseau_horaire=False, horaire_gel=True).fit(train)
    assert vus["gel"] is True and "givre_24h" in m.horaire_.colonnes_
    assert m.predict(test)["dh"].between(0, 24).all()
