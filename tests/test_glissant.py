"""Tests unitaires pour le bloc glissant causal 7 j / 30 j (`use_glissant`)."""

import numpy as np
import pandas as pd

from src.features.glissant import COLONNES_GLISSANT, bloc_glissant, bloc_glissant_moyennes
from src.model import Model


def _donnees_synthetiques(dates, station_id=1, u=85.0, t=10.0, i5=8.0, rg=0.0, rr=0.5):
    dates = pd.DatetimeIndex(dates)
    daily = pd.DataFrame({"station_id": station_id, "date": dates})
    n_h = len(dates) * 24
    hourly = pd.DataFrame({
        "station_id": station_id,
        "date": np.repeat(dates, 24),
        "heure": np.tile(np.arange(1, 25), len(dates)),
        "u": np.full(n_h, u, dtype=float),
        "t": np.full(n_h, t, dtype=float),
        "i5": np.full(n_h, i5, dtype=float),
        "rg": np.full(n_h, rg, dtype=float),
        "rr": np.full(n_h, rr, dtype=float),
    })
    return daily, hourly


def test_colonnes_index_et_hourly_vide():
    daily, hourly = _donnees_synthetiques(pd.date_range("2022-05-01", periods=5))
    daily.index = [10, 11, 12, 13, 14]
    out = bloc_glissant(daily, hourly)
    assert list(out.columns) == list(COLONNES_GLISSANT)
    assert out.index.equals(daily.index)
    assert out["gl30_u_p99"].iloc[-1] == 85.0
    assert out["gl30_ti5_nuit"].iloc[-1] == 2.0
    assert out["gl30_ti5_anom"].iloc[-1] == 0.0
    assert np.isclose(out["gl7_rr_somme"].iloc[-1], 5 * 24 * 0.5)
    assert bloc_glissant(daily, pd.DataFrame()).empty
    assert bloc_glissant(daily, None).empty


def test_strictement_causal_pas_de_fuite_future():
    dates = pd.date_range("2022-06-01", periods=10)
    daily, h1 = _donnees_synthetiques(dates, u=80.0, rr=0.0)
    h2 = h1.copy()
    # Modifier massivement les jours futurs (j >= 5) ne doit pas toucher les jours j < 5.
    futur = h2["date"] >= pd.Timestamp("2022-06-06")
    h2.loc[futur, "u"] = 100.0
    h2.loc[futur, "rr"] = 10.0
    h2.loc[futur, "i5"] = -10.0

    o1 = bloc_glissant(daily, h1).iloc[:5]
    o2 = bloc_glissant(daily, h2).iloc[:5]
    pd.testing.assert_frame_equal(o1, o2)


def test_coupure_aux_trous_d_annees_2024_2026():
    # Fin 2024 humide/pluvieuse, puis 2026-01-01 sec : aucune fuite 2024 -> 2026.
    d24, h24 = _donnees_synthetiques(pd.date_range("2024-12-20", "2024-12-31"), u=99.0, rr=2.0, i5=5.0)
    d26, h26 = _donnees_synthetiques(pd.date_range("2026-01-01", "2026-01-03"), u=70.0, rr=0.0, i5=9.0)
    daily = pd.concat([d24, d26], ignore_index=True)
    hourly = pd.concat([h24, h26], ignore_index=True)

    out = bloc_glissant(daily, hourly)
    j_2026 = out.loc[daily["date"] == pd.Timestamp("2026-01-01")].iloc[0]
    assert j_2026["gl30_u_p99"] == 70.0
    assert j_2026["gl30_rr_somme"] == 0.0
    assert j_2026["gl30_frac_u90"] == 0.0
    assert j_2026["gl30_ti5_nuit"] == 1.0


