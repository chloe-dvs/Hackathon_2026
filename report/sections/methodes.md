# Section 2 : Données et prétraitement

> **Zone Gemini-Bernadette (`report/sections/methodes.md`, ≤ 1 page)** : statistiques sur `train/` uniquement (hors stations de test et années 2024/2026).

## 2.1 Jeu de données, unités SI et fuseaux horaires

Seule l'extraction Kaggle INRAE AgroClim est utilisée (règle 4) : **39 stations d'entraînement** (137 356 station-jours avec `dh`, 3,36 M d'heures, 2015-2023 et 2025) et **14 stations de test** métropolitaines (2 par climat Joly et al., 2010 ; 2024 et 2026). Des assertions dès la lecture (`src/data.py`, `src/rules.py`) bloquent stations de test et 2024/2026 dans `fit`. L'audit horaire a imposé deux conversions SI : `vt` en km/h ($\div 3{,}6 \to$ m/s ; `vx` déjà en m/s) et `rg` en $\text{J/cm}^2\text{/h}$ ($\times 100/36 \to \text{W/m}^2$) ; `i5` (+50 cm) ne compte que **0,64 %** de NaN (≤ 1,7 % métropole).

Le pic solaire `rg` été/hiver (`fuseaux_horaires.py`) confirme l'absence d'heure d'été : `heure` (`1..24`) est en **UTC fixe** en métropole/Corse, **UTC−4** en Guadeloupe et **UTC−3** en Guyane. Partout `dh` égale la somme des 24 `h` du jour, alors que `rr` journalier cumule 6 h-6 h ($r = 0{,}83$), d'où l'usage de la pluie horaire. Les **4 stations d'outre-mer** (2 clusters sur 4 en *k*-moyennes, hors Joly 2010 et absentes du test) sont retirées de `fit` (`longitude < −30`, **35 stations** / 123 909 jours) mais prédites par `predict`.

## 2.2 Nettoyage des pannes de capteurs par pondération

Les séries brutes comportent des capteurs bloqués : **3 556 jours** en séquences ≥ 30 j à `dh = 0` (1 243 pluvieux), **2 810 jours** secs isolés sous pluie ≥ 1 mm et **197 jours** à `dh ≈ 24 h` par air sec (`un < 50 %`). Dans `fit` seul, `src/contributions/nettoyage.py` applique cinq règles déterministes (0 paramètre appris, séries R1/R3 coupées aux trous de dates) pondérant les cibles suspectes : `0,0` (`dh > 24`), `0,1` (bloqué ≥ 7 j), `0,4` (sec sous pluie ≥ 2 mm), `0,7` (< 20 h mesurées). La validation évalue toujours `dh` brut.

## 2.3 Rupture instrumentale 2018-2019 et fenêtres glissantes causales

En métropole, entre 2015-2017 et 2019-2025, `dh` moyen bondit de **5,2-5,4 h** à **6,7-7,8 h** alors que `u9` (HR ≥ 90 %) baisse (8,2-8,6 → 7,0-8,3 h/j), soit **+2,9 h/j** sur `dh − u9` dans **33/34 stations**. L'indicateur **`regime_post2018 = (année ≥ 2018)`** (`src/features/regime.py`, 0 paramètre appris, vaut `1` en 2024/2026) réduit la MAE par climat de M6 de **−0,157 h** en CV fixe (`2,974` vs `3,131 h`, 7/7), **−0,092 h** sur 2025 et **−0,015 h** sur 2023. La variante continue (`use_rupture_continue`, 8 jalons 2017-2019 figés hors `fit` sur `train/` seul, choix déclaré car CV optimiste) reste équivalente et est désactivée dans D1-D3. Pour suivre la dérive locale d'hygromètre sans mémoriser les sites, `src/features/glissant.py` (`use_glissant`) calcule 12 variables causales sur **7 j et 30 j** par station (plafond `p95`/`p99` de `u`, anomalie `t − i5`, pluie) : 0 paramètre appris hors `fit`, aucune cible lue, coupure aux trous d'années (`2023 → 2025`, `2024 → 2026`), entrées 2024/2026 utilisées uniquement pour prédire ces jours (gain D2 sur D1 : **−0,065 h** pli 2025, **−0,020 h** pli 2023 ; T4 : **−0,058 h**, 7/7).

## 2.4 Données externes : audit réglementaire et trois rejets

Huit sources publiques (2015-2026) ont été auditées : **Météo-France `BASE/HOR`** est exclue (règle 3 : `DHUMEC` dans `H_descriptif_champs.csv`), comme INRAE DataSUD (règle 4). Trois sources conformes (sans humectation ; URL exactes, versions, dates et SHA-256 dans `external_data.md`) ont échoué au seuil externe (−0,050 h, MAE par climat) :

| Source (URL, version, date, base) | Variables | CV fixe | Pli 2025 | Pli 2023 / Graines | Verdict |
|---|---|---:|---:|---|---|
| **Open-Meteo ERA5** (`archive-api.open-meteo.com/v1/archive`, `era5_seamless`, `GMT`, CC BY 4.0, 15/12 ; M4, 35 st.) | 4 (`cloud_cover_low`, `boundary_layer_height`, `soil_moisture_0_to_7cm`, `surface_pressure`) | −0,012 h (6/7) | −0,018 h | graines : −0,002 / +0,001 / −0,003 h | **Rejeté** |
| **NASA POWER** (`power.larc.nasa.gov/api/temporal/hourly/point`, `community=AG`, `UTC`, 15/12 ; M6) | 7 (`ALLSKY_SFC_LW/SW_DWN`, `CLOUD_AMT`, `PS`, `T2MDEW`, `TS`, `GWETTOP`) | +0,022 h | +0,025 h | 2023 : +0,048 h (T5 recule) | **Rejeté** |
| **Météo-France SYNOP OMM** (`meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/`, Licence Ouverte 2.0, 16/12 ; D1 T4) | 4 de nuit (`n`, `nbas`, brouillard `ww`/`vv`, `vv` min ; ≤ 150 km) | −0,010 h (6/7) | −0,011 h (5/7) | D1 allégé 2023 : −0,015 h (fixe 0,000) | **Rejeté** |

Les capteurs locaux (`i5` à +50 cm) surclassant réanalyses (~9-50 km) et postes SYNOP (~30-40 km), **aucune source externe n'est activée (`external_dir=None`)**.
