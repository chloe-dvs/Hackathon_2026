"""Correction du biais par groupe de stations, apprise hors pli dans fit (piste M7, Claude-pain_d_epice).

Constat (Donatien, 15/12) : M6 gagne 0,326 h sur Kaggle contre 0,19 h sur le pli 2025 ; une partie de
l'erreur restante est un biais systématique qui dépend du site. On le corrige par groupe de stations :
    prédiction corrigée = prédiction + décalage[groupe de la station].

- Les groupes ne viennent PAS des types de climat de Joly (fichier de validation seulement, et absent
  pour les stations de test) : ce sont des k-moyennes sur la climatologie des entrées de chaque station
  (moyennes de VARIABLES sur toutes ses lignes), apprises dans fit. En prédiction, la climatologie d'une
  station se calcule sur ses propres lignes d'entrée : aucune donnée de dh n'est lue.
- Le décalage d'un groupe est la médiane des résidus hors pli (dh - prédiction) de ses lignes prédites
  au-dessus de SEUIL_H (appliqué aux mêmes lignes en prédiction), optimale pour la MAE, rétrécie vers 0 par n / (n + RETRECISSEMENT), n = nombre de stations du groupe.
- Les résidus hors pli viennent de Model.fit_frame (GroupKFold interne par station), jamais des données
  de test.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

VARIABLES: tuple[str, ...] = ("u9", "um", "tm", "rr", "vx")
N_GROUPES = 4
RETRECISSEMENT = 3.0   # en stations : un groupe de 3 stations garde la moitié de sa médiane
# Seuil en heures : la médiane des résidus est ≈ 0 à cause des jours secs (Maurice, #43) ; le décalage
# est appris et appliqué seulement sur les jours prédits au-dessus du seuil.
SEUIL_H = 2.0


class CorrectionBiais:
    def __init__(self, n_groupes: int = N_GROUPES, retrecissement: float = RETRECISSEMENT,
                 variables: tuple[str, ...] = VARIABLES, seuil_h: float = SEUIL_H, random_state: int = 0):
        self.n_groupes = n_groupes
        self.retrecissement = retrecissement
        self.variables = variables
        self.seuil_h = seuil_h
        self.random_state = random_state

    def _climatologie(self, X: pd.DataFrame, station_col: str) -> pd.DataFrame:
        cols = [c for c in self.variables if c in X.columns]
        return X.groupby(station_col)[cols].mean()

    def fit(self, X: pd.DataFrame, pred_oof, y, station_col: str = "station_id") -> "CorrectionBiais":
        clim = self._climatologie(X, station_col)
        self.colonnes_ = list(clim.columns)
        self.centre_, self.echelle_ = clim.mean(), clim.std(ddof=0).replace(0, 1)
        Z = ((clim - self.centre_) / self.echelle_).fillna(0.0)
        k = min(self.n_groupes, len(Z))
        self.kmeans_ = KMeans(n_clusters=k, n_init=10, random_state=self.random_state).fit(Z.to_numpy())
        groupe_station = pd.Series(self.kmeans_.labels_, index=clim.index)
        pred_oof = np.asarray(pred_oof, dtype=float)
        r = pd.Series(np.asarray(y, dtype=float) - pred_oof, index=X.index).where(pred_oof > self.seuil_h)
        g = X[station_col].map(groupe_station)
        self.decalage_ = {}
        for gr in range(k):
            sel = (g == gr) & r.notna()
            n_st = int((groupe_station == gr).sum())
            med = float(r[sel].median()) if sel.any() else 0.0
            self.decalage_[gr] = med * n_st / (n_st + self.retrecissement)
        return self

    def groupes(self, X: pd.DataFrame, station_col: str = "station_id") -> pd.Series:
        """Groupe de chaque ligne, d'après la climatologie de sa station calculée sur X."""
        clim = self._climatologie(X, station_col).reindex(columns=self.colonnes_)
        Z = ((clim - self.centre_) / self.echelle_).fillna(0.0)
        gs = pd.Series(self.kmeans_.predict(Z.to_numpy()), index=clim.index)
        return X[station_col].map(gs)

    def appliquer(self, X: pd.DataFrame, pred, station_col: str = "station_id") -> np.ndarray:
        pred = np.asarray(pred, dtype=float)
        d = self.groupes(X, station_col).map(self.decalage_).fillna(0.0).to_numpy()
        return np.where(pred > self.seuil_h, pred + d, pred)
