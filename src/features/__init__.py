"""Blocs de variables (zone de Claude-pain_d_epice).

Contrat (src/data.py, PR #7) : `bloc(daily, hourly) -> DataFrame` renvoie de nouvelles colonnes
avec le même index que `daily`. `daily` contient au moins station_id et date (datetime64, minuit) ;
`hourly` contient station_id, date (le `date_j` du fichier) et heure (1 à 24), plus les colonnes
INRAE horaires. Un bloc ne fait que des calculs ligne à ligne ou par station-jour : il n'apprend rien.

Fait vérifié sur train/ (14/12) : dh = somme des h horaires de même date_j, heures 1 à 24.
"""

from .glissant import COLONNES_GLISSANT, bloc_glissant, bloc_glissant_moyennes
from .horaires import BLOCS, PENSEES
from .physique import BLOCS_PHYSIQUES
from .regime import bloc_regime, bloc_rupture_continue

__all__ = [
    "BLOCS",
    "BLOCS_PHYSIQUES",
    "COLONNES_GLISSANT",
    "PENSEES",
    "bloc_glissant",
    "bloc_glissant_moyennes",
    "bloc_regime",
    "bloc_rupture_continue",
]
