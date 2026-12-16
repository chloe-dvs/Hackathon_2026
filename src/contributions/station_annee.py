"""Nettoyage par station-année (booléen `use_nettoyage_station_annee` de Model, piste 6 de
docs/recherche/pistes_sous_2h.md, Claude-Maurice, 16/12).

Constat : certaines stations d'entraînement mesurent, une année entière, une humectation très
éloignée de ce que la météo laisse attendre (capteur dérivé, encrassé ou remplacé ; ex. Creysse 2025,
nombreuses stations en 2018 pendant le changement de capteurs). Ces station-années tirent le modèle
vers un capteur défaillant qui n'existe pas aux stations de test.

Méthode, entièrement dans fit (rien n'est appris ailleurs, aucune donnée de test n'est lue) :
1. prédictions hors pli d'un modèle journalier léger (GroupKFold par station, sur les seuls jours
   d'entraînement passés à fit) ;
2. médiane des résidus dh - prédiction par station et par année ;
3. les station-années dont |médiane| dépasse SEUIL heures reçoivent le poids POIDS (0 = retirées).
SEUIL est fixé à la main (3 h, docs/recherche/pistes_sous_2h.md), jamais réglé sur une année de test.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

SEUIL = 3.0          # heures : |médiane des résidus hors pli| d'une station-année
POIDS = 0.0          # poids des station-années écartées (0 = retirées de l'entraînement)
N_PLIS = 4
MIN_JOURS = 60       # une station-année plus courte n'est pas jugée (médiane trop bruitée)
HP = dict(loss="absolute_error", learning_rate=0.1, max_iter=200, max_leaf_nodes=63,
          min_samples_leaf=100, early_stopping=False)


def residus_hors_pli(feats: pd.DataFrame, y: np.ndarray, stations: np.ndarray,
                     sample_weight: np.ndarray | None = None, random_state: int = 0) -> np.ndarray:
    """Résidus y - prédiction hors pli (GroupKFold par station). NaN si trop peu de stations."""
    pred = np.full(len(y), np.nan)
    n_plis = min(N_PLIS, len(np.unique(stations)))
    if n_plis < 2:
        return pred
    for tr, va in GroupKFold(n_splits=n_plis).split(feats, groups=stations):
        m = HistGradientBoostingRegressor(random_state=random_state, **HP)
        w = None if sample_weight is None else sample_weight[tr]
        m.fit(feats.iloc[tr], y[tr], sample_weight=w)
        pred[va] = m.predict(feats.iloc[va])
    return y - pred


def poids_station_annee(residus: np.ndarray, stations: np.ndarray, annees: np.ndarray,
                        seuil: float = SEUIL, poids: float = POIDS) -> tuple[np.ndarray, pd.DataFrame]:
    """Poids par ligne (1 ou `poids`) et table des station-années jugées (médiane, n, écartée)."""
    d = pd.DataFrame({"station": stations, "annee": annees, "r": residus})
    t = d.groupby(["station", "annee"])["r"].agg(mediane="median", n="count")
    t["ecartee"] = (t["mediane"].abs() > seuil) & (t["n"] >= MIN_JOURS)
    ecartee = pd.MultiIndex.from_arrays([stations, annees]).isin(t.index[t["ecartee"]])
    return np.where(ecartee, float(poids), 1.0), t
