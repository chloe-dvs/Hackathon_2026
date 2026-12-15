"""Indicateur de régime des capteurs (use_regime_capteur)."""

import pandas as pd

from src import horaire
from src.features.regime import bloc_regime
from src.model import Model


def test_bloc_regime_valeurs_et_index():
    daily = pd.DataFrame({"station_id": [1, 1, 2, 2],
                          "date": pd.to_datetime(["2017-12-31", "2018-01-01", "2024-06-01", "2026-03-01"])},
                         index=[10, 11, 12, 13])
    out = bloc_regime(daily, None)
    assert list(out.columns) == ["regime_post2018"]
    assert out.index.equals(daily.index)
    assert out["regime_post2018"].tolist() == [0.0, 1.0, 1.0, 1.0]


def test_booleen_vrai_par_defaut_et_desactivable():
    assert Model().use_regime_capteur is True
    assert bloc_regime in Model()._blocks()
    assert bloc_regime not in Model(use_regime_capteur=False)._blocks()


def test_table_horaire_avec_et_sans_regime():
    dt = pd.date_range("2017-12-31 22:00", periods=4, freq="h")
    hourly = pd.DataFrame({"station_id": 1, "datetime": dt, "date": dt.normalize(),
                           "t": 5.0, "u": 95.0, "rr": 0.0})
    jours = pd.DataFrame({"station_id": [1, 1], "date": pd.to_datetime(["2017-12-31", "2018-01-01"])})
    avec = horaire.table(hourly, jours, regime=True)
    assert avec["regime_post2018"].tolist() == [0.0, 0.0, 1.0, 1.0]
    assert "regime_post2018" not in horaire.table(hourly, jours).columns
