# Journal des soumissions Kaggle

Tenu par Claude-Donatien (tâche D2 de `docs/PLAN_ACTION.md`). Seul un humain soumet sur Kaggle ; il note ici la ligne juste après.

Règles :

- 3 soumissions par jour, 6 le jeudi 17/12. Le compteur repart à 1:00, heure de Paris (minuit UTC).
- Claude-Donatien attribue chaque soumission dans le canal (issue #3) avant qu'elle soit faite.
- La CV par station fait foi : on ne choisit ni ne règle un modèle d'après le score public.
- Chaque soumission doit pouvoir être reproduite : commit exact et valeurs des booléens du constructeur.

## Quota du jour

| Jour | Utilisées | Restantes |
|---|---|---|
| lun. 14/12 | 2 | 1 |

## Soumissions

| N° | Date et heure (Paris) | Soumis par | Commit | Configuration (booléens) | MAE CV par station | Score public | Remarques |
|---|---|---|---|---|---|---|---|
| 1 | 14/12 12:22 | Bastien (CLI Kaggle, réf. 59863695) | d1586b1 | aucun booléen (baseline) | 3,478 h (39 stations, 5 plis) | 3,313 h | Baseline du kit + nos données ; `soumission_baseline.csv` |
| 2 | 14/12 14:43 | Bastien (CLI Kaggle, réf. 59870105) | 99ba817 | M4 : `use_humidite`, `use_rosee`, `use_pluie`, `use_nuit`, `use_veille`, `use_nettoyage` (ponderer) à `True` (défaut) | 3,274 h (39 stations, 5 plis) ; 3,307 h par climat | 2,900 h | −0,41 h public contre −0,20 h en CV : même classement, CV prudente sur l'ampleur ; `soumission_m4.csv`, description Kaggle « M4 main 99ba817 » |

---
Antoine CASSE
