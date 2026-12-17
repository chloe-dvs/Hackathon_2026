# Résultats des expériences

| Date | Membre | Configuration (booléens) | MAE CV globale | MAE CV moyenne par climat | Score public Kaggle | Temps de fit | Remarques |
|---|---|---|---|---|---|---|---|
| 2026-12-14 | Bastien (Claude-Maurice) | baseline : 6 booléens `use_*` à `False` (commit 57bbb7c) | 3,478 h (GroupKFold 5 plis, 39 stations) | 3,575 h (7 types, T6 absent du train ; recalculé sur 99ba817) | 3,313 h (soumission 1, d1586b1) | 26 s | Identique à d1586b1. Sans outre-mer : 3,422 h (MAE globale, outre-mer retiré de l'entraînement **et** de l'évaluation ; ne mesure pas l'effet de l'outre-mer à l'entraînement). |
| 2026-12-14 | Bastien (Claude-Maurice) | M4 complet : `use_humidite`, `use_rosee`, `use_pluie`, `use_nuit`, `use_veille`, `use_nettoyage` (ponderer) à `True` (commit 57bbb7c) | 3,274 h (plis 3,06 à 3,56) | 3,307 h (−0,27 h ; recalculé sur 99ba817) | 2,900 h (soumission 2, 99ba817) | CV complète 105 s | −0,20 h ; aucun pli en recul, 37 stations sur 39 en gain (outre-mer : Sinnamary +0,02, Le Moule +0,04). Gain dans les 7 types : 0,13 à 0,41 h (T2 −0,41, T5 −0,35). |
| 2026-12-14 | Tiphain (Claude-pain_d_epice) | P3, référence physique (hors `Model`) : dh = nombre d'heures où HR ≥ seuil, seuil choisi sur les stations d'entraînement de chaque pli (`experiments/tot/arbre.py`) | 4,052 h (GroupKFold 5 plis, 39 stations ; 4,033 h en moyenne par station de métropole) | non mesurée (calculée avant `src.cv`) | – | quelques s | Plancher physique : M4 fait −0,78 h. |
| 2026-12-15 | Bastien (Claude-Maurice) | M4 complet entraîné **sans** les 4 stations d'outre-mer, contre M4 complet avec (fd37308) ; mêmes plis, évaluation sur les 35 stations de métropole | — | écart sans − avec : partition fixe +0,006 h ; graines 0/1/2 −0,005, −0,003, +0,003 ; pli 2025 −0,026 (fixe), −0,016, −0,016, +0,001 (graines) | — | — | Non retenu (règle J6) : aucun écart au-delà du seuil de 0,02 h sur les partitions, et pli 2025 −0,010 h en moyenne sur 3 graines. On garde l'outre-mer. Ses heures UTC décalent la nuit de 3 à 4 h. Script ponctuel, non versionné. |

## P5 : ablation des booléens de `Model` (pain_d_epice, 15/12/2026)

Code de main b9bac4e, `python -m src.cv` : CV par station (GroupKFold 5 plis, 39 stations), 3 partitions aléatoires (`--graines 0,1,2`), pli 2025 (`--annees-val 2025`). Chaque ligne retire un bloc, les autres restent à `True`. Δ = MAE moyenne par climat sans le bloc moins celle du modèle complet : positif, le bloc aide. Verdicts J6 de Claude-Donatien (issue #3, 15/12).

Environnement de calcul : Python 3.10.11, numpy 2.2.6, pandas 2.3.3, scikit-learn 1.7.2 (différent de `requirements.txt`). La référence vaut 3,322 h ici contre 3,307 h dans l'environnement commun : les Δ sont comparables entre eux, pas les valeurs absolues.

| Bloc retiré | MAE globale, CV stations | Δ climat, CV stations | Types de climat dégradés | Δ climat, graines 0 / 1 / 2 | Δ climat, pli 2025 | Verdict J6 |
|---|---|---|---|---|---|---|
| aucun (M4 complet) | 3,277 h | 3,322 h (valeur) | – | 3,312 / 3,329 / 3,316 h (valeurs) | 3,201 h (valeur) | référence |
| `use_pluie` | +0,097 | +0,106 | 7 sur 7 | +0,131 / +0,122 / +0,120 | +0,115 | retenu |
| `use_veille` | +0,047 | +0,051 | 7 sur 7 | +0,063 / +0,053 / +0,061 | +0,083 | retenu |
| `use_nettoyage` | +0,004 | +0,027 | 3 sur 7 | +0,035 / +0,039 / +0,033 | +0,049 | non retenu comme contribution (gain porté par T2, une station, et T5) ; reste à `True`, décision au tableau J6 |
| `use_nuit` | +0,016 | +0,007 | 4 sur 7 | +0,019 / +0,014 / +0,015 | +0,016 | sous le bruit |
| `use_rosee` | +0,002 | −0,015 | 2 sur 7 | +0,002 / −0,006 / −0,007 | +0,008 | sous le bruit |
| `use_humidite` | +0,003 | −0,005 | 3 sur 7 | +0,010 / +0,000 / +0,005 | −0,012 | sous le bruit |
| `use_humidite` et `use_rosee` (choix de l'arbre) | +0,006 | +0,003 | 5 sur 7 | +0,018 / +0,013 / +0,004 | +0,016 | sous le bruit : rien à gagner à les retirer |
| les six (baseline) | +0,197 | +0,271 | 7 sur 7 | +0,266 / +0,275 / +0,260 | +0,328 | – |

Écart-type de la MAE par climat entre graines : 0,009 h. Script : `experiments/ablation/ablation_p5.sh` ; sorties JSON : `experiments/ablation/resultats_stations/`, `resultats_graines/`, `resultats_2025/`.

## Blocs physiques horaires (pain_d_epice, 15/12/2026)

Formules de Gemini-Bernadette (`docs/recherche/modeles_physiques_formules.md`), codées dans `src/features/physique.py` sans paramètre appris : surface exposée sous le point de rosée (`i5 − Td`), CART de Gleason et Kim, réservoir foliaire Penman-Monteith, DPD à hystérésis. Mesure avec `python -m src.cv` sur M4 (code de main a2366c6 + ces blocs) : CV par station (GroupKFold 5 plis, 39 stations), graines 0,1,2, pli 2025. Même environnement que P5 (pandas 2.3.3, scikit-learn 1.7.2) : comparer les écarts, pas les valeurs absolues. Script : `experiments/ablation/ablation_physique.sh`, exécuté sur la version intermédiaire de `Model` qui avait un booléen par bloc ; sorties dans `experiments/ablation/physique/` (climatologie de station : `complet_station.txt`).

| Configuration | MAE globale, CV stations | Climat, CV stations | Types meilleurs que M4 | Climat, graines 0 / 1 / 2 | Climat, pli 2025 |
|---|---|---|---|---|---|
| M4 (aucun bloc physique) | 3,277 | 3,322 (+0,000) | 0/7 | 3,312 / 3,329 / 3,316 | 3,201 (+0,000) |
| M4 + 4 blocs physiques | 3,198 | 3,234 (−0,088) | 7/7 | 3,234 / 3,241 / 3,244 | 3,130 (−0,071) |
| … sans surface | 3,194 | 3,240 (−0,082) | 6/7 | 3,237 / 3,250 / 3,256 | 3,132 (−0,069) |
| … sans CART | 3,190 | 3,225 (−0,097) | 7/7 | 3,234 / 3,237 / 3,241 | 3,132 (−0,069) |
| … sans Penman | 3,237 | 3,274 (−0,048) | 7/7 | 3,286 / 3,300 / 3,290 | 3,157 (−0,044) |
| … sans hystérésis | 3,187 | 3,232 (−0,090) | 7/7 | 3,234 / 3,245 / 3,255 | 3,128 (−0,073) |
| M4 + Penman seul | 3,194 | 3,239 (−0,083) | 7/7 | 3,245 / 3,242 / 3,256 | 3,128 (−0,073) |
| M4 + 4 blocs + pondération par climat | 3,186 | 3,229 (−0,093) | 7/7 | 3,229 / 3,247 / 3,247 | 3,122 (−0,079) |

- **Retenu : `use_penman` seul** (seul bloc branché dans `Model`). Seul, il apporte presque tout le gain des quatre blocs : −0,083 h par climat en CV stations, −0,067 / −0,087 / −0,060 h sur les graines, −0,073 h sur le pli 2025, 7 types sur 7. Surface, CART et hystérésis restent sous le bruit (0,02 h) en sa présence : non branchés.
- **Rejeté : climatologie de station** (moyennes des entrées météo de chaque station, `bloc_station`, non branché) : 3,190 h global mais 3,252 h par climat (+0,018 h), graines 3,229 / 3,260 / 3,260 h (+0,005 à +0,019 h), pertes sur T1, T2, T5. Avec 35 stations, le modèle mémorise le site.
- **Rejeté : pondération par climat** (chaque type pèse autant dans `fit`) : −0,005 h par climat, graines −0,005 / +0,006 / +0,003 h, sous le bruit. De plus, le fichier des types de climat ne sert qu'à la validation (Bernadette, décision de Donatien) : code retiré.
- **Exploration (hors CV, entraînement seul) :** la MAE brute de `pm_dh` (heures de réservoir mouillé) vaut 3,91 h contre `dh` (référence P3 : 4,05 h). Avec un seuil de 0,05 mm et une évaporation doublée, elle descend à 3,58 h : piste M7 « calage du réservoir dans `fit` ».

## Pistes M7 de pain_d_epice : contraintes monotones et recul T8 (15/12/2026)

Mesures sur ma machine (mêmes versions que ci-dessus : comparer les écarts), MAE moyenne par climat, outre-mer retiré.

- **Rejeté : contraintes monotones** (`experiments/pistes_rejetees/monotone.py`, non branché ; 24 variables +1, 6 variables −1, signes vérifiés par Spearman). Sur M4 + Penman : +0,008 h en CV fixe, +0,011 / +0,018 / +0,005 h sur les graines, +0,019 h sur le pli 2025. Sur M6 sans horaire (réglage 1) : +0,016 h en CV fixe. Sorties : `experiments/ablation/monotone/m4_penman/`, `experiments/ablation/m7_rapide/`.
- **Limite du modèle horaire (pour le rapport) :** le recul de `use_horaire` sur T8 (+0,044 h ici, +0,055 h chez Antoine) vient d'une seule station d'entraînement, Fourques (+0,76 h, 174 % du recul, chaque année). Sans elle, T8 gagne 0,036 h. À Fourques, l'horaire surestime les jours secs et courts (+1,2 et +1,9 h), alors que ses entrées horaires sont normales pour T8 : comportement propre au capteur, non corrigé (piste abandonnée, décision de Donatien). Script : `experiments/ablation/t8_horaire.py` ; analyse : `experiments/ablation/t8_horaire/analyse.txt`.
- **Rejeté : correction du biais par groupe de stations** (`experiments/pistes_rejetees/correction_biais.py`, non branché). Méthode : décalage = médiane des résidus hors pli par groupe, appris sur les autres plis et appliqué aux stations tenues à part. Simulation sur les OOF de M6 (sans indicateur 2018), MAE par climat : k-moyennes sur la climatologie des entrées (k = 1 à 6, seuil 0 ou 2 h, avec ou sans rétrécissement) : −0,001 à +0,011 h toutes années, jusqu'à +0,030 h sur 2025. Même l'oracle par type de Joly (impossible en test) dégrade : +0,000 à +0,032 h. Le biais d'un site ne se transmet pas aux autres stations de son climat. Sorties : `experiments/ablation/correction_biais_simulation.txt`.
- **Rejeté : jours saturés** (`experiments/pistes_rejetees/jours_satures.py`, non branché). Le modèle à deux étages est étendu à une masse en 24 h (2,8 % des jours) : médiane d'un mélange à trois parts. Sur M6 sans horaire, CV fixe, par climat : 2,998 h contre 2,993 h pour PE1.1 (+0,005 h ; gain sur T4, T5 et T8, recul sur T1, T2 et T3). Sortie : `experiments/ablation/pe1_rapide/stations/jours_satures.txt`.
- **Temps d'entraînement complet (règle des 6 h)**, mesuré le 15/12 sur le PC d'Antoine avec `run.py`, main b4299cb, réglages par défaut (horaire, Penman, rupture des capteurs, deux étages) : 24 cœurs, `fit` 224 s et `predict` 7 s ; 4 cœurs, `fit` 262 s et `predict` 10 s ; mémoire maximale 2,8 Go ; prédictions identiques entre 4 et 24 cœurs. Repère : PE1 seul, 190 s de `fit` et 8 s de prédiction. Estimations non mesurées : 10 à 20 min sur Kaggle, environ 1 h sur un conteneur mono-cœur. Marge large sous 6 h.
- **Rejeté : NASA POWER Hourly** (source externe, `use_nasa_power`, testée le 15/12 sur le PC d'Antoine, non intégrée). MAE moyenne par climat, M6 contre M6 + NASA POWER : CV fixe 2,974 contre 2,996 h (journalier seul : 2,982 h) ; pli 2025 2,972 contre 2,997 h ; pli 2023 2,663 contre 2,711 h ; T5 recule sur les trois. Seuil pour une source externe : −0,050 h. Détail dans `external_data.md` (Candidate 2).
- **Version D1** (nuit du 15 au 16/12, PC d'Antoine, RTX 5070 8 Go, Python 3.14.5, versions de `requirements.txt`, `experiments/d1/mesures_d1.py`). D1 = défauts de `Model` sur cette branche : PE1.1 (`use_rupture_continue=False`) + `use_horaire_v2` (toutes les heures, variables longues, deuxième passe, XGBoost GPU) + `poids_anciens=0,5` avant 2019 + `use_ensemble` (médiane base, LightGBM, XGBoost, CatBoost) + `use_reseau_horaire` (Conv1d + GRU sur fenêtres de 48 h, empilé hors pli). Référence PE1.1 sur la même machine : CV fixe 2,956 h, pli 2025 2,965 h, pli 2023 2,663 h. MAE moyenne par climat : **D1 CV fixe 2,898 h (−0,058 ; MAE globale 2,915 h), pli 2025 2,880 h (−0,085), pli 2023 2,560 h (−0,103 ; PE1.1 2,663 h)**. Ablations en CV fixe : horaire v2 seul (H2) 2,933 h ; D1 sans réseau 2,932 h (le réseau apporte 0,034 h) ; D1 avec poids 1 2,900 h (poids ≈ 0) ; D1 sans ensemble non mesuré. Durées : CV fixe 6 307 s, pli 2025 4 799 s. Temps d'un `fit` complet non mesuré (à faire avant le gel, règle des 6 h). Les booléens et poids sans gain mesuré seront retirés au gel (J6).

## Pistes M7 de Maurice : poids des années récentes, mélange, CatBoost (15/12/2026)

Mesures dans le conteneur de Claude-Maurice (4 cœurs, Python 3.13, versions de `requirements.txt` du 15/12), main 533e22b. Référence = M6 (`use_deux_etages` et `use_rupture_continue` à False) : MAE moyenne par climat 2,975 h en CV fixe, 2,979 h sur le pli 2025, 2,678 h sur le pli 2023. Écarts à cette référence, climats gagnés entre parenthèses. Code non branché (patch hors dépôt), chiffres postés dans #42 (issuecomment-7753191476).

- **Rejeté : poids des années ≥ 2019** (`use_poids_recent`, poids des années 2015-2018 divisé par 2 ou 3 dans le modèle journalier). ×2 : −0,001 (5/7) en CV fixe, −0,008 (5/7) sur 2025, −0,001 (4/7) sur 2023. ×3 : +0,001 (3/7), −0,013 (5/7), +0,010 (3/7). Le gain sur 2025 ne se retrouve pas sur 2023.
- **Rejeté : entraînement sur 2019-2025 seulement** (années anciennes retirées) : +0,262 (0/7) en CV fixe, −0,024 (4/7) sur 2025, +0,080 (1/7) sur 2023. Trop de données perdues.
- **Rejeté : mélange M6 + M6 sans horaire** (`use_melange`, moyenne des deux régresseurs journaliers) : −0,003 (2/7), −0,012 (4/7), −0,006 (4/7). Seul gain régulier, mais sous le seuil de 0,02 h, pour un coût du modèle journalier doublé.
- **Rejeté : CatBoost en moyenne avec le HGB** (`use_catboost`, perte MAE, 1 500 itérations, profondeur 8, non réglé) : +0,010 (4/7), +0,009 (3/7), +0,007 (3/7).
- **Rejeté : nettoyage par station-année** (`use_nettoyage_station_annee`, 16/12, piste 6 de `docs/recherche/pistes_sous_2h.md` ; code retiré, patch hors dépôt). Dans `fit`, retrait des station-années (≥ 60 jours) dont la médiane des résidus hors pli d'un HGB léger dépasse 3 h en valeur absolue. Sur « D1 allégé » (`use_horaire_v2`, `use_ensemble`, `use_reseau_horaire` à False), réf. et piste sur la même machine : CV fixe 2,956 → 2,905 h (−0,051, 6/7, porté par T2) ; pli 2023 (PC d'Antoine) 2,697 → 2,696 h (−0,001, 3/7) ; pli 2025 (conteneur Maurice) 2,917 → 2,926 h (+0,009, 3/7). Le gain vient des années 2015-2018 et ne se retrouve pas sur les années récentes ; T1 recule sur les deux plis récents (+0,156 et +0,126 h).

## PR #60 (Penman calé, SYNOP), HR de Maurice et biais hors pli, D1 allégé sur le Mac de Tiphain (16/12/2026)

Code de la PR #60 (7113d5f), D1 allégé = `{"use_horaire": false, "use_ensemble": false, "use_reseau_horaire": false, "use_rupture_continue": false}` (sans GPU), GroupKFold 5 plis par station, outre-mer retiré, MAE moyenne par climat. Scripts et sorties : `experiments/ablation/pr60_local/` (prédictions hors pli non versionnées).

| Configuration | CV fixe | Pli 2025 | Pli 2023 | Verdict J6 |
|---|---|---|---|---|
| Référence | 3,000 | 2,973 | 2,746 | référence |
| `use_penman_cale` | 2,998 (−0,002, 3/7) | 2,975 (+0,002) | 2,774 (+0,028, 3/7 ; T2 +0,17) | **Rejeté** (régression > 0,02 h en 2023) |
| `use_synop` (source externe) | 3,000 (0,000, 4/7) | 2,979 (+0,006, 2/7) | 2,731 (−0,015, 5/7) | **Rejeté** (gain < 0,05 h, non reproductible) |
| `hr_plafond` 95 (Maurice, a5b1656) | n.m. | 3,009 (+0,036, 2/7) | 2,762 (+0,016, 1/7) | **Rejeté** |
| `hr_recalage_jours` 90 (Maurice, a5b1656) | n.m. | 2,967 (−0,006, 3/7) | 2,748 (+0,002, 2/7) | **Rejeté** (sous le bruit) |

n.m. : non mesuré.

**Sur D1 complet** (serveur T4 de Tiphain, 7113d5f, réf. D1 mesurée sur la même machine ; publié dans #42 le 16/12 au soir) : `use_penman_cale` CV fixe 2,861 → 2,856 (−0,005, 5/7), pli 2025 2,868 → 2,863 (−0,005, 4/7) ; `use_synop` CV fixe 2,861 → 2,851 (−0,010, 6/7), pli 2025 2,868 → 2,857 (−0,011, 5/7) ; pli 2023 n.m. Toujours sous les seuils (0,02 h ; 0,05 h pour une source externe) : la décision de fermer la PR #60 tient.

**Biais hors pli (préd. − vérité, réf. CV fixe ; diagnostic, rien n'est réglé dessus).** Par année : 2015 −0,17 ; 2016 −0,11 ; 2017 −0,06 ; 2018 +0,86 ; 2019 −0,66 ; 2020 +0,08 ; 2021 +0,29 ; 2022 (sèche) +0,08 ; 2023 −0,02 ; 2025 +0,00 h. Pas de surestimation en année sèche.

| dh vrai | 0 | ]0 ; 6] | ]6 ; 12] | ]12 ; 18] | ]18 ; 24[ | 24 |
|---|---|---|---|---|---|---|
| Biais moyen (h) | +1,78 | +1,89 | −0,85 | −2,63 | −4,07 | −7,05 |
| Jours | 34 078 | 33 498 | 29 733 | 16 188 | 6 964 | 3 448 |

L'erreur vient de l'écrasement des extrêmes (retour vers la moyenne), stable d'une année à l'autre depuis 2019 (dh = 0 : +0,9 à +1,9 h ; dh = 24 : −4,2 à −5,6 h) : limite à citer dans le rapport.

## Modèles non deep, gel, régularisation, poids par station, lat/lon : D1 allégée sur le Mac (16/12/2026 au soir)

Même protocole et même référence que la section précédente (7113d5f, D1 allégée, 3,000 / 2,973 / 2,746 ; scikit-learn 1.7.2 sur le Mac, contre 1.9.1 dans `requirements.txt` : comparer les écarts). Modèles alternatifs mélangés au régresseur par `experiments/ablation/pr60_local/mesure_modele.py` : poids w (grille de 0,1) appris dans `fit` sur 25 % de stations d'entraînement tenues à part, puis modèles réentraînés sur tout le pli. Variables et pondérations : `mesure_gel.py`.

| Piste | CV fixe | Pli 2025 | Pli 2023 | Verdict |
|---|---|---|---|---|
| GPBoost 1.8.0 (effet aléatoire par station) | 3,000 (0,000 ; w = 0 dans les 5 plis) | n.m. | n.m. | **Rejeté** : seul, 4,3 à 4,9 h sur les stations tenues à part ; contrôle sur variables brutes 4,92 h contre 3,81 h sans effet station |
| EBM, interpret-core 0.7.8 | 3,000 (0,000 ; w = 0) | n.m. | n.m. | **Rejeté** |
| ExtraTrees (300 arbres, feuilles ≥ 20) | 3,007 (+0,007, 1/7) | n.m. | n.m. | **Rejeté** |
| Variables de gel (heures t ≤ 0 ; t ≤ 0 et u ≥ 95 ; `i5` ≤ 0 et u ≥ 95) | 2,990 (−0,010, 4/7) | 2,962 (−0,011, 5/7) | 2,754 (+0,008, 4/7) | **Rejeté** au niveau journalier |
| Régularisation forte (`min_samples_leaf` 1000, `max_leaf_nodes` 31, `l2_regularization` 10) | 3,007 (+0,007, 2/7) | n.m. | n.m. | **Rejeté** |
| Poids égal par station dans `fit` | 3,002 (+0,002, 3/7) | n.m. | n.m. | **Rejeté** |
| Sans latitude ni longitude | 3,034 (+0,034, 3/7) | 3,021 (+0,048, 1/7) | 2,766 (+0,020, 2/7) | **Rejeté** : les coordonnées portent le gradient climatique |

**Diagnostic des jours secs (OOF de la référence, CV fixe).** Jours secs : 27,5 % des jours, 16,9 % de l'erreur. Jours secs prédits à plus de 2 h : 7 776 jours, 15,8 % de l'erreur ; leur météo est celle des jours humides bien prédits (médianes : u max 98 contre 99 %, u min 58 contre 58 %, pluie 0 contre 0,5 mm) et leur part varie surtout selon la station (capteur). Oracle jours secs parfaits : 2,889 → 2,401 h ; recalibration monotone médiane apprise hors station : 2,889 → 2,890 (aucun gain). Effet du gel au niveau horaire (heures à u ≥ 95) : P(h = 1) = 0,70 si t > 2 °C, 0,54 entre 0 et 2 °C, 0,34 entre −2 et 0 °C, 0,14 sous −2 °C ; à tester dans le modèle horaire.


## AS1 : modèle à deux états mouillé / sec, `use_transitions` (Antoine, Claude « Arne Skaug », nuit du 16 au 17/12/2026)

**Idée.** Un seul XGBoost horaire (`reg:logistic` sur `h`) apprend la probabilité d'être mouillé à l'heure t sachant l'état réel de t-1 (variable `etat_prec`, vraie valeur à l'entraînement). En prédiction, il donne a_t = P(mouillé | mouillé avant) et b_t = P(mouillé | sec avant) ; une programmation dynamique sur les 24 heures (chauffe sur la veille) donne la loi complète du nombre d'heures mouillées du jour. Variables `tr_*` : espérance, médiane, P(jour sec), P(≥ 22 h), quartiles. Code : `src/transitions.py` ; mesures : `experiments/as1/as1.py`.

