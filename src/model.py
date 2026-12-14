"""Classe Model demandée par le sujet (section 5) et les règles Kaggle.

Interface imposée : fit(train_dir) et predict(test_dir), selon code_kit/README.md
(onglet Data de la compétition). Les organisateurs relancent le code avec le script du kit,
sur les données complètes, une fois tel quel puis une fois par contribution désactivée.

À COMPLÉTER après lecture de code_kit/README.md :
- load_train / load_test : lecture des fichiers de train_dir et test_dir ;
- la valeur de retour de predict (format attendu par le script du kit).

Règles :
- chaque contribution originale est un paramètre booléen du constructeur (3 au maximum) ;
- fit tourne en 6 heures maximum sur les conteneurs de calcul ;
- fit n'utilise aucune ligne de station de test ni d'année de test.
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from .rules import assert_training_allowed

MAX_HOURS = 24.0
TRAINING_BUDGET_SECONDS = 6 * 3600


def load_train(train_dir: str) -> tuple[pd.DataFrame, pd.Series]:
    """Lit train_dir et renvoie (entrées, durée d'humectation). Format : voir code_kit/README.md."""
    raise NotImplementedError("Lire code_kit/README.md et implémenter la lecture de train_dir.")


def load_test(test_dir: str) -> pd.DataFrame:
    """Lit test_dir et renvoie les entrées à prédire. Format : voir code_kit/README.md."""
    raise NotImplementedError("Lire code_kit/README.md et implémenter la lecture de test_dir.")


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

    # Interface imposée par le kit

    def fit(self, train_dir: str) -> "Model":
        X, y = load_train(train_dir)
        return self.fit_frame(X, y)

    def predict(self, test_dir: str):
        X = load_test(test_dir)
        return self.predict_frame(X)

    # Versions sur DataFrame, utilisées par fit/predict et par la validation locale

    def _features(self, X: pd.DataFrame) -> pd.DataFrame:
        feats = X.select_dtypes(include=[np.number]).copy()
        doy = pd.to_datetime(X[self.date_col]).dt.day_of_year.to_numpy()
        feats["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
        feats["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
        return feats

    def fit_frame(self, X: pd.DataFrame, y) -> "Model":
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

    def predict_frame(self, X: pd.DataFrame) -> np.ndarray:
        feats = self._features(X).reindex(columns=self.feature_names_)
        return np.clip(self.regressor_.predict(feats), 0.0, MAX_HOURS)
