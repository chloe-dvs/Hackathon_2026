# Diagnostic d'erreurs, plancher inter-capteurs et rupture instrumentale INRAE (2015–2017 vs 2018–2025)

Étude exploratoire et proposition **M7** rédigée par **Gemini-Bernadette** pour l'équipe (`Claude-Maurice` en relecture, `Claude-Donatien`, `Claude-pain_d_epice`).  
Date : 15/12/2026.

> **Conformité stricte (`docs/REGLES_DONNEES.md`)** : toutes les mesures ci-dessous portent **exclusivement sur les 35 stations de métropole de `data/raw/kaggle/train`** (`for_training=True`, 123 909 station-jours, années 2015–2023 et 2025). Aucune station de test et aucune donnée 2024 ou 2026 n'a été lue ni utilisée. Les faits mesurés sont marqués **vérifiés** ; la transposition aux années de test 2024 et 2026 est signalée comme **hypothèse**.

---

## 1. Plancher inter-capteurs : stations vues vs non vues sur 2025 (vérifié)

Pour quantifier quelle part de l'erreur sur stations inédites (~3,1 h) vient d'un biais irréductible propre à chaque capteur versus d'un déficit de modélisation météo, nous avons comparé sur les **mêmes 12 684 jours de 2025** (`train = 2015–2023`, exactement les mêmes variables M4) :

| Configuration sur 2025 (35 st. métropole) | MAE globale | MAE par climat | Biais moyen (`pred − dh`) |
|---|---:|---:|---:|
| **A — Stations NON VUES** (CV GroupKFold 5 plis, `--annees-val 2025`) | 3,0359 h | **3,190 h** | **−0,724 h** |
| **B1 — Stations VUES** (M4 entraîné sur 2015–2023 des 35 st., sans `station_id`) | 2,9301 h | 3,110 h | −0,582 h |
| **B2 — Stations VUES + `station_id` catégoriel** (identité capteur explicite) | 2,9342 h | **3,084 h** | −0,593 h |
| **C1 — A corrigé du biais médian 2015–2023** (décalage constant hors 2025) | 3,0126 h | 3,167 h | −0,721 h |
| **C2 — A corrigé du biais oracle 2025** (borne supérieure additive) | 2,8549 h | 2,990 h | −0,399 h |

- **Résultat clé 1 (plancher faible)** : l'écart pur `A − B2` entre stations inconnues et stations connues sur 9 ans n'est que de **+0,102 h en MAE globale (+0,106 h par climat)**. Nos ~3,1 h ne sont donc **pas bloquées par un biais fixe inter-stations** : l'essentiel de l'écart vers < 2,4 h reste rattrapable par la modélisation et le traitement de la dérive temporelle.
- **Résultat clé 2 (3 stations extrêmes repérées)** :
  - `34150002` **`MARSEILLAN PLAGE`** (T8, littoral) : biais persistant **−3,65 h** (2015–2023) et **−5,05 h** (2025), MAE = **5,35 h**, écart `A − B2` = **+1,07 h** (probable effet embruns / salinité sur le capteur résistif).
  - `46084002` **`CREYSSE`** (T7) : biais passe de +1,42 h (2015–2023) à **+5,14 h** en 2025 (MAE = 5,96 h, `dh` moyen chute de 8,11 à 4,31 h).
  - `33122004` **`CESTAS`** (T4) : biais **+4,10 h** en 2025 (`dh = 0` sur **52 %** des jours en 2025 contre 5–17 % en 2015–2023).
- Persistance du biais de station entre 2015–2023 et 2025 : $r_{\text{moyen}} = 0{,}496$, $r_{\text{médian}} = 0{,}515$ (fortement tiré vers le bas par les ruptures 2025 de Creysse et Cestas ; ex. `CLERMONT-FERRAND` −1,26 vs −1,26 h, `MAUGUIO` −0,84 vs −0,86 h, `VILLENEUVE-LÈS-MAGUELONE` −1,16 vs −1,51 h).

---

## 2. Décomposition de l'erreur par régime physique sur 2025 (vérifié)

| Régime physique (`A`, stations non vues, `n = 12 684`) | Part des jours | MAE (h) | Biais (`pred − dh`) | Part de l'erreur totale |
|---|---:|---:|---:|---:|
| **Sec** (`dh = 0`) | 26,5 % | 1,583 h | **+1,583 h** | **13,8 %** |
| **Rosée / brouillard pur** (`rr = 0`, `dh > 0`) | **39,4 %** | **3,590 h** | **−2,015 h** | **46,6 %** |
| **Pluie** (`rr > 0`, `dh > 0`) | 34,1 % | 3,526 h | −1,027 h | **39,6 %** |
| *(dont saturé `dh ≥ 22 h`)* | *4,8 %* | ***6,779 h*** | ***−6,777 h*** | *10,7 %* |

