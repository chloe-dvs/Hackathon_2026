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
    annees_val: list[int] | None = None,
    graine: int | None = None,
) -> dict:
    """Cross-validation par groupes de stations.

    make_model : fonction sans argument qui renvoie un objet avec fit_frame(X, y) et predict_frame(X)
    (par exemple Model, ou lambda: Model(use_x=False) pour une ablation).
    Renvoie la MAE globale, la MAE par pli et, si climate_col est donné, la MAE par climat
    et leur moyenne (chaque climat pèse autant, comme dans le score Kaggle).

    annees_val : pli « années » (imite 2026, année jamais vue). Ces années sont retirées de
    l'entraînement de chaque pli, pour toutes les stations, et la MAE ne porte que sur les stations
    exclues pendant ces années ; oof vaut NaN ailleurs.
    graine : None = partition fixe de GroupKFold ; un entier = partition des stations tirée au
    hasard (GroupKFold shuffle), pour mesurer le bruit dû au choix des plis.
    """
    assert_training_allowed(df, date_col, station_name_col)
    df = df.dropna(subset=[target_col]).reset_index(drop=True)
    X = df.drop(columns=[target_col])
    y = df[target_col].to_numpy(dtype=float)
    groups = df[station_col].to_numpy()

    oof = np.full(len(df), np.nan)
    fold_mae = []
    if annees_val:
        dans_annees = pd.to_datetime(df[date_col]).dt.year.isin(annees_val).to_numpy()
        if not dans_annees.any():
            raise ValueError(f"aucune ligne pour les années de validation {annees_val}")
    kfold = (GroupKFold(n_splits=n_splits) if graine is None
             else GroupKFold(n_splits=n_splits, shuffle=True, random_state=graine))
    for train_idx, val_idx in kfold.split(X, y, groups):
        if annees_val:
            train_idx = train_idx[~dans_annees[train_idx]]
            val_idx = val_idx[dans_annees[val_idx]]
            if len(val_idx) == 0:
                continue
        model = make_model()
        # hourly n'est passé que s'il est fourni (nettoyage de la cible dans fit_frame,
        # appliqué aux seules lignes du pli d'entraînement ; la MAE reste sur la cible brute).
        extra = {} if hourly is None else {"hourly": hourly}
        model.fit_frame(X.iloc[train_idx], y[train_idx], **extra)
        oof[val_idx] = model.predict_frame(X.iloc[val_idx], **extra)
        fold_mae.append(float(np.mean(np.abs(oof[val_idx] - y[val_idx]))))

    result = {
        "mae": float(np.nanmean(np.abs(oof - y))),
        "mae_by_fold": fold_mae,
        "oof": oof,
    }
    if climate_col is not None:
        err = pd.Series(np.abs(oof - y)).groupby(df[climate_col].to_numpy()).mean()  # NaN ignorés
        result["mae_by_climate"] = err.to_dict()
        result["mae_climate_mean"] = float(err.mean())
    return result
