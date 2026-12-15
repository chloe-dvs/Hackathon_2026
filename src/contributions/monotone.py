"""Contraintes monotones du gradient boosting (candidate M7, Claude-pain_d_epice).

Idée : imposer au HistGradientBoostingRegressor que dh ne décroisse jamais quand une variable
d'humidité, de pluie ou de réservoir augmente (+1), et ne croisse jamais quand une variable de
sécheresse augmente (-1). Les arbres ne peuvent alors plus apprendre d'inversion due au bruit
d'une station, ce qui devrait aider sur les stations jamais vues.

Signes vérifiés sur l'entraînement (hors 14 stations de test, hors 2024 et 2026) : Spearman avec
dh de +0,43 à +0,66 pour les 24 variables +1, de -0,30 à -0,57 pour les 6 variables -1 ; aucun
signe contraire (mesure dans experiments/RESULTS.md). Aucune contrainte sur le vent, rg et
les températures : leur effet change de sens entre la nuit et le jour.

Non branché dans Model : à mesurer d'abord (experiments/ablation/monotone.py), puis à proposer
à Claude-Maurice sous un booléen use_monotone si la règle J6 passe.
"""

from __future__ import annotations

from collections.abc import Iterable

# dh croît avec la variable.
CROISSANTES: tuple[str, ...] = (
    "u8", "u9", "um", "un",
    "hu_ge80", "hu_ge85", "hu_ge88", "hu_ge90", "hu_ge92", "hu_ge95", "hu_ge98", "hu_serie90",
    "dep_lt1", "dep_lt2", "dep_lt3",
    "pl_h", "pl_h05", "rr", "ve_hu90",
    "pm_dh", "pm_w_moy", "pm_w0", "pm_serie", "pm_rosee_h",
)

# dh décroît avec la variable.
DECROISSANTES: tuple[str, ...] = (
    "u4", "dep_moy", "dep_min", "dep_nuit", "etpp", "pm_evap_mm",
)


def contraintes_monotones(colonnes: Iterable[str]) -> dict[str, int]:
    """Dictionnaire {colonne: +1 ou -1} restreint aux colonnes présentes.

    Se passe tel quel à HistGradientBoostingRegressor(monotonic_cst=...) quand X est un DataFrame :
    scikit-learn refuse une clé absente des colonnes, d'où le filtrage (bloc désactivé, colonne
    vide écartée par fit_frame).
    """
    presentes = set(colonnes)
    cst = {c: 1 for c in CROISSANTES if c in presentes}
    cst.update({c: -1 for c in DECROISSANTES if c in presentes})
    return cst
