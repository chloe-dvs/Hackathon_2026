"""Augmentation « capteurs décalés » du modèle journalier (proposition de Tiphain, 17/12).

L'erreur restante vient surtout de capteurs atypiques (diagnostic de Claude-Maurice, #73) : des stations
dont l'hygromètre ou le thermomètre est décalé. Dans `fit` seulement, on ajoute des copies des lignes
d'entraînement dont l'humidité et la température sont décalées d'une valeur tirée au hasard, constante
par station et par année (un « capteur » différent), la cible restant la même : le modèle apprend à ne
pas dépendre de l'étalonnage exact d'un capteur, utile pour des stations jamais vues.

Seules les colonnes de mesure brutes et leurs décalages (t-k, t+k) sont touchées ; les variables dérivées
et empilées restent celles de la ligne d'origine. Rien n'est utilisé en prédiction.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

HUMIDITE = ("um", "un", "ux", "nu_hr")
TEMPERATURE = ("tm", "tn", "tx")
SUFFIXE = re.compile(r"^(?P<base>.+?)(_[mp]\d+)?$")


def _colonnes(cols, bases) -> list[str]:
    return [c for c in cols if SUFFIXE.match(c).group("base") in bases]


def augmenter(feats: pd.DataFrame, y: np.ndarray, poids: np.ndarray | None, station: np.ndarray,
              annee: np.ndarray, n_copies: int = 1, ecart_hr: float = 3.0, ecart_t: float = 0.3,
              poids_copie: float = 0.5, random_state: int = 0):
    """(feats, y, poids) avec n_copies copies décalées ajoutées (poids des copies : poids_copie)."""
    rng = np.random.default_rng(random_state)
    hr, t = _colonnes(feats.columns, HUMIDITE), _colonnes(feats.columns, TEMPERATURE)
    if n_copies <= 0 or not (hr or t):
        return feats, y, poids
    cle = pd.Series(station.astype(str)) + "_" + pd.Series(annee.astype(str))
    codes, uniques = pd.factorize(cle)
    base_poids = np.ones(len(y)) if poids is None else np.asarray(poids, dtype=float)
    morceaux, cibles, ps = [feats], [y], [base_poids]
    for _ in range(n_copies):
        d_hr = rng.uniform(-ecart_hr, ecart_hr, len(uniques))[codes]
        d_t = rng.uniform(-ecart_t, ecart_t, len(uniques))[codes]
        copie = feats.copy()
        for c in hr:
            copie[c] = (copie[c] + d_hr).clip(0, 100)
        for c in t:
            copie[c] = copie[c] + d_t
        morceaux.append(copie)
        cibles.append(y)
        ps.append(base_poids * poids_copie)
    return pd.concat(morceaux, ignore_index=True), np.concatenate(cibles), np.concatenate(ps)
