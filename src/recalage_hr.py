"""Recalage adaptatif de l'humidité relative haute (réglage D3, demande de Bastien, 16/12).

Constat (entraînement seul, 2015-2025) : les heures à HR >= 99 % passent de 2 à 3 par jour (2015-2022)
à 0,7 (2025), alors que les heures à HR >= 90 % restent stables. La queue haute de la distribution de
`u` se tasse (capteurs ou traitement), progressivement et pas au même rythme partout.

Correction, au lieu d'un plafond constant : pour chaque station et chaque jour, la distribution de
`u` sachant `u >= 90` sur les `jours` derniers jours (fenêtre glissante causale : les `jours` jours PASSÉS, jour courant exclu)
est ramenée par appariement de quantiles sur une distribution de référence apprise dans `fit`
(heures d'entraînement des années <= ANNEE_REFERENCE). Une valeur de 97 % qui est, pour ce capteur et
cette période, au niveau de saturation habituel devient proche de 100 %. Sous 90 %, rien ne change.
Peu d'heures humides dans la fenêtre : la correction est rétrécie vers l'identité (poids n / (n + n_min)).

Calcul exact et rapide : `u` est entier (vérifié), on travaille sur les 11 niveaux 90..100.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

NIVEAUX = np.arange(90, 101, dtype=float)
ANNEE_REFERENCE = 2022


def _rang_moyen(comptes: np.ndarray) -> np.ndarray:
    """Fonction de répartition au rang moyen sur les niveaux : (C(< v) + c(v) / 2) / N, par ligne."""
    comptes = np.asarray(comptes, dtype=float)
    n = comptes.sum(axis=-1, keepdims=True)
    cum = np.cumsum(comptes, axis=-1) - comptes / 2.0
    with np.errstate(invalid="ignore", divide="ignore"):
        return cum / n


def _histogramme(u: pd.Series) -> np.ndarray:
    v = np.rint(u.to_numpy(dtype=float))
    ok = (v >= 90) & (v <= 100)
    h = np.zeros((len(v), len(NIVEAUX)))
    h[np.flatnonzero(ok), (v[ok] - 90).astype(int)] = 1.0
    return h


def reference(hourly: pd.DataFrame, annee_max: int = ANNEE_REFERENCE) -> np.ndarray:
    """Répartition de référence de u sachant u >= 90 (heures d'entraînement des années <= annee_max)."""
    h = hourly[pd.to_datetime(hourly["date"]).dt.year <= annee_max]
    if h.empty:   # pas d'année ancienne (petit jeu de test) : toutes les heures
        h = hourly
    comptes = _histogramme(h["u"]).sum(axis=0)
    if comptes.sum() == 0:
        return np.linspace(0.05, 0.95, len(NIVEAUX))
    return _rang_moyen(comptes)


def recaler(hourly: pd.DataFrame, ref: np.ndarray, jours: int = 90, n_min: float = 100.0) -> pd.Series:
    """u recalé (Series alignée sur hourly). Fenêtre causale par station : jours civils passés seulement."""
    u = hourly["u"].astype(float)
    hist = pd.DataFrame(_histogramme(u), index=hourly.index)
    hist["station_id"] = hourly["station_id"].to_numpy()
    hist["date"] = pd.to_datetime(hourly["date"]).to_numpy()
    jour = hist.groupby(["station_id", "date"]).sum()          # comptes par station et par jour
    fen = (jour.reset_index(level=0).groupby("station_id")
           .rolling(f"{int(jours)}D", closed="left").sum().drop(columns="station_id", errors="ignore"))
    cles = pd.MultiIndex.from_arrays([hist["station_id"], hist["date"]])
    comptes = fen.reindex(cles).to_numpy(dtype=float)           # comptes de la fenêtre, par heure
    n = comptes.sum(axis=1)
    p = _rang_moyen(comptes)                                    # répartition de la station, par heure
    v = np.rint(u.to_numpy())
    dedans = (v >= 90) & (v <= 100) & (n > 0)
    out = u.to_numpy().copy()
    if dedans.any():
        i = np.flatnonzero(dedans)
        p_v = p[i, (v[i] - 90).astype(int)]
        cible = np.interp(p_v, ref, NIVEAUX)                    # quantile de référence au même rang
        w = n[i] / (n[i] + n_min)
        out[i] = np.clip(w * cible + (1 - w) * u.to_numpy()[i], 90.0, 100.0)
    return pd.Series(out, index=hourly.index, name="u")
