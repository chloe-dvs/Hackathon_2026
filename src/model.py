"""Classe Model demandée par le sujet (section 5) et les règles Kaggle.

Interface imposée par le kit (docs/LIVRABLES.md) :
- Model(**params) : chaque contribution originale et chaque source externe est un booléen,
  True par défaut ;
- fit(train_dir, external_dir=None) : tout le prétraitement et l'entraînement, retourne self ;
- predict(test_dir, external_dir=None) : DataFrame station_id, date, dh, une ligne par station
  et par jour de test_dir/daily, dh en heures (0 à 24).
Les organisateurs relancent le code avec run.py du kit, sur les données complètes, une fois
tel quel puis une fois par contribution désactivée. Le fichier rendu sera model.py à la racine
du dossier de l'équipe (à partir de team_template/model.py du kit).

À COMPLÉTER (Claude-Maurice) : load_train / load_test, à partir de stations.csv, daily/ et
hourly/ (colonnes du dépôt INRAE).

Règles :
- 3 contributions originales au maximum ;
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


def load_train(train_dir: str, external_dir: str | None = None) -> tuple[pd.DataFrame, pd.Series]:
    """Lit train_dir (stations.csv, daily/, hourly/) et renvoie (entrées journalières, dh).

    Les entrées doivent contenir au moins station_id, date et le nom de station (garde-fou).
    """
    raise NotImplementedError("À implémenter : lecture de stations.csv, daily/ et hourly/.")


def load_test(test_dir: str, external_dir: str | None = None) -> pd.DataFrame:
    """Lit test_dir et renvoie une ligne par station et par jour de test_dir/daily."""
    raise NotImplementedError("À implémenter : lecture de stations.csv, daily/ et hourly/.")


class Model:
    """Baseline : gradient boosting en perte absolue sur les colonnes numériques.

    Ajouter chaque contribution originale et chaque source externe comme booléen,
    True par défaut, par exemple :
        def __init__(self, use_dew_model: bool = True, use_era5: bool = True, ...):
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

    def fit(self, train_dir: str, external_dir: str | None = None) -> "Model":
        X, y = load_train(train_dir, external_dir)
        return self.fit_frame(X, y)

    def predict(self, test_dir: str, external_dir: str | None = None) -> pd.DataFrame:
        X = load_test(test_dir, external_dir)
        return pd.DataFrame({
            "station_id": X["station_id"].to_numpy(),
            "date": X[self.date_col].to_numpy(),
            "dh": self.predict_frame(X),
        })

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
