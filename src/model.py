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

from .data import TARGET, add_blocks, load_test, load_train, read_dir  # noqa: F401 (réexportés)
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

    # Nettoyage de la cible (src/contributions/, Claude-pain_d_epice) : (nom du booléen, fonction).
    # fonction(daily, hourly) -> (poids, dh_corrigé ou None), deux Series indexées comme daily.
    # daily contient dh brut ; hourly contient h (entraînement uniquement). Appelée seulement
    # dans fit_frame, donc dans chaque pli en CV ; jamais dans predict. Poids 0 : ligne retirée.
    TARGET_WEIGHTS: list = []

    def _target_weights(self) -> list:
        return [f for name, f in self.TARGET_WEIGHTS if getattr(self, name, True)]

    # Interface imposée par le kit

    def fit(self, train_dir: str, external_dir: str | None = None) -> "Model":
        raw = read_dir(train_dir, for_training=True)
        daily = add_blocks(raw, self._blocks())
        return self.fit_frame(daily.drop(columns=[TARGET]), daily[TARGET], hourly=raw.hourly)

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

    def _apply_target_weights(self, X: pd.DataFrame, y: pd.Series, hourly) -> tuple[pd.Series, pd.Series]:
        weights = pd.Series(1.0, index=X.index)
        if hourly is None:
            hourly = pd.DataFrame()
        for f in self._target_weights():
            poids, corrige = f(X.assign(**{TARGET: y}), hourly)
            if not poids.index.equals(X.index):
                raise ValueError(f"{f.__name__} : les poids doivent avoir l'index de daily")
            weights = weights * poids.astype(float)
            if corrige is not None:
                y = y.where(corrige.reindex(X.index).isna(), corrige.reindex(X.index))
        return weights, y

    def fit_frame(self, X: pd.DataFrame, y, hourly: pd.DataFrame | None = None) -> "Model":
        start = time.time()
        assert_training_allowed(X, self.date_col, self.station_name_col)
        y = pd.Series(np.asarray(y, dtype=float), index=X.index)
        weights, y = self._apply_target_weights(X, y, hourly)
        keep = y.notna() & (weights > 0)
        feats = self._features(X.loc[keep])
        self.feature_names_ = list(feats.columns)
        self.regressor_ = HistGradientBoostingRegressor(
            loss="absolute_error", random_state=self.random_state
        )
        sample_weight = None if (weights[keep] == 1).all() else weights[keep].to_numpy()
        self.regressor_.fit(feats, y[keep].to_numpy(), sample_weight=sample_weight)
        self.fit_seconds_ = time.time() - start
        if self.fit_seconds_ > TRAINING_BUDGET_SECONDS:
            raise RuntimeError(f"Budget d'entraînement dépassé : {self.fit_seconds_:.0f} s")
        return self

    def predict_frame(self, X: pd.DataFrame) -> np.ndarray:
        feats = self._features(X).reindex(columns=self.feature_names_)
        return np.clip(self.regressor_.predict(feats), 0.0, MAX_HOURS)
