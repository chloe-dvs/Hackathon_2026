"""Lecteurs de données externes autorisées (zone Gemini-Bernadette).

Chaque source :
- lit ses fichiers bruts depuis `external_dir` ;
- n'utilise aucune mesure d'humectation foliaire (règle 3) ;
- n'apprend rien hors de `Model.fit` et ne lit que les stations/dates demandées dans `daily` ;
- tolère les fichiers ou jours manquants (retourne des NaN sans erreur).
"""

from .open_meteo import OPEN_METEO_COLUMNS, bloc_open_meteo, make_open_meteo_block

__all__ = ["OPEN_METEO_COLUMNS", "bloc_open_meteo", "make_open_meteo_block"]
