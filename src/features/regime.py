"""Indicateur de régime des capteurs INRAE (booléen `use_regime_capteur` de Model).

Diagnostic de Gemini-Bernadette (docs/recherche/diagnostic_capteurs_et_erreurs.md, PR #40) :
à météo égale, la durée d'humectation mesurée saute d'environ +2,9 h/j entre 2015-2017 et
2019-2025 dans 33 stations d'entraînement sur 34 (changement de capteurs en 2018-2019).
La variable `regime_post2018` (année >= 2018) laisse le modèle séparer les deux régimes sans
jeter les années anciennes. Elle se calcule depuis la seule date : rien n'est appris, aucune
donnée de test n'est lue, et elle vaut 1 pour les années de test 2024 et 2026.
"""

from __future__ import annotations

import pandas as pd

ANNEE_RUPTURE = 2018


def regime_post2018(dates: pd.Series) -> pd.Series:
    """1 si l'année de la date est >= 2018, sinon 0 (float32)."""
    return (pd.to_datetime(dates).dt.year >= ANNEE_RUPTURE).astype("float32")


def bloc_regime(daily: pd.DataFrame, hourly: pd.DataFrame | None = None) -> pd.DataFrame:
    """Bloc journalier : une colonne `regime_post2018`, même index que daily."""
    return pd.DataFrame({"regime_post2018": regime_post2018(daily["date"]).to_numpy()}, index=daily.index)
