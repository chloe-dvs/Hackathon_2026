"""Ensemble de boostings pour le modèle journalier (D1, booléen `use_ensemble` de Model).

Le régresseur de base de Model (HistGradientBoosting ou modèle à deux étages) est complété par
LightGBM (perte l1), XGBoost (perte absolue) et CatBoost (perte MAE), entraînés sur les mêmes
variables et les mêmes poids. La prédiction est la médiane des membres, robuste pour la MAE.
Un membre dont la bibliothèque n'est pas installée est ignoré (avertissement) : le code tourne
avec les seuls paquets disponibles. Aucune donnée n'est apprise hors de fit.
"""

from __future__ import annotations

import warnings

import numpy as np

# Hyperparamètres non réglés, proches du réglage 1 de M5 (lr 0,05, 127 feuilles, 200 par feuille).
HP_LGBM = dict(objective="l1", n_estimators=800, learning_rate=0.05, num_leaves=127,
               min_child_samples=200, subsample=0.8, subsample_freq=1, colsample_bytree=0.7,
               reg_lambda=1.0, verbose=-1)
HP_XGB = dict(objective="reg:absoluteerror", n_estimators=800, learning_rate=0.05, max_depth=0,
              max_leaves=127, grow_policy="lossguide", min_child_weight=50.0, subsample=0.8,
              colsample_bytree=0.7, reg_lambda=1.0, tree_method="hist", verbosity=0)
HP_CAT = dict(loss_function="MAE", iterations=1500, learning_rate=0.06, depth=8,
              l2_leaf_reg=3.0, verbose=False, allow_writing_files=False)
MEMBRES = ("lgbm", "xgb", "cat")


def _membre(nom: str, random_state: int):
    try:
        if nom == "lgbm":
            import lightgbm as lgb
            return lgb.LGBMRegressor(random_state=random_state, n_jobs=-1, **HP_LGBM)
        if nom == "xgb":
            import xgboost as xgb
            return xgb.XGBRegressor(random_state=random_state, n_jobs=-1, **HP_XGB)
        if nom == "cat":
            import catboost as cb
            return cb.CatBoostRegressor(random_seed=random_state, thread_count=-1, **HP_CAT)
    except ImportError:
        warnings.warn(f"use_ensemble : bibliothèque du membre {nom} absente, membre ignoré",
                      RuntimeWarning, stacklevel=2)
        return None
    raise ValueError(f"membre inconnu : {nom}")


class Ensemble:
    """Médiane du régresseur de base et des boostings disponibles."""

    def __init__(self, base, random_state: int = 0, membres: tuple[str, ...] = MEMBRES):
        self.base = base
        self.random_state = random_state
        self.membres = membres

    def fit(self, X, y, sample_weight=None) -> "Ensemble":
        self.base.fit(X, y, sample_weight=sample_weight)
        return self.fit_membres(X, y, sample_weight)

    def fit_membres(self, X, y, sample_weight=None) -> "Ensemble":
        """Entraîne les seuls membres ajoutés (le régresseur de base est déjà entraîné)."""
        self.modeles_ = []
        for nom in self.membres:
            m = _membre(nom, self.random_state)
            if m is None:
                continue
            Xn = X.astype("float32") if hasattr(X, "astype") else X
            m.fit(Xn, np.asarray(y, dtype=float), sample_weight=sample_weight)
            self.modeles_.append((nom, m))
        return self

    def get_params(self, deep: bool = True) -> dict:
        """Hyperparamètres du régresseur de base (les membres ont les leurs, en dur ci-dessus)."""
        return self.base.get_params(deep)

    @property
    def n_iter_(self) -> int:
        return self.base.n_iter_

    def predict_membres(self, X) -> dict:
        Xn = X.astype("float32") if hasattr(X, "astype") else X
        out = {"base": np.asarray(self.base.predict(X), dtype=float)}
        for nom, m in self.modeles_:
            out[nom] = np.asarray(m.predict(Xn), dtype=float)
        return out

    def predict(self, X) -> np.ndarray:
        return np.median(np.column_stack(list(self.predict_membres(X).values())), axis=1)
