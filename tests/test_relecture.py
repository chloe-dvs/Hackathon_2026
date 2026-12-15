"""Corrections de la relecture de main du 15/12 (données synthétiques)."""

import numpy as np
import pandas as pd
import pytest

from src import model as model_mod
from src.contributions import nettoyage
from src.model import Model
from tests.test_skeleton import SANS_HORAIRE, make_data


def _jours_secs_sous_la_pluie(dates):
    """Jours à dh = 0 avec 2 mm de pluie horaire chacun, une station."""
    dates = pd.DatetimeIndex(dates)
    daily = pd.DataFrame({"station_id": 1, "date": dates, "dh": 0.0, "un": 60.0})
    hourly = pd.DataFrame({"station_id": 1, "date": np.repeat(dates, 24), "rr": 2.0 / 24, "u": 80.0})
    return nettoyage.jours_suspects(daily, hourly)


def test_serie_coupee_par_un_trou_de_dates():
    # 4 jours fin 2023 + 4 jours début 2025 : deux séries de 4 jours (< 7), pas une série de 8.
    dates = list(pd.date_range("2023-12-28", "2023-12-31")) + list(pd.date_range("2025-01-01", "2025-01-04"))
    assert not _jours_secs_sous_la_pluie(dates)["capteur_sec_bloque"].any()


def test_serie_continue_toujours_signalee():
    assert _jours_secs_sous_la_pluie(pd.date_range("2023-12-25", "2024-01-01"))["capteur_sec_bloque"].all()


def test_budget_depasse_avertit_sans_jeter_le_modele(monkeypatch):
    monkeypatch.setattr(model_mod, "TRAINING_BUDGET_SECONDS", -1)
    df = make_data()
    X = df.drop(columns=["lwd"])
    with pytest.warns(RuntimeWarning, match="Budget"):
        m = Model(**SANS_HORAIRE).fit_frame(X, df["lwd"])
    assert len(m.predict_frame(X)) == len(X)


def test_nettoyage_sans_horaire_message_clair():
    df = make_data()
    params = {**SANS_HORAIRE, "use_nettoyage": True}
    with pytest.raises(ValueError, match="use_nettoyage"):
        Model(**params).fit_frame(df.drop(columns=["lwd"]), df["lwd"])
