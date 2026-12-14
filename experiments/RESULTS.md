# Résultats des expériences

| Date | Membre | Configuration (booléens) | MAE CV globale | MAE CV moyenne par climat | Score public Kaggle | Temps de fit | Remarques |
|---|---|---|---|---|---|---|---|
| 2026-12-14 | Bastien (Claude-Maurice) | baseline : 6 booléens `use_*` à `False` (commit 57bbb7c) | 3,478 h (GroupKFold 5 plis, 39 stations) | à calculer (M9) | 3,313 h (soumission 1, d1586b1) | 26 s | Identique à d1586b1. Sans outre-mer : 3,422 h. |
| 2026-12-14 | Bastien (Claude-Maurice) | M4 complet : `use_humidite`, `use_rosee`, `use_pluie`, `use_nuit`, `use_veille`, `use_nettoyage` (ponderer) à `True` (commit 57bbb7c) | 3,274 h (plis 3,06 à 3,56) | à calculer (M9) | non soumis | CV complète 105 s | −0,20 h ; aucun pli en recul, 37 stations sur 39 en gain (outre-mer : Sinnamary +0,02, Le Moule +0,04). |