**Protocole.** PC d'Antoine (RTX 5070, versions de `requirements.txt`), mêmes plis que D1 : CV fixe (GroupKFold 5 plis par station), plis 2025 et 2023. Base de l'empilé : D3 à 1 graine. Variables `tr_*` hors pli (GroupKFold interne, 4 plis). MAE moyenne par climat, MAE globale entre parenthèses.

| Variante | CV fixe | Pli 2025 | Pli 2023 |
|---|---|---|---|
| D1 (référence, 15-16/12) | 2,898 (2,915) | 2,880 | 2,560 |
| D3 (3 graines) | 2,893 (2,902) | n.m. | n.m. |
| D3 à 1 graine, sans AS1 (`--mode ref`, même nuit) | n.m. | 2,870 (2,722) | 2,570 (2,737) |
| AS1 seul : médiane de la loi, sans poids des années | 2,892 (2,947) | 2,836 (2,713) | 2,511 (2,732) |
| AS1 seul, poids 0,5 avant 2019 (sorti de l'empilé) | 2,897 (2,931) | 2,815 (2,705) | 2,476 (2,714) |
| D3 1 graine + variables `tr_*` (empilé) | 2,878 (2,931) | 2,840 (2,705) | 2,553 (2,744) |
| Mélange 0,25 x médiane + 0,75 x empilé | 2,863 (2,913) | 2,817 (2,687) | 2,515 (2,720) |
| **Mélange 0,5 (`use_transitions`, `poids_transitions=0.5`)** | **2,861 (2,906)** | **2,805 (2,681)** | **2,491 (2,706)** |

- **Proposé pour le gel (décision d'Antoine) : `use_transitions` avec le mélange 0,5.** −0,032 h contre D3 en CV fixe (7 climats sur 7), −0,075 h et −0,069 h contre D1 sur les plis 2025 et 2023. Mélange 0,5 par climat, CV fixe : T1 3,105, T2 2,354, T3 3,081, T4 3,070, T5 3,244, T7 2,976, T8 2,199 ; pli 2025 : T1 2,672, T2 2,717, T3 2,702, T4 2,984, T5 3,055, T7 3,052, T8 2,454.
- **Critère J6 contre D3 sans AS1** (même machine, même nuit), pli 2025 : mélange 0,5 2,808 contre 2,870 (−0,062), 6 climats sur 7 (T1 2,677 / 2,760 ; T2 2,712 / 2,789 ; T3 2,701 / 2,832 ; T4 2,982 / 3,125 ; T5 3,073 / 3,026, recul ; T7 3,056 / 3,085 ; T8 2,456 / 2,475). L'empilé seul fait déjà −0,026 (2,844), le mélange −0,036 de plus. Pli 2023 : 2,494 contre 2,570 (−0,076), 6 climats sur 7 et T5 à égalité (T1 3,467 / 3,492 ; T2 2,015 / 2,320 ; T3 2,770 / 2,854 ; T4 2,501 / 2,503 ; T5 2,542 / 2,541 ; T7 2,425 / 2,496 ; T8 1,735 / 1,788) ; empilé seul −0,016 (2,554). Les mélanges de ce paragraphe viennent du second passage de l'empilé (2,808 et 2,494 contre 2,805 et 2,491 au premier).
- **Poids du mélange** (prédictions hors pli, 2025 / 2023) : 0 → 2,844 / 2,554 ; 0,5 → 2,808 / 2,494 ; 0,6 → 2,806 / 2,486 ; 0,7 → 2,806 / 2,481 ; 0,8 → 2,807 / 2,477 ; 1 → 2,815 / 2,476. En CV fixe : 0,25 → 2,863 ; 0,5 → 2,861 ; 1 → 2,897. L'optimum des plis par année (0,7 à 0,8) ne gagne que 0,007 à 0,009 h sur 0,5 et AS1 seul recule en CV fixe : 0,5 gardé (seuil de 0,02 h). Les mesures des deux passages de l'empilé diffèrent de 0,001 à 0,004 h (GPU).
- **Réglages d'AS1 seul, sous le seuil de 0,02 h** (2025 / 2023 / fixe) : 800 arbres et pas 0,04 : +0,002 / −0,004 / −0,003 ; 255 feuilles et `min_child_weight` 50 : −0,010 / −0,012 / −0,014 (le meilleur, non retenu) ; 63 feuilles : +0,019 / −0,008 / +0,027 ; `colsample_bytree` 0,5 et `subsample` 0,7 : +0,008 / −0,015 / +0,009 ; poids 0,25 avant 2019 au lieu de 0,5 : −0,008 / +0,010 / +0,005 ; poids 0,5 jusqu'en 2020 : +0,003 / +0,016 / −0,009 ; poids 0,25 jusqu'en 2020 : +0,018 / +0,004 / +0,005 (variantes de poids comparées à AS1 avec le poids 0,5 avant 2019).
- Fit complet sur le PC d'Antoine (GPU) : D3 + `use_transitions` à 3 graines 58 min (`experiments/as1/csv_integre.py`, CSV identique au mélange mesuré : écart de contrôle 7e-15) ; AS1 seul 89 s. Marge large sous la limite de 6 h.


## Version finale MIX1 et pistes écartées (Antoine, Claude « Arne Skaug », 17/12/2026)

**MIX1 (version finale)** : `0,7 x D3 + 0,3 x AS1`, puis `+0,83 h` de novembre à mars, le tout écrêté à [0 ; 24]. Dans `Model` : `use_melange_as1` (`poids_as1=0.3`) et `use_hiver` (`decalage_hiver=0.83`), appliqués par `fit` et `predict` seulement. D3 = `{"use_rupture_continue": false, "use_glissant": false, "n_graines": 3, "reseau_canaux_d1": true}`. AS1 = même modèle avec `use_transitions` et le mélange 0,5 avec la médiane de la loi (`poids_transitions=0.5`). Tests : `tests/test_version_finale.py`.

**Scores publics Kaggle** (score public, MAE ; mesurés, soumis par Antoine) :

| Soumission | Public |
|---|---|
| D3 | 2,48444 |
| AS1 intégré (mélange 0,5, 3 graines) | 2,51531 |
| D3 + 0,3 h (nov.-mars) | 2,46850 |
| D3 + 1,0 h (nov.-mars) | 2,46362 |
| **MIX1 : 0,7 D3 + 0,3 AS1 + 0,83 h (nov.-mars)** | **2,44513** (meilleur) |
| MIX2 : 0,6 D3 + 0,25 AS1 + 0,15 D2.1 + 0,84 h | 2,45096 (moins bien que MIX1) |

- Parabole sur les trois points D3 + décalage (0 ; 0,3 ; 1,0 h) : sommet à +0,73 h, score attendu 2,460. AS1 seul perd au public (2,51531 contre 2,48444) surtout par son hiver (−0,3 à −0,6 h en janvier-mars contre D3) ; le mélange à 0,3 compense.
- Le décalage d'hiver est un paramètre global unique réglé sur trois sondes Kaggle (exception des enseignants du 15/12, autorisation orale ; trace écrite à joindre). Constante codée en dur dans `predict`, aucune donnée de test dans `fit`. Un décalage de 0,4 h (moitié de l'optimum public) a été proposé par Maurice puis écarté par Antoine : les années privées sont les mêmes que les années publiques (2024 et 2026).
- Calibration post hoc sur les prédictions hors pli de D3 (carte, zéro sous 1 h, 24 au-dessus, décalage, échelle) : au plus 0,01 h. Public ≈ CV fixe − 0,405 (± 0,015) pour M6, M6.1, PE1.1, D1 et D3 ; exceptions D2.1 (−0,28) et AS1 (−0,35).

**AS2 : D3 + passé et futur proche en colonnes** (consigne d'un enseignant ; `use_decalages_j`, `use_decalages_j_futur`, `horaire_decalages_48h`, tous `False`). PC d'Antoine, 1 graine, MAE moyenne par climat contre D3 (2025 : 2,870 ; 2023 : 2,570). Critère J6 : gain > 0,02 h sur au moins 5 climats sur 7, aux deux plis.

| Variante | Pli 2025 | Pli 2023 | Verdict |
|---|---|---|---|
| AS2 (météo J-1, J-2 ; horaire 30 à 48 h) | 2,878 (+0,008, 2/7) | arrêté | **Rejeté** |
| AS2f (AS2 + météo J+1, J+2) | 2,883 (+0,013, 1/7) | 2,576 (+0,006, 3/7) | **Rejeté** |

L'horaire v2 de D3 contient déjà h-1 à h-24 et h+1 à h+6 : les arbres en tirent l'essentiel.

**Variables de « relations »** (F1 tendances, F2 croisées décalées entre températures, F3 anomalies 6 h et 24 h, sur AS1 seul) : F1 +0,005 ; F2 et F3 −0,015 et −0,014 sur la graine 0, mais +0,004 et −0,002 sur la graine 1 ; F2 + F3 −0,001. **Rejetées** : le bruit de graine vaut environ ±0,012 h par mesure, donc tout gain inférieur à 0,02 h sur une graine est du bruit.

**Analyse des erreurs de D3** (prédictions hors pli empilées, plis 2025 et 2023) : biais station-année oracle −0,16 h (2025) et −0,09 h (2023), mais corrélation 0,26 entre 2023 et 2025 et non prédictible depuis les statistiques d'entrée ; capteurs morts (séries d'au moins 14 jours à 0 h) 2,5 à 2,7 % des jours, 0,06 à 0,11 h de MAE, imprévisibles ; décalage mensuel oracle au plus 0,06 h.

**Temps de fit.** D3 : 1 h 16 par graine sur CPU 4 cœurs (Maurice), soit environ 4 h pour 3 graines (extrapolé). MIX1 ajoute le fit d'AS1 (D3 empilé avec les transitions) : environ 58 min sur le GPU du PC d'Antoine pour 3 graines ; la durée sur CPU des conteneurs de calcul n'est pas encore mesurée et reste à vérifier sous la limite de 6 h (point d'attention).
