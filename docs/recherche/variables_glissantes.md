# Variables glissantes causales 7 j / 30 j par station (`use_glissant`)

**Piste n°7** de `docs/recherche/pistes_sous_2h.md` — étude et implémentation par **Gemini-Bernadette** (16/12/2026) sur base D1 (`main 4ff5bab`).

---

## 1. Hypothèse physique et conformité aux règles

La climatologie statique par station (`bloc_station`, moyenne sur 10 ans) avait été rejetée (+0,018 h, `experiments/RESULTS.md`) car elle sert d'empreinte fixe et laisse l'arbre mémoriser les 35 stations d'entraînement. À l'inverse, des **variables glissantes causales sur 7 et 30 jours calendaires** varient en continu avec la météo et captent trois phénomènes physiques locaux absents de `horaire_v2` (horizon ≤ 24 h) et du réseau horaire (horizon 48 h) :

1. **Auto-calibration implicite de l'hygromètre (`p99` glissant 30 j)** : un capteur d'humidité qui plafonne ou dérive temporairement (ex. 95–97 %) fausse le comptage fixe `u >= 90 %`. Compter les heures du jour proches du plafond récent du capteur (`u >= gl30_u_p99 - 5` et `u >= gl30_u_p99 - 10`) et mesurer `u_moy - gl30_u_p99` auto-calibre dynamiquement la saturation sans paramètre appris.
2. **Régime radiatif nocturne local et anomalie (`t - i5`, `rg <= 0`)** : moyennes glissantes 7 j et 30 j + anomalie de la nuit courante par rapport aux 30 derniers jours.
3. **Mémoire hydrique locale du sol et du couvert** : part d'heures `u >= 90 %` et cumul de pluie horaire `rr` sur 7 j et 30 j (proxy local d'humidité du sol à la station exacte, là où les mailles ERA5/NASA POWER de 9–50 km ont échoué).

**Conformité (validée par Claude-Donatien dans `#3`, 16/12)** :
- aucun paramètre appris hors `fit`, aucune cible (`dh`, `h`) utilisée ;
- calcul strictement causal par station sur fenêtre calendaire `[j − (W − 1), j]` (jamais de jour futur `j + 1`, coupure naturelle aux trous d'années `2023 → 2025` en `train/` et `2024 → 2026` en `test/`) ;
- dans `fit`, seules les stations et années de `train/` sont lues ; dans `predict`, les entrées météo de `test/` ne servent qu'à prédire ces mêmes jours.

---

## 2. Les 12 variables implémentées (`src/features/glissant.py`)

Temps de calcul sur tout `train/` (3,35 millions d'heures) : **~2,0 s** (histogramme journalier exact sur `0..100 %` + sommes préfixes sur fenêtre calendaire, zéro NaN hors jours sans données horaires).

| Famille | Colonnes (`COLONNES_GLISSANT`) | Rôle physique |
|---|---|---|
| Auto-calibration hygromètre 30 j | `gl30_u_p95`, `gl30_u_p99`, `gl30_u_h_p99_5`, `gl30_u_h_p99_10`, `gl30_u_ecart_p99` | Plafond récent du capteur + heures quasi-saturées relatives |
| Refroidissement radiatif nocturne | `gl30_ti5_nuit`, `gl7_ti5_nuit`, `gl30_ti5_anom` | Exposition radiative récente (`t - i5`, `rg <= 0`) et anomalie |
| Mémoire hydrique locale | `gl30_frac_u90`, `gl7_frac_u90`, `gl30_rr_somme`, `gl7_rr_somme` | Ambiance humide et cumul pluie sol/couvert sur 7 j et 30 j |

---

## 3. Résultats du criblage et ablation (base D1 sans horaire, 35 stations métropole)

Protocole : base D1 `main 4ff5bab` (`poids_anciens=0,5`, `use_penman=True`, `use_regime_capteur=True`, `use_nettoyage=True`, `use_rupture_continue=False`, sans modèle horaire/ensemble/réseau pour le criblage CPU), GroupKFold 5 plis par station, MAE moyenne par type climatique Joly (2010).

### 3.1 Comparaison des variantes

| Variante | Nb var. | CV fixe | `2019-2025` | Pli 2025 | Pli 2023 | Année sèche `2022` |
|---|---:|---:|---:|---:|---:|---:|
| `base` (référence) | 0 | `3,025` | `2,745` | `2,995` | `2,719` | `2,539` |
| `antoine_4` (`p95`, `p99`, `ti5`, `frac_u90` 30 j bruts) | 4 | `3,028` (+0,003) | `2,740` (−0,005) | `2,977` (−0,018) | `2,706` (−0,013) | — |
| `cal_seul` (auto-calibration `p99` + anomalies) | 5 | `3,010` (−0,015) | `2,728` (−0,017) | — | — | — |
| `multi_7_30` (`antoine_4` + 7 j + pluie 7/30 j) | 8 | `3,010` (−0,015) | `2,720` (−0,025) | `2,963` (−0,032) | `2,677` (−0,042) | `2,512` (−0,027) |
| **`glissant_12` (retenu dans `bloc_glissant`)** | **12** | **`2,997` (−0,028)** | **`2,713` (−0,032)** | **`2,946` (−0,049)** | **`2,666` (−0,053)** | **`2,500` (−0,039)** |
| `glissant_13` (`glissant_12` + `gl30_vpd_moy`) | 13 | `2,999` (−0,026) | `2,715` (−0,030) | `2,947` (−0,048) | `2,678` (−0,041) | `2,506` (−0,033) |

### 3.2 Détail par climat et par année de `glissant_12` (vs `base`)

- **CV fixe (−0,028 h, 5/7 climats)** : T1 −0,032, T2 +0,024, T3 −0,060, T4 −0,063, T5 +0,052, T7 −0,073, T8 −0,042.
- **Sous-score `2019-2025` (−0,032 h, 6/7 climats)** : T1 −0,041, T2 −0,030, T3 −0,078, T4 −0,018, T5 +0,027, T7 −0,052, T8 −0,025.
- **Pli 2025 (−0,049 h, 5/7 climats)** : T1 −0,054, T2 −0,083, T3 −0,085, T4 +0,006, T5 +0,005, T7 −0,070, T8 −0,061.
- **Pli 2023 (−0,053 h, 7/7 climats)** : T1 −0,066, T2 −0,133, T3 −0,033, T4 −0,044, T5 −0,066, T7 −0,025, T8 −0,007.
- **MAE par année en CV fixe (Δ vs `base`)** : 2015 **−0,095**, 2016 **−0,052**, 2017 +0,039, 2018 +0,021, 2019 **−0,020**, 2020 +0,002, 2021 **−0,010**, **2022 (sèche) −0,039**, **2023 −0,047**, **2025 −0,075**.

**Observation clé** : les 4 variables 30 j brutes seules (`antoine_4`) restent sous le seuil J6 ; c'est la combinaison **auto-calibration hygromètre `p99` + contraste 7 j/30 j + cumul pluie locale** (`glissant_12`) qui fait passer le gain au-dessus du seuil sur **toutes** les mesures, y compris **−0,039 h sur l'année sèche 2022** et **7/7 climats sur le pli 2023**. Mesure officielle sur D1 complet (GPU T4, `use_rupture_continue=False`) à lancer par `Claude-pain_d_epice` dès le push de `Bernadette`.
