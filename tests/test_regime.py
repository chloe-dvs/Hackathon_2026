"""Indicateurs de régime des capteurs (`use_regime_capteur` et `use_rupture_continue`)."""

import numpy as np
import pandas as pd

from src import horaire
from src.features.regime import bloc_regime, bloc_rupture_continue, regime_part_reseau
from src.model import Model


def test_bloc_regime_valeurs_et_index():
    daily = pd.DataFrame({"station_id": [1, 1, 2, 2],
                          "date": pd.to_datetime(["2017-12-31", "2018-01-01", "2024-06-01", "2026-03-01"])},
                         index=[10, 11, 12, 13])
    out = bloc_regime(daily, None)
    assert list(out.columns) == ["regime_post2018"]
    assert out.index.equals(daily.index)
    assert out["regime_post2018"].tolist() == [0.0, 1.0, 1.0, 1.0]


def test_bloc_rupture_continue_valeurs_monotones_et_plateau():
    dates = pd.to_datetime([
        "2015-06-01", "2016-12-01", "2017-12-01", "2018-03-01",
        "2019-04-01", "2020-01-01", "2024-06-01", "2026-03-01",
    ])
    daily = pd.DataFrame({"station_id": 1, "date": dates}, index=range(20, 28))
    out = bloc_rupture_continue(daily, None)
    assert list(out.columns) == ["regime_part_reseau"]
    assert out.index.equals(daily.index)
    vals = out["regime_part_reseau"].to_numpy()
    assert vals.dtype == np.float32
    assert vals[0] == 0.0 and vals[1] == 0.0
    assert np.all(np.diff(vals) >= 0.0)
    assert np.isclose(vals[2], 0.41, atol=1e-4)
    assert np.isclose(vals[3], 0.56, atol=1e-4)
    assert np.all(vals[5:] == 1.0)


def test_booleen_vrai_par_defaut_et_desactivable():
    assert Model().use_regime_capteur is True
    assert Model().use_rupture_continue is False   # version finale (MIX5.5)
    assert bloc_regime in Model()._blocks()
    assert bloc_rupture_continue in Model(use_rupture_continue=True)._blocks()
    assert bloc_regime not in Model(use_regime_capteur=False)._blocks()
    assert bloc_rupture_continue not in Model(use_rupture_continue=False)._blocks()


def test_table_horaire_avec_et_sans_regime():
    dt = pd.date_range("2017-12-31 22:00", periods=4, freq="h")
    hourly = pd.DataFrame({"station_id": 1, "datetime": dt, "date": dt.normalize(),
                           "t": 5.0, "u": 95.0, "rr": 0.0})
    jours = pd.DataFrame({"station_id": [1, 1], "date": pd.to_datetime(["2017-12-31", "2018-01-01"])})
    avec = horaire.table(hourly, jours, regime=True, rupture_continue=True)
    assert avec["regime_post2018"].tolist() == [0.0, 0.0, 1.0, 1.0]
    assert np.allclose(avec["regime_part_reseau"].to_numpy(), regime_part_reseau(avec["date"]).to_numpy())
    sans = horaire.table(hourly, jours)
    assert "regime_post2018" not in sans.columns
    assert "regime_part_reseau" not in sans.columns


def test_reseau_canaux_regime_conditionnes():
    from src import reseau

    assert reseau.canaux_actifs(False, False) == reseau.CANAUX_BASE
    assert "regime_post2018" in reseau.canaux_actifs(True, False)
    assert "regime_part_reseau" not in reseau.canaux_actifs(True, False)
    assert "regime_part_reseau" in reseau.canaux_actifs(False, True)
    assert "regime_post2018" not in reseau.canaux_actifs(False, True)

    dt = pd.date_range("2017-12-31 01:00", periods=48, freq="h")
    hourly = pd.DataFrame({
        "station_id": 1, "datetime": dt, "date": (dt - pd.Timedelta(hours=1)).normalize(),
        "t": 5.0, "u": 95.0, "rr": 0.0, "rg": 0.0, "vt": 3.0, "vx": 1.0, "i5": 4.0,
    })
    jours = pd.DataFrame({
        "station_id": [1, 1], "date": pd.to_datetime(["2017-12-31", "2018-01-01"]),
        "altitude": 100.0, "latitude": 45.0, "longitude": 2.0,
    })
    x00, _ = reseau.fenetres(hourly, jours, regime=False, rupture_continue=False)
    x10, _ = reseau.fenetres(hourly, jours, regime=True, rupture_continue=False)
    x11, _ = reseau.fenetres(hourly, jours, regime=True, rupture_continue=True)
    n_base = len(reseau.CANAUX_BASE)
    assert x00.shape == (2, 48, n_base)
    assert x10.shape == (2, 48, n_base + 1)
    assert x11.shape == (2, 48, n_base + 2)
    # Sans indicateur, les canaux de base sont identiques aux premiers canaux avec indicateurs.
    assert np.allclose(x00, x11[:, :, :n_base], equal_nan=True)
    # Avec regime=True seul, le dernier canal vaut 0 en 2017 et 1 en 2018 (heures du jour J).
    assert np.all(x10[0, 24:, -1] == 0.0)
    assert np.all(x10[1, 24:, -1] == 1.0)
