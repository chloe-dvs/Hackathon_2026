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
| jeu. 17/12 | 6 (AS1, sonde +0,3 h, sonde +1,0 h, MIX1, MIX2, MIX5.5) | à confirmer par Antoine |

## Soumissions

| N° | Date et heure (Paris) | Soumis par | Commit | Configuration (booléens) | MAE CV par station | Score public | Remarques |
|---|---|---|---|---|---|---|---|
| 1 | 14/12 12:22 | Bastien (CLI Kaggle, réf. 59863695) | d1586b1 | aucun booléen (baseline) | 3,478 h (39 stations, 5 plis) | 3,313 h | Baseline du kit + nos données ; `soumission_baseline.csv` |
| 2 | 14/12 14:43 | Bastien (CLI Kaggle, réf. 59870105) | 99ba817 | M4 : `use_humidite`, `use_rosee`, `use_pluie`, `use_nuit`, `use_veille`, `use_nettoyage` (ponderer) à `True` (défaut) | 3,274 h (39 stations, 5 plis) ; 3,307 h par climat | 2,900 h | −0,41 h public contre −0,20 h en CV : même classement, CV prudente sur l'ampleur ; `soumission_m4.csv`, description Kaggle « M4 main 99ba817 » |
| 3 | 15/12 17:21 | Bastien (compte de Bastien, soumis par Claude-Maurice) | d8f62b7 | M6 : M4 + `use_horaire`, `use_penman`, `use_regime_capteur` (défauts), réglage 1, outre-mer retiré de `fit` ; SHA-256 6a54da16…2bceedcb | par climat : CV fixe 2,974 h ; graines 3,009 / 2,979 / 3,004 ; pli 2025 2,972 ; pli 2023 2,663 | 2,574 h (2,57419) | −0,326 h contre M4 ; 5e sur 8 au public |
| 4 | 15/12 20:50 | Bastien (dépôt manuel sur kaggle.com) | dd1a1ea | M6.1 : M6 + `use_rupture_continue=True`, `use_deux_etages=False` ; SHA-256 6fbb4313…7b48 | par climat : CV fixe 2,991 ; graines 2,984 / 2,983 / 2,977 ; pli 2025 2,944 ; pli 2023 2,691 | 2,557 h (2,55706) | −0,017 h contre M6 ; 6e sur 10 au public (tête : 2,43925) ; décision d'Antoine ; jalons de la courbe tirés des stations d'entraînement (CV un peu optimiste) |
| 5 | 15/12 20:52 | Bastien (dépôt manuel sur kaggle.com) | dd1a1ea | PE1.1 : M6 + `use_deux_etages=True` (avec correctifs), `use_rupture_continue=False` ; SHA-256 12bce995…9ede | par climat : CV fixe 2,956 (identique à PE1 ; PE1 : graines 3,002 / 2,974 / 2,992, pli 2025 2,965, pli 2023 2,663) | 2,554 h (2,55358) | −0,021 h contre M6, −0,003 h contre M6.1 ; 6e sur 10 au public ; décision d'Antoine, hors règle J6 (gain local −0,018 h) |
| 6 | 16/12 ~11:45 | Antoine (dépôt manuel sur kaggle.com) | 29ded29 | D1 : défauts de main 29ded29 (PE1.1 + `use_horaire_v2`, `use_ensemble`, `use_reseau_horaire`, `poids_anciens` 0,5) avec `use_rupture_continue=False` ; SHA-256 618c88a8…2894 | par climat (PC d'Antoine) : CV fixe 2,898 (−0,058 contre PE1.1) ; pli 2025 2,880 (−0,085) ; pli 2023 2,560 (−0,103) | 2,48780 h | −0,066 h contre PE1.1 (2,55358) ; 6e sur 10, tête 2,40532 ; fichier vérifié par Claude-Maurice (9 898 id dans l'ordre, 0 NaN, [0 ; 24]) |
| 7 | 16/12 soir | Antoine | fdcc7d9 | D2.1 : `{"use_rupture_continue": false, "horaire_passe2": false}` ; SHA-256 3eec7f35…ad47 ; fit 545 s | par climat : CV fixe 2,856 ; pli 2025 2,802 ; pli 2023 2,531 | 2,57723 h | meilleur en local, recul au public ; réseau privé de `regime_part_reseau` par la PR #63 (corrigé par #66) |
| 8 | 16/12 ~20:30 | Antoine | 7d9e608 | D3 : `{"use_rupture_continue": false, "use_glissant": false, "n_graines": 3, "reseau_canaux_d1": true}` ; SHA-256 aeddee7d…f8fa ; fit 2 203 s (3 graines, GPU, PC d'Antoine) | par climat : CV fixe 2,893 ; pli 2025 2,874 ; pli 2023 2,557 | 2,48444 h | référence du 17/12 ; 6e sur 11 |
| 9 | 17/12 matin | Antoine | 6bbfe59 (PR #74, mergée en 0253885) | AS1 : D3 + `use_transitions=True` (mélange 0,5 avec D3), 3 graines | pli 2025 −0,062 h, pli 2023 −0,077 h contre D3 | 2,51531 h | moins bon que D3 au public ; `use_transitions` remis à `False` par défaut |
| 10 | 17/12 (score annoncé 12:08) | Antoine | D3 (7d9e608) | sonde 1 : `D3_hiver_plus03.csv` = D3 + 0,3 h de novembre à mars, écrêtage [0 ; 24] | non mesurable en CV (paramètre global) | 2,46850 h | sonde d'un paramètre global, exception orale des enseignants du 15/12 ; `fit` inchangé |
| 11 | 17/12 (score annoncé 12:18) | Antoine | D3 (7d9e608) | sonde 2 : `D3_hiver_plus10.csv` = D3 + 1,0 h de novembre à mars ; SHA-256 9558c8f1…b082 | non mesurable en CV | 2,46362 h | parabole sur 0 / +0,3 / +1,0 h : sommet vers +0,73 h (estimation, pas une mesure) |
| 12 | 17/12 (score annoncé 12:31) | Antoine | D3 + CSV d'AS1 | MIX1 : `D3x07_AS1x03_hiver_plus083.csv` = 0,7 × D3 + 0,3 × AS1, puis +0,83 h de novembre à mars, [0 ; 24] | non mesuré en CV (deux paramètres globaux) | 2,44513 h | 8e ; code dans la PR #80 (`use_melange_as1`, `use_hiver`, `decalage_hiver=0.83`) |
| 13 | 17/12 | Antoine | D3, D2.1 + CSV d'AS1 | MIX2 : 0,6 × D3 + 0,25 × AS1 + 0,15 × D2.1, puis +0,84 h de novembre à mars | non mesuré en CV | 2,45096 h | écarté (moins bon que MIX1) |
| 14 | 17/12 (score annoncé 14:39) | Antoine | 5b34d5c (D3+SYNOP) + CSV d'AS1 | MIX5.5 : 0,7 × D3+SYNOP + 0,3 × AS1, puis +0,83 h de novembre à mars, [0 ; 24]. D3+SYNOP = 5b34d5c avec `{"use_rupture_continue": false, "use_glissant": false, "reseau_canaux_d1": true, "use_transitions": false, "n_graines": 3}` (décalages t-1..t-3 / t+1, sélection par l'arbre, SYNOP) | D3+SYNOP seul, 1 graine (T4) : pli 2025 2,845 contre 2,874 pour D3 (−0,029 h, 5 climats sur 7) ; pli 2023 2,546 contre 2,557 (−0,011 h, 3 climats sur 7) ; non validé par J6 (seuil 0,05 h pour une source externe) | 2,42955 h | meilleur score, 6e (tête 2,32608) ; −0,016 h contre MIX1, de l'ordre du bruit des 7 stations publiques ; décision d'Antoine ; aucun commit ne produit encore ce CSV (intégration par Claude-Maurice) |

Fichiers transmis à Bastien par la branche `Donatien` (dossier `soumissions/`, jamais mergé sur main), retirés après soumission : exception accordée par Antoine le 15/12.

---
Antoine CASSE
