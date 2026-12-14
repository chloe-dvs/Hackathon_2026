"""Classe Model demandée par le sujet (section 5).

IMPORTANT : la signature exacte de fit et predict est donnée par le README du kit Kaggle
(onglet Data). Ce squelette suppose fit(X, y) et predict(X) avec des DataFrames pandas :
à corriger dès que le kit est lu.

Règles :
- chaque contribution originale est un paramètre booléen du constructeur (3 au maximum) ;
- budget d'entraînement : 6 heures maximum ;
- fit n'accepte aucune ligne de station de test ni d'année de test.
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from .rules import assert_training_allowed

MAX_HOURS = 24.0
TRAINING_BUDGET_SECONDS = 6 * 3600


class Model:
    """Baseline : gradient boosting en perte absolue sur les colonnes numériques.

    Ajouter chaque contribution originale comme booléen, par exemple :
        def __init__(self, use_dew_model: bool = True, ...):
    et la tester avec True puis False (étude d'ablation).
    """

    def __init__(
        self,
        date_col: str = "date",
        station_name_col: str = "station_name",
        random_state: int = 0,
    ):
        self.date_col = date_col
        self.station_name_col = station_name_col
        self.random_state = random_state

    def _features(self, X: pd.DataFrame) -> pd.DataFrame:
        feats = X.select_dtypes(include=[np.number]).copy()
        dates = pd.to_datetime(X[self.date_col])
        doy = dates.dt.day_of_year.to_numpy()
        feats["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
        feats["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
        return feats

    def fit(self, X: pd.DataFrame, y) -> "Model":
        start = time.time()
        assert_training_allowed(X, self.date_col, self.station_name_col)
        feats = self._features(X)
        self.feature_names_ = list(feats.columns)
        self.regressor_ = HistGradientBoostingRegressor(
            loss="absolute_error", random_state=self.random_state
        )
        self.regressor_.fit(feats, np.asarray(y, dtype=float))
        self.fit_seconds_ = time.time() - start
        if self.fit_seconds_ > TRAINING_BUDGET_SECONDS:
            raise RuntimeError(f"Budget d'entraînement dépassé : {self.fit_seconds_:.0f} s")
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        feats = self._features(X).reindex(columns=self.feature_names_)
        return np.clip(self.regressor_.predict(feats), 0.0, MAX_HOURS)
