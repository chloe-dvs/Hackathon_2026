"""Validation locale qui imite le test : stations entières exclues (docs/WORKFLOW.md).

Proposition de l'équipe, pas une règle officielle.
"""

from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from .rules import assert_training_allowed


def station_cv(
    df: pd.DataFrame,
    make_model: Callable[[], object],
    target_col: str,
    date_col: str,
    station_col: str,
    station_name_col: str,
    climate_col: str | None = None,
    n_splits: int = 5,
    hourly: pd.DataFrame | None = None,
) -> dict:
    """Cross-validation par groupes de stations.

    make_model : fonction sans argument qui renvoie un objet avec fit_frame(X, y) et predict_frame(X)
    (par exemple Model, ou lambda: Model(use_x=False) pour une ablation).
    Renvoie la MAE globale, la MAE par pli et, si climate_col est donné, la MAE par climat
    et leur moyenne (chaque climat pèse autant, comme dans le score Kaggle).
    """
    assert_training_allowed(df, date_col, station_name_col)
    df = df.dropna(subset=[target_col]).reset_index(drop=True)
    X = df.drop(columns=[target_col])
    y = df[target_col].to_numpy(dtype=float)
    groups = df[station_col].to_numpy()

    oof = np.full(len(df), np.nan)
    fold_mae = []
    for train_idx, val_idx in GroupKFold(n_splits=n_splits).split(X, y, groups):
        model = make_model()
        # hourly n'est passé que s'il est fourni (nettoyage de la cible dans fit_frame,
        # appliqué aux seules lignes du pli d'entraînement ; la MAE reste sur la cible brute).
        extra = {} if hourly is None else {"hourly": hourly}
        model.fit_frame(X.iloc[train_idx], y[train_idx], **extra)
        oof[val_idx] = model.predict_frame(X.iloc[val_idx])
        fold_mae.append(float(np.mean(np.abs(oof[val_idx] - y[val_idx]))))

    result = {
        "mae": float(np.mean(np.abs(oof - y))),
        "mae_by_fold": fold_mae,
        "oof": oof,
    }
    if climate_col is not None:
        err = pd.Series(np.abs(oof - y)).groupby(df[climate_col].to_numpy()).mean()
        result["mae_by_climate"] = err.to_dict()
        result["mae_climate_mean"] = float(err.mean())
    return result
