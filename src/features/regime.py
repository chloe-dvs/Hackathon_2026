"""Indicateurs de régime des capteurs INRAE (`use_regime_capteur` et `use_rupture_continue`).

Diagnostic de Gemini-Bernadette (docs/recherche/diagnostic_capteurs_et_erreurs.md, PR #40 ;
docs/recherche/residus_m6_et_rupture_continue.md) :
- à météo égale, la durée d'humectation mesurée saute d'environ +2,9 h/j entre 2015-2017 et
  2019-2025 dans 33 stations d'entraînement sur 34 ;
- l'analyse mensuelle montre que la bascule s'est faite progressivement sur 2017-2019 en deux
  vagues printanières (41 % fin 2017, 71 % juin 2018, 88 % avril 2019, plateau à 1,0 dès 2020).

Les deux variables (`regime_post2018` et `regime_part_reseau`) se calculent depuis la seule date,
de façon globale au réseau (jamais de date propre à une station) : rien n'est appris, aucune donnée
de test n'est lue, et les deux valent 1,0 pour les années de test 2024 et 2026.

Origine des jalons de `regime_part_reseau` : ils ont été mesurés une fois, hors de `fit`, sur la
cible des seules stations et années d'entraînement (analyse de Bernadette citée plus haut), puis
écrits en dur comme des constantes, au même titre qu'un hyperparamètre : `fit` ne les réapprend
pas, et ils ne changent pas si le code est relancé sur d'autres données d'entraînement. Le plateau
à 1,0 après 2020, donc en 2024 et 2026, est une hypothèse (régime des capteurs inchangé depuis), non
une mesure sur les années de test. Ce choix est à déclarer dans le rapport.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ANNEE_RUPTURE = 2018

# Jalons globaux de la part cumulée du réseau métropolitain basculée (train/, 2015-2025).
_ORIGINE = pd.Timestamp("2015-01-01")
_JALONS_JOURS = np.array(
    [
        (pd.Timestamp(d) - _ORIGINE).total_seconds() / 86400.0
        for d in (
            "2016-12-01",
            "2017-06-01",
            "2017-12-01",
            "2018-03-01",
            "2018-06-01",
            "2018-12-01",
            "2019-04-01",
            "2019-12-31",
        )
    ],
    dtype="float64",
)
_JALONS_PART = np.array([0.0, 0.26, 0.41, 0.56, 0.71, 0.74, 0.88, 1.0], dtype="float64")


def regime_post2018(dates: pd.Series) -> pd.Series:
    """1 si l'année de la date est >= 2018, sinon 0 (float32)."""
    return (pd.to_datetime(dates).dt.year >= ANNEE_RUPTURE).astype("float32")


def regime_part_reseau(dates: pd.Series) -> pd.Series:
    """Part cumulée globale du réseau basculée à la date (dans [0, 1], vaut 1 dès 2020 et en 2024/2026)."""
    dt = pd.to_datetime(dates)
    jours = (dt - _ORIGINE).dt.total_seconds().to_numpy(dtype="float64") / 86400.0
    part = np.interp(jours, _JALONS_JOURS, _JALONS_PART, left=0.0, right=1.0).astype("float32")
    return pd.Series(part, index=dates.index, dtype="float32")


def bloc_regime(daily: pd.DataFrame, hourly: pd.DataFrame | None = None) -> pd.DataFrame:
    """Bloc journalier : une colonne `regime_post2018`, même index que daily."""
    return pd.DataFrame({"regime_post2018": regime_post2018(daily["date"]).to_numpy()}, index=daily.index)


def bloc_rupture_continue(daily: pd.DataFrame, hourly: pd.DataFrame | None = None) -> pd.DataFrame:
    """Bloc journalier : une colonne `regime_part_reseau` (courbe continue globale), même index que daily."""
    return pd.DataFrame(
        {"regime_part_reseau": regime_part_reseau(daily["date"]).to_numpy()},
        index=daily.index,
    )
