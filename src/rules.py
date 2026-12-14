"""Garde-fous sur les données (sujet officiel, sections 3 et 5).

Interdit pour entraîner ou régler un modèle :
- toute donnée des 14 stations de test, quelle que soit la variable et l'année ;
- toute donnée des années de test 2024 et 2026, quelle que soit la source.

Les noms de colonnes réels dépendent des fichiers Kaggle : les passer en paramètre.
"""

from __future__ import annotations

import unicodedata

import pandas as pd

TEST_YEARS = frozenset({2024, 2026})

# Stations de test par type climatique (sujet, figure 1).
TEST_STATIONS_BY_CLIMATE = {
    "1 Montagne": ["Chaux-des-Prés", "Laqueuille"],
    "2 Semi-continental": ["Bergheim", "Mirecourt"],
    "3 Océanique dégradé": ["Le Pin-au-Haras", "Mons-en-Chaussée"],
    "4 Océanique altéré": ["Le Rheu", "Montreuil-Bellay"],
    "5 Océanique franc": ["Ploudaniel", "Saint-Laurent-de-la-Prée"],
    "7 Bassin du Sud-Ouest": ["Auzeville-Tolosane", "Prigonrieux"],
    "8 Méditerranéen franc": ["Avignon", "Gruissan"],
}
TEST_STATION_NAMES = frozenset(n for names in TEST_STATIONS_BY_CLIMATE.values() for n in names)


def normalize_name(name: str) -> str:
    """Minuscules, sans accents, tirets et espaces unifiés, pour comparer des noms de stations."""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return " ".join(s.lower().replace("-", " ").replace("_", " ").split())


_TEST_NORMALIZED = frozenset(normalize_name(n) for n in TEST_STATION_NAMES)


def is_test_station(name: str) -> bool:
    """Vrai si le nom correspond à une station de test (le nom peut contenir un suffixe, ex. 'AVIGNON INRAE')."""
    norm = normalize_name(name)
    return any(norm == t or norm.startswith(t + " ") for t in _TEST_NORMALIZED)


def allowed_for_training(df: pd.DataFrame, date_col: str, station_name_col: str) -> pd.DataFrame:
    """Retourne uniquement les lignes autorisées pour l'entraînement ou le réglage."""
    years = pd.to_datetime(df[date_col]).dt.year
    forbidden = years.isin(TEST_YEARS) | df[station_name_col].map(is_test_station)
    return df.loc[~forbidden].copy()


def assert_training_allowed(df: pd.DataFrame, date_col: str, station_name_col: str) -> None:
    """Lève une erreur si une ligne interdite est présente. À appeler au début de Model.fit."""
    years = pd.to_datetime(df[date_col]).dt.year
    bad_years = sorted(set(years[years.isin(TEST_YEARS)]))
    bad_stations = sorted({s for s in df[station_name_col].unique() if is_test_station(s)})
    if bad_years or bad_stations:
        raise ValueError(
            "Données interdites dans l'entraînement : "
            f"années de test {bad_years}, stations de test {bad_stations}"
        )