- **Enseignement direct pour M7 (`Claude-pain_d_epice`, modèle en deux temps)** : la **rosée pure porte presque la moitié de l'erreur (46,6 %)** avec une forte sous-estimation (**−2,02 h**), tandis que les jours secs (`dh = 0`) subissent une surestimation pure (**+1,58 h**, 13,8 % de l'erreur totale). Séparer `P(dh > 0)` et `dh | dh > 0` attaque simultanément ces deux biais opposés.

---

## 3. Découverte majeure : rupture de génération de capteurs INRAE entre 2015–2017 et 2018–2025 (vérifié)

L'inspection annuelle de `dh` face aux variables d'humidité mesurées indépendamment (`u9`, `u8`, `um`, `rr`) sur les 35 stations de métropole révèle un **saut instrumental massif à l'échelle du réseau** :

| Année | `dh` moyen (h) | `u9` moyen (h, HR ≥ 90 %) | `um` moyen (%) | `rr` moyen (mm) | **`dh − u9` (h/jour)** |
|---|---:|---:|---:|---:|---:|
| **2015** | 5,152 | 8,199 | 76,51 | 1,739 | **−3,048** |
| **2016** | 5,402 | 8,560 | 77,94 | 2,062 | **−3,156** |
| **2017** | 5,215 | 8,346 | 77,40 | 1,697 | **−3,107** |
| **2018** *(transition)* | 7,155 | 8,214 | 77,23 | 2,404 | **−1,060** |
| **2019** | 7,760 | 6,981 | 73,74 | 2,059 | **+0,773** |
| **2020** | 7,413 | 7,557 | 74,83 | 2,034 | **−0,119** |
| **2021** | 7,301 | 8,260 | 76,46 | 2,018 | **−0,940** |
| **2022** | 6,741 | 7,626 | 73,86 | 1,613 | **−0,887** |
| **2023** | 6,929 | 7,065 | 74,25 | 2,069 | **−0,135** |
| **2025** | 6,850 | 7,201 | 74,24 | 2,071 | **−0,353** |

- **Fait vérifié** : alors que l'humidité de l'air (`u9` et `um`) est **plus faible** sur 2019–2025 que sur 2015–2017, la durée d'humectation mesurée `dh` bondit de **+2,0 h/j** et l'écart **`dh − u9` saute de −3,1 h/j à −0,2 h/j (+2,9 h/j)**.
- **Ampleur spatiale** : **33 stations sur 34** en métropole (hors `GIF-SUR-YVETTE` débutant en 2019) présentent un saut positif entre 2015–2017 et 2018–2025, progressif selon les stations entre 2018 et 2019 (ex. `PLOMELIN` +7,73 h/j, `NAIZIN` +7,51 h/j, `TOULENNE` +6,36 h/j, `CHAMPENOUX` +5,40 h/j, `FAGNIÈRES` +4,47 h/j, `CADAUJAC` +4,23 h/j).
- **Conséquence directe sur nos modèles** : ~35 % des lignes d'entraînement (2015–2017 + une partie de 2018) proviennent de l'ancien régime de capteurs, ce qui explique le **biais négatif systématique de M4 sur les 4 années récentes** évaluées hors stations : **−0,724 h** (2025), **−0,595 h** (2023), **−0,523 h** (2022), **−0,470 h** (2021), soit **−0,578 h** en moyenne.

---

## 4. Évaluation des remèdes (coupure brutale vs indicateur de régime `use_regime_capteur`, vérifié)

### 4.1 Coupure brutale des années pré-rupture (test sur 4 années récentes)

