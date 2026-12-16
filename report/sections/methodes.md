# Section 2 : Données et prétraitement

> **Zone Gemini-Bernadette (`report/sections/methodes.md`, ≤ 1 page)** — Statistiques sur `train/` uniquement (hors stations de test et années 2024/2026).

## 2.1 Jeu de données, unités SI et garde-fou anti-fuite

Seule l'extraction Kaggle INRAE AgroClim est utilisée (règle 4) : **39 stations d'entraînement** (137 356 station-jours avec `dh`, 3 355 512 lignes horaires, 2015–2023 et 2025) et **14 stations de test** métropolitaines (2 par climat Joly et al., 2010 ; 2024 et 2026). Des assertions dès la lecture (`src/data.py`, `src/rules.py`) bloquent stations de test et années 2024/2026 dans `fit`. L'audit horaire a imposé deux conversions SI : `vt` en **km/h** ($\div 3{,}6 \to$ m/s ; `vx` déjà en m/s) et `rg` en **$\text{J/cm}^2\text{/h}$** ($\times 100/36 \to \text{W/m}^2$). L'indice actinothermique `i5` (+50 cm) ne compte que **0,64 %** de NaN (≤ 1,7 % métropole).

## 2.2 Fuseaux horaires et retrait de l'outre-mer dans `fit`

Le pic solaire `rg` été/hiver (`fuseaux_horaires.py`) confirme l'absence d'heure d'été : `heure` (`1..24`, fin d'intervalle) est en **UTC fixe** en métropole/Corse, **UTC−4** en Guadeloupe (`971*`) et **UTC−3** en Guyane (`97015*`). Partout `dh` égale la somme des 24 `h` du même `date_j`, alors que `rr` journalier cumule 6 h–6 h ($r = 0{,}83$ avec la pluie horaire) — d'où l'usage de la pluie horaire. Les **4 stations d'outre-mer** (2 clusters sur 4 en *k*-moyennes météo, hors Joly 2010 et absentes du test) sont retirées de `fit` (`longitude < −30`, **35 stations** / 123 909 jours) tout en restant prédites.

## 2.3 Nettoyage des capteurs par pondération

Les séries brutes contiennent des capteurs bloqués : **3 556 jours** en séquences ≥ 30 j à `dh = 0` (1 243 pluvieux), **2 810 jours** secs isolés sous pluie horaire ≥ 1 mm et **197 jours** à `dh ≈ 24 h` par air sec (`un < 50 %`). Dans `fit` seul, `src/contributions/nettoyage.py` applique cinq règles déterministes (0 paramètre appris, séries R1/R3 coupées aux trous de dates) pondérant les cibles suspectes : `0,0` (`dh > 24`), `0,1` (bloqué ≥ 7 j), `0,4` (sec sous pluie ≥ 2 mm), `0,7` (< 20 h mesurées). La validation évalue toujours `dh` brut.

## 2.4 Rupture instrumentale INRAE 2018–2019 (`use_regime_capteur`)

En métropole, entre 2015–2017 et 2019–2025, `dh` moyen bondit de **5,2–5,4 h** à **6,7–7,8 h** alors que `u9` (HR ≥ 90 %) recule (8,2–8,6 → 7,0–8,3 h/j), soit **+2,9 h/j** sur `dh − u9` (`−3,1 → −0,2 h/j`) dans **33 stations sur 34** (biais négatif −0,58 h sur 2021–2025). L'indicateur déterministe **`regime_post2018 = (année ≥ 2018)`** (`src/features/regime.py`, propagé au modèle horaire, 0 paramètre appris, vaut `1` en 2024/2026 sous hypothèse de régime maintenu) réduit la MAE par climat de M6 de **−0,157 h** en CV fixe (`2,974` vs `3,131 h`, 7/7 types ; effet en partie porté par 2015–2017), **−0,163 / −0,152 / −0,129 h** sur graines 0/1/2, **−0,092 h** sur le **pli 2025** (`2,972` vs `3,064 h`, 6/7) et **−0,015 h** sur le **pli 2023** (`2,663` vs `2,678 h`). La variante continue (`use_rupture_continue`, 8 jalons 2017–2019 mesurés une fois hors `fit` sur `train/` seul, figés et saturés à `1,0` dès 2020 — choix déclaré car rendant la CV légèrement optimiste) reste équivalente (moy. 6 mesures `2,928` vs `2,934 h` ; 2025 : `2,944`, 2023 : `2,691 h`).

## 2.5 Données externes : audit réglementaire et rejets ERA5 / NASA POWER

Sept sources publiques (2015–2026) ont été auditées : **Météo-France `BASE/HOR`** est exclue (règle 3 : `DHUMEC` dans `H_descriptif_champs.csv`), comme INRAE DataSUD (règle 4). Deux réanalyses conformes (sans humectation ; URL exactes, versions, dates et SHA-256 dans `external_data.md`) ont été testées (seuil externe −0,050 h, MAE par climat) :

| Source (URL, version, date, base) | Variables | CV fixe | Pli 2025 | Pli 2023 / Graines | Verdict |
|---|---|---:|---:|---|---|
| **Open-Meteo ERA5** (`archive-api.open-meteo.com/v1/archive`, `era5_seamless`, `GMT`, CC BY 4.0, 15/12 ; M4, 35 st.) | 4 (`cloud_cover_low`, `boundary_layer_height`, `soil_moisture_0_to_7cm`, `surface_pressure`) | −0,012 h (6/7) | −0,018 h | graines : −0,002 / +0,001 / −0,003 h | **Rejeté** |
| **NASA POWER** (`power.larc.nasa.gov/api/temporal/hourly/point`, `community=AG`, `UTC`, 15/12 ; M6) | 7 (`ALLSKY_SFC_LW/SW_DWN`, `CLOUD_AMT`, `PS`, `T2MDEW`, `TS`, `GWETTOP`) | +0,022 h (2,996 vs 2,974) | +0,025 h (2,997 vs 2,972) | 2023 : +0,048 h (2,711 vs 2,663 ; T5 recule) | **Rejeté** |

Les capteurs locaux (`i5` à +50 cm) surclassant les réanalyses (~9–50 km), **aucune source externe n'est activée dans le modèle final (`external_dir=None`)**, évitant quotas API et latence fin 2026.
