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


def test_recalage_hr_identite_sur_reference_et_etire_la_queue():
    from src import recalage_hr as R
    jours = pd.date_range("2016-01-01", periods=60)
    # station « ancienne » : queue haute riche en 99-100 ; référence apprise dessus
    u_anc = np.tile([60, 92, 95, 99, 100, 100], 60 * 4)
    h = pd.DataFrame({"station_id": 1, "date": np.repeat(jours, 24), "u": u_anc.astype(float)})
    ref = R.reference(h)
    assert np.allclose(R.recaler(h, ref, 30, n_min=0.0).iloc[24 * 40:], h["u"].iloc[24 * 40:])   # identité
    # station « récente » : même forme décalée vers le bas (max 97) -> 97 remonte vers 100, 60 inchangé
    u_rec = np.tile([60, 90, 92, 96, 97, 97], 60 * 4).astype(float)
    h2 = pd.DataFrame({"station_id": 2, "date": np.repeat(jours, 24), "u": u_rec})
    c = R.recaler(h2, ref, 30, n_min=0.0)
    apres = (h2["date"] > jours[0]).to_numpy()                 # le 1er jour n'a pas de passé
    assert c[apres & (h2["u"] == 97).to_numpy()].min() > 99 and (c[h2["u"] == 60] == 60).all() and c.max() <= 100


def test_hr_recalage_dans_fit_predict(kit_d1):
    train, test = kit_d1
    m = Model(hr_recalage_jours=30, use_ensemble=False, use_reseau_horaire=False).fit(train)
    assert m.hr_reference_.shape == (11,)
    assert m.predict(test)["dh"].between(0, 24).all()


def test_recalage_hr_causal():
    """Le recalage d'un jour ne dépend que des jours passés de la station (exigence de Donatien)."""
    from src import recalage_hr as R
    jours = pd.date_range("2016-01-01", periods=40)
    rng = np.random.default_rng(0)
    u = rng.integers(85, 101, 40 * 24).astype(float)
    h = pd.DataFrame({"station_id": 1, "date": np.repeat(jours, 24), "u": u})
    ref = R.reference(h)
    a = R.recaler(h, ref, 10, n_min=0.0)
    h2 = h.copy()
    h2.loc[h2["date"] >= jours[20], "u"] = 90.0          # le jour 20 et la suite changent
    b = R.recaler(h2, ref, 10, n_min=0.0)
    avant = (h["date"] < jours[20]).to_numpy()
    assert np.allclose(a[avant], b[avant])                # jours 0-19 inchangés
    assert np.allclose(a[h["date"] == jours[0]], h["u"][h["date"] == jours[0]])   # 1er jour : rien de passé
