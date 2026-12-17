"""Réduction de dimension décidée par l'arbre (conseil du professeur, 17/12).

Beaucoup de colonnes (décalages t-k, SYNOP complet, ...) : un boosting rapide (XGBoost, perte absolue)
est entraîné sur toutes, puis on ne garde que les colonnes qui portent l'essentiel du gain cumulé
des coupures (`part_gain`), dans la limite de `max_colonnes`. Le modèle journalier (et l'ensemble)
s'entraîne ensuite sur ce sous-ensemble : c'est l'arbre qui choisit, et le calcul diminue.

Appris dans `fit`, sur les seules lignes d'entraînement (dans chaque pli en validation croisée).
Sans XGBoost, repli sur LightGBM ; sans l'un ni l'autre, toutes les colonnes sont gardées.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

HP = dict(n_estimators=300, learning_rate=0.1, max_depth=8, subsample=0.8, colsample_bytree=0.5,
          min_child_weight=50, max_bin=128)


def _gains(X: pd.DataFrame, y: np.ndarray, w, random_state: int) -> pd.Series:
    try:
        import xgboost as xgb
        from .gpu import device_xgb
        m = xgb.XGBRegressor(objective="reg:absoluteerror", tree_method="hist", device=device_xgb(),
                             random_state=random_state, n_jobs=-1, verbosity=0, **HP)
        m.fit(X, y, sample_weight=w)
        g = m.get_booster().get_score(importance_type="total_gain")
        return pd.Series(g, dtype=float).reindex(X.columns).fillna(0.0)
    except ImportError:
        pass
    try:
        import lightgbm as lgb
        m = lgb.LGBMRegressor(objective="l1", n_estimators=300, learning_rate=0.1, num_leaves=127,
                              colsample_bytree=0.5, importance_type="gain", random_state=random_state,
                              verbose=-1)
        m.fit(X, y, sample_weight=w)
        return pd.Series(m.feature_importances_, index=X.columns, dtype=float)
    except ImportError:
        warnings.warn("ni XGBoost ni LightGBM : sélection des colonnes sautée")
        return pd.Series(1.0, index=X.columns)


def choisir_colonnes(X: pd.DataFrame, y: np.ndarray, w=None, random_state: int = 0,
                     part_gain: float = 0.995, max_colonnes: int = 400, min_colonnes: int = 40) -> list[str]:
    """Colonnes gardées, dans l'ordre de X."""
    gains = _gains(X, y, w, random_state).sort_values(ascending=False)
    total = float(gains.sum())
    if total <= 0:
        return list(X.columns)
    cumul = gains.cumsum() / total
    n = int(np.searchsorted(cumul.to_numpy(), part_gain) + 1)
    n = max(min(n, max_colonnes, len(gains)), min(min_colonnes, len(gains)))
    garde = set(gains.index[:n])
    return [c for c in X.columns if c in garde]
