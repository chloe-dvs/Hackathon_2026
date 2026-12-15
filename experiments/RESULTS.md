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
