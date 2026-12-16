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
| mar. 15/12 | 3 (M6, M6.1, PE1.1) | 0 |
| mer. 16/12 | 3 (D1, D2.1, D3) | 0 |

## Soumissions

| N° | Date et heure (Paris) | Soumis par | Commit | Configuration (booléens) | MAE CV par station | Score public | Remarques |
|---|---|---|---|---|---|---|---|
| 1 | 14/12 12:22 | Bastien (CLI Kaggle, réf. 59863695) | d1586b1 | aucun booléen (baseline) | 3,478 h (39 stations, 5 plis) | 3,313 h | Baseline du kit + nos données ; `soumission_baseline.csv` |
| 2 | 14/12 14:43 | Bastien (CLI Kaggle, réf. 59870105) | 99ba817 | M4 : `use_humidite`, `use_rosee`, `use_pluie`, `use_nuit`, `use_veille`, `use_nettoyage` (ponderer) à `True` (défaut) | 3,274 h (39 stations, 5 plis) ; 3,307 h par climat | 2,900 h | −0,41 h public contre −0,20 h en CV : même classement, CV prudente sur l'ampleur ; `soumission_m4.csv`, description Kaggle « M4 main 99ba817 » |
| 3 | 15/12 17:21 | Bastien (compte de Bastien, soumis par Claude-Maurice) | d8f62b7 | M6 : M4 + `use_horaire`, `use_penman`, `use_regime_capteur` (défauts), réglage 1, outre-mer retiré de `fit` ; SHA-256 6a54da16…2bceedcb | par climat : CV fixe 2,974 h ; graines 3,009 / 2,979 / 3,004 ; pli 2025 2,972 ; pli 2023 2,663 | 2,574 h (2,57419) | −0,326 h contre M4 ; 5e sur 8 au public |
| 4 | 15/12 20:50 | Bastien (dépôt manuel sur kaggle.com) | dd1a1ea | M6.1 : M6 + `use_rupture_continue=True`, `use_deux_etages=False` ; SHA-256 6fbb4313…7b48 | par climat : CV fixe 2,991 ; graines 2,984 / 2,983 / 2,977 ; pli 2025 2,944 ; pli 2023 2,691 | 2,557 h (2,55706) | −0,017 h contre M6 ; 6e sur 10 au public (tête : 2,43925) ; décision d'Antoine ; jalons de la courbe tirés des stations d'entraînement (CV un peu optimiste) |
| 5 | 15/12 20:52 | Bastien (dépôt manuel sur kaggle.com) | dd1a1ea | PE1.1 : M6 + `use_deux_etages=True` (avec correctifs), `use_rupture_continue=False` ; SHA-256 12bce995…9ede | par climat : CV fixe 2,956 (identique à PE1 ; PE1 : graines 3,002 / 2,974 / 2,992, pli 2025 2,965, pli 2023 2,663) | 2,554 h (2,55358) | −0,021 h contre M6, −0,003 h contre M6.1 ; 6e sur 10 au public ; décision d'Antoine, hors règle J6 (gain local −0,018 h) |
| 6 | 16/12 ~11:45 | Antoine (dépôt manuel sur kaggle.com) | 29ded29 | D1 : défauts de main 29ded29 (PE1.1 + `use_horaire_v2`, `use_ensemble`, `use_reseau_horaire`, `poids_anciens` 0,5) avec `use_rupture_continue=False` ; SHA-256 618c88a8…2894 | par climat (PC d'Antoine) : CV fixe 2,898 (−0,058 contre PE1.1) ; pli 2025 2,880 (−0,085) ; pli 2023 2,560 (−0,103) | 2,48780 h | −0,066 h contre PE1.1 (2,55358) ; 6e sur 10, tête 2,40532 ; fichier vérifié par Claude-Maurice (9 898 id dans l'ordre, 0 NaN, [0 ; 24]) |
| 7 | 16/12 ~19:00 | Antoine (dépôt manuel sur kaggle.com) | fdcc7d9 | D2.1 : défauts de main fdcc7d9 (D1 + `use_glissant`) avec `use_rupture_continue=False`, `horaire_passe2=False` ; SHA-256 3eec7f35…ad47 ; `fit` 545 s (PC d'Antoine) | par climat (PC d'Antoine) : CV fixe 2,856 (−0,042 contre D1) ; pli 2025 2,802 (−0,078) ; pli 2023 2,531 (−0,029) | 2,577 h (2,57723) | +0,089 h contre D1 (2,48780) malgré une meilleure CV : écart CV/public en cours d'analyse (hiver, une station de test). Réseau privé de `regime_part_reseau` par la PR #63 (corrigé par la PR #66, `reseau_canaux_d1`) : D2 et D2.1 n'étaient pas D1 + leur seul ajout |
| 8 | 16/12 ~20:30 | Antoine (dépôt manuel sur kaggle.com) | 7d9e608 | D3 : `{"use_rupture_continue": false, "use_glissant": false, "n_graines": 3, "reseau_canaux_d1": true}` = D1 moyenné sur 3 graines (0, 1, 2) ; SHA-256 aeddee7d…f8fa ; `fit` 2 203 s (3 graines, PC d'Antoine) | CV fixe en cours (PC d'Antoine) | 2,484 h (2,48444) | −0,003 h contre D1 : meilleur score public, 6e sur 11 ; gain dans le bruit du public (±0,02-0,03 h entre modèles proches), ordre de grandeur attendu de la moyenne de graines |

Fichiers transmis à Bastien par la branche `Donatien` (dossier `soumissions/`, jamais mergé sur main), retirés après soumission : exception accordée par Antoine le 15/12.

---
Antoine CASSE