def test_isolation_entre_stations():
    dates = pd.date_range("2022-07-01", periods=10)
    d1, h1 = _donnees_synthetiques(dates, station_id=1, u=75.0, rr=0.0)
    d2, h2 = _donnees_synthetiques(dates, station_id=2, u=98.0, rr=5.0)
    daily = pd.concat([d1, d2], ignore_index=True)
    hourly = pd.concat([h1, h2], ignore_index=True)

    out = bloc_glissant(daily, hourly)
    s1 = out.loc[daily["station_id"] == 1]
    assert (s1["gl30_u_p99"] == 75.0).all()
    assert (s1["gl30_rr_somme"] == 0.0).all()


def test_autocalibration_plafond_hygrometre():
    # Hygromètre plafonnant à 95 % pendant 10 jours : le jour 10 a 12 h à 92 % (>= p99 - 5) et 12 h à 80 %.
    dates = pd.date_range("2022-08-01", periods=10)
    daily, hourly = _donnees_synthetiques(dates, u=95.0, rr=0.0)
    j10 = hourly["date"] == dates[-1]
    hourly.loc[j10, "u"] = np.array([92.0] * 12 + [80.0] * 12)

    out = bloc_glissant(daily, hourly)
    last = out.iloc[-1]
    assert last["gl30_u_p99"] == 95.0
    assert last["gl30_u_h_p99_5"] == 12.0   # 92 >= 95 - 5 = 90
    assert last["gl30_u_h_p99_10"] == 12.0  # 92 >= 95 - 10 = 85, 80 < 85


def test_booleen_use_glissant_modele():
    assert Model().use_glissant is False   # version finale (MIX5.5)
    assert Model().glissant_moyennes is False
    assert bloc_glissant in Model(use_glissant=True)._blocks()
    assert bloc_glissant not in Model(use_glissant=False)._blocks()
    assert bloc_glissant_moyennes in Model(use_glissant=True, glissant_moyennes=True)._blocks()
    assert bloc_glissant not in Model(use_glissant=True, glissant_moyennes=True)._blocks()
    assert bloc_glissant_moyennes not in Model(use_glissant=False, glissant_moyennes=True)._blocks()


def test_glissant_moyennes_invariant_a_la_troncature():
    # Fin 2024 + 35 jours début 2026 à pluie constante 0,5 mm/h = 12 mm/jour.
    d24, h24 = _donnees_synthetiques(pd.date_range("2024-12-20", "2024-12-31"), rr=0.5)
    d26, h26 = _donnees_synthetiques(pd.date_range("2026-01-01", periods=35), rr=0.5)
    daily = pd.concat([d24, d26], ignore_index=True)
    hourly = pd.concat([h24, h26], ignore_index=True)

    sommes = bloc_glissant(daily, hourly, moyennes=False)
    moy = bloc_glissant_moyennes(daily, hourly)

    i_j1 = daily.index[daily["date"] == pd.Timestamp("2026-01-01")][0]
    i_j5 = daily.index[daily["date"] == pd.Timestamp("2026-01-05")][0]
    i_j35 = daily.index[daily["date"] == pd.Timestamp("2026-02-04")][0]

    # Version sommes : biaisée vers le bas sur fenêtre tronquée (j1=12, j5=60 vs j35=360 mm).
    assert np.isclose(sommes.loc[i_j1, "gl30_rr_somme"], 12.0)
    assert np.isclose(sommes.loc[i_j5, "gl30_rr_somme"], 60.0)
    assert np.isclose(sommes.loc[i_j35, "gl30_rr_somme"], 360.0)

    # Version moyennes : 12 mm/jour partout, insensible à la troncature de début d'année.
    for idx in (i_j1, i_j5, i_j35):
        assert np.isclose(moy.loc[idx, "gl30_rr_somme"], 12.0)
        assert np.isclose(moy.loc[idx, "gl7_rr_somme"], 12.0)

    # Les 10 autres colonnes sont strictement identiques entre les deux modes.
    autres = [c for c in COLONNES_GLISSANT if c not in ("gl30_rr_somme", "gl7_rr_somme")]
    pd.testing.assert_frame_equal(sommes[autres], moy[autres])
