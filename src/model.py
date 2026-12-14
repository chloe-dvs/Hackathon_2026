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

Lecture des dossiers : src/data.py (load_train, load_test, read_dir).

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

from .data import TARGET, load_test, load_train  # noqa: F401 (réexportés)
from .rules import assert_training_allowed

MAX_HOURS = 24.0
NON_FEATURES = ["station_id", "h", "heure", TARGET]
TRAINING_BUDGET_SECONDS = 6 * 3600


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

    # Blocs de variables (src/features/, Claude-pain_d_epice) : (nom du booléen, fonction).
    # Une fonction bloc(daily, hourly) -> DataFrame de nouvelles colonnes, même index que daily
    # (contrat détaillé dans src/data.py). Le booléen du même nom dans __init__ l'active.
    FEATURE_BLOCKS: list = []

    def _blocks(self) -> list:
        return [f for name, f in self.FEATURE_BLOCKS if getattr(self, name, True)]

    # Interface imposée par le kit

    def fit(self, train_dir: str, external_dir: str | None = None) -> "Model":
        X, y = load_train(train_dir, external_dir, self._blocks())
        return self.fit_frame(X, y)

    def predict(self, test_dir: str, external_dir: str | None = None) -> pd.DataFrame:
        X = load_test(test_dir, external_dir, self._blocks())
        return pd.DataFrame({
            "station_id": X["station_id"].to_numpy(),
            "date": pd.to_datetime(X[self.date_col]).dt.strftime("%Y-%m-%d").to_numpy(),
            "dh": self.predict_frame(X),
        })

    # Versions sur DataFrame, utilisées par fit/predict et par la validation locale

    def _features(self, X: pd.DataFrame) -> pd.DataFrame:
        # Identifiant exclu : les stations de test ne sont jamais vues à l'entraînement.
        feats = X.select_dtypes(include=[np.number]).drop(columns=NON_FEATURES, errors="ignore").copy()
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