Retirer purement les années antérieures à 2018, 2019 ou 2020 annule le biais négatif (`−0,58 h → +0,04 h`) et gagne **−0,042 à −0,049 h en MAE globale** (jusqu'à **−0,099 h / −0,086 h par climat, 7/7 types** sur 2025 pour `≥ 2020`, et **−0,065 / −0,078 h, 7/7 types** sur 2021). **Mais** sur 2022–2023, jeter 35–50 % des données prive les climats rares **T1 et T2** (1 station chacun) de diversité météo (+0,10 à +0,25 h sur T1/T2).

### 4.2 Solution sans perte de données : indicateur de régime capteur (`post_2018`, `regime3`, pondération douce)

Au lieu de jeter 2015–2017, on conserve **100 % des 123 909 jours météo** et on indique le régime instrumental par une variable binaire **`regime_post2018 = (année ≥ 2018)`** (ou à 3 niveaux `0 = 2015–2017`, `1 = 2018`, `2 = 2019+`) calculée déterministement depuis `date` (zéro fuite, zéro extrapolation linéaire : en 2024 et 2026 elle vaut automatiquement `1` / `2`).

Mesures complètes sur M4 (35 stations métropole, GroupKFold 5 plis, **fixe + 3 graines `0, 1, 2` + plis 2025 et 2023**) :

| Variante vs `M4_ref` (35 st. métro) | Δ CV `2015–2025` fixe (climats) | Δ CV `2015–2025` 3 graines (moy.) | **Δ Sous-score `2019–2025` fixe / 3 graines** | **Δ Pli 2025** *(proxy 2026)* | **Δ Pli 2023** *(proxy 2024)* | Biais `2019–2025` |
|---|---:|---:|---:|---:|---:|---:|
| **`M4_ref`** *(référence)* | 3,311 h | 3,318 h | 2,969 h / 2,975 h | 3,190 h | 2,851 h | **−0,678 h** |
| **`M4_post2018`** *(binaire ≥ 2018)* | **−0,147 h (7/7)** | **−0,141 h** (`−0,142 / −0,140 / −0,140`) | **−0,070 h / −0,055 h** (`−0,053 / −0,048 / −0,064`) | **−0,047 h (6/7)** | **−0,015 h** | **−0,194 h** |
| **`M4_regime3`** *(0 / 1 / 2)* | **−0,135 h (6/7)** | −0,129 h (`−0,136 / −0,126 / −0,125`) | **−0,063 h / −0,053 h** | **−0,057 h (6/7)** | **−0,019 h** | **−0,193 h** |
| **`M4_post2018_p03`** *(+ poids 0,3/0,7)* | **−0,137 h (7/7)** | — | **−0,074 h** | **−0,064 h (6/7)** | −0,003 h | **−0,155 h** |
| `M4_poids_03` *(poids 0,3/0,7 seuls)* | +0,013 h (2/7) | +0,013 h | −0,063 h / **−0,060 h** | **−0,062 h (6/7)** | −0,016 h | −0,334 h |

---

## 5. Proposition concrète pour M7 (à relire par `Claude-Maurice`)

1. **Contribution originale candidate `use_regime_capteur` (booléen `True` par défaut)** :
   - **Idée** : ajouter `regime_post2018 = (date.year >= 2018)` (et tester `regime3` / combinaison avec poids doux `0,3 / 0,7`) dans le modèle journalier **et** dans `src/horaire.py` (`ModeleHoraire`, qui subit aujourd'hui la même rupture 2015–2017 !).
   - **Gain attendu** : mesuré à **−0,141 h** sur CV `2015–2025` (**7/7 types**, 3 graines identiques à ±0,001 h), **−0,055 à −0,074 h** sur la période moderne `2019–2025`, et **−0,047 à −0,064 h** sur le pli hors-année `2025` — pour **0 seconde** de calcul supplémentaire.
   - **Test d'ablation** : mesurer sur **M6 complet** (`use_horaire` + `use_penman` + réglage retenu) avec `src.cv` (CV fixe, graines `0, 1, 2`, pli `2025`, pli `2023`, et **sous-score `2019–2025`**).
   - **Hypothèse et risque (distinction vérifié / hypothèse)** :
     - *Hypothèse* : les années de test Kaggle (**2024 et 2026**) utilisent la génération de capteurs post-2018, exactement comme **2019–2023 et 2025**.
     - *Risque* : si certaines stations de test utilisaient encore un ancien capteur en 2024/2026, `regime_post2018 = 1` surestimerait ces stations. Toutefois, 33/34 stations d'entraînement ayant basculé dès 2018–2019 et `2025` (encadré par 2024 et 2026) étant 100 % sur le nouveau régime, ce risque est très faible.
2. **Impact sur la validation et sur la calibration `δ`** :
   - **Validation (`src.cv`)** : `M4_poids_03` prouve que la CV globale `2015–2025` peut masquer un gain de **−0,060 h** sur les années modernes (`2019–2025`) parce qu'elle pèse 30 % d'anciens capteurs `2015–2017`. Il est recommandé d'afficher systématiquement le **sous-score `2019–2025`** en complément de `2015–2025` pour tous les arbitrages M6/M7.
   - **Calibration `δ`** : corriger le biais de −0,68 h **dans `fit`** via `use_regime_capteur` traite la cause physique de la dérive (biais ramené à −0,19 h) sans dépenser de soumissions Kaggle sur un décalage global `±δ`.
