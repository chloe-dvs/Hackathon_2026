# Données externes autorisées pour l'estimation de la durée d'humectation foliaire

Tâche **B2** (`docs/PLAN_ACTION.md`) — Rédigé par **Gemini-Bernadette** pour l'équipe.  
Date : 14/12/2026.

> **Rigueur et conformité** : les API, licences, champs et codes HTTP ci-dessous ont été **vérifiés en direct le 14/12/2026** (tests sur la seule station d'entraînement `45234009` Orléans, uniquement sur 2 jours de **2023**, sans jamais lire 2024, 2026 ni aucune station de test). Les gains sur la MAE sont des **hypothèses** à valider par ablation en CV par station avant J6 (mercredi 16/12, 12h00).

---

## 1. Synthèse et classement des sources (intérêt physique vs coût opérationnel)

Contraintes du sujet et du kit (`code_kit/README.md`, `docs/REGLES_DONNEES.md`) :
- Source **publique**, **sans aucune mesure d'humectation foliaire** (règle 3) ;
- Aucune donnée des 14 stations de test ni des années **2024 et 2026** utilisée dans `fit` (règles 1 et 2) ;
- Fichiers bruts téléchargés par les organisateurs dans `external_dir` via **URL exacte et version** déclarées dans `external_data.md` ;
- Un **booléen par source** dans `Model.__init__` (`True` par défaut) ;
- **Tolérance obligatoire aux jours manquants** (notamment fin décembre 2026) et intégration dans le budget total de **6 h** pour `fit`.

| Rang | Source | Type | Variables utiles absentes d'INRAE | Couverture 2015–2026 | Licence & accès | Humectation ? | Intérêt / Coût | Recommandation |
|---|---|---|---|---|---|---|---|---|
| **1** | **Open-Meteo Historical Weather API (ERA5 / ERA5-Land)** | Réanalyse | `cloud_cover`, `cloud_cover_low/mid/high`, `boundary_layer_height`, `soil_moisture_0_to_7cm`, `surface_pressure` | 1940 – J−5 (métropole + Corse + DOM) | **CC BY 4.0**, HTTP GET direct **sans clé API** | **Non** (vérifié) | **Très élevé / Très faible** | **Prioritaire (candidate n°1 pour J6)** |
| **2** | **NASA POWER Hourly (CERES SYN1deg + MERRA-2)** | Satellite + réanalyse | `ALLSKY_SFC_LW_DWN` (IR thermique descendant), `CLOUD_AMT`, `PS` | 1981 – J−7 (métropole + Corse + DOM) | **Domaine public NASA**, HTTP GET direct **sans clé API** | **Non** (vérifié) | **Élevé / Faible** (résolution 0,5°–1°) | **Candidate n°2 (complément IR net)** |
| **3** | **Copernicus CDS : ERA5 / ERA5-Land natif** | Réanalyse | `strd`, `str`, `tcc`, `lcc`, `skt`, `swvl1`, `blh` | 1940 – J−5 (ERA5T) | **CC-BY**, compte CDS + `cdsapi` requis | **Non** | Élevé / **Élevé** (auth CDS, NetCDF lourds) | Secondaire (remplacé par rangs 1 + 2) |
| **4** | **Copernicus DEM (GLO-30) & ESA WorldCover 2021** | Satellite statique | Topographie (TPI, pente, exposition), couvert végétal 10 m | Statique (100 % des jours) | Copernicus Open / **CC BY 4.0** | **Non** | Modéré / Moyen (GeoTIFF + risque sur-apprentissage sur 39 stations) | Optionnel (à tester prudemment) |
| **5** | **EUMETSAT CM SAF (CLAAS-3 / SARAH-3)** | Satellite géostationnaire | Couverture nuageuse SEVIRI, rayonnement solaire | Jusqu'à J−10 / J−5 (ICDR) | Gratuit, inscription EUMETSAT obligatoire | **Non** | Modéré / **Très élevé** | Non retenu (redondant et lourd) |
| **Exclu** | **Météo-France `BASE/HOR` (horaires)** | Observations sol | *(Contient `N`, `VV`, `INFRAR`, mais aussi `DHUMEC` !)* | 2015–2026 | Licence Ouverte Etalab 2.0 | **OUI (`DHUMEC`) — INTERDIT** | — | **EXCLUSION FORMELLE (règle 3)** |
| **Déconseillé** | **Météo-France SYNOP (OMM)** | Observations sol (3 h) | `n`, `nbas`, `vv`, `ww` (brouillard) | 2015–2026 | Licence Ouverte Etalab 2.0 | Non (champs OMM) | Moyen / Élevé (pas 3 h, stations ≠ INRAE, ~144 archives) | Non prioritaire |

---

## 2. Alerte réglementaire majeure (vérifiée en direct)

- **Météo-France — Données climatologiques de base horaires (`BASE/HOR`)** (`https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/HOR/`) :
  - L'inspection directe du dictionnaire officiel [`H_descriptif_champs.csv`](https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/HOR/H_descriptif_champs.csv) (HTTP 200, 14/12/2026) montre la présence explicite du champ :
    > `DHUMEC : durée d’humectation (en mn)`
  - Conformément à la **règle 3** (`docs/REGLES_DONNEES.md` : *« Toute source externe contenant des mesures d'humectation foliaire, quel que soit le réseau »*), **cette source est formellement exclue**, même si le code ignorait la colonne.
- **Dépôt public INRAE AgroClim sur DataSUD (`doi:10.57745/BQ0BWB`)** : **exclu par la règle 4** (utiliser uniquement la version Kaggle).

---

## 3. Fiches détaillées des 2 sources prioritaires recommandées

### 3.1 Rang 1 : Open-Meteo Historical Weather API (ERA5 / ERA5-Land)

- **Source & modèle sous-jacent (vérifié)** : API d'archive historique Open-Meteo exposant la réanalyse ECMWF **ERA5** (~25–31 km) et **ERA5-Land** (~9 km), gérée par le Copernicus Climate Change Service (C3S).
- **URL de base vérifiée (HTTP 200)** : `https://archive-api.open-meteo.com/v1/archive` avec **`models=era5_seamless`** (ou `models=era5`) et **`timezone=GMT`** figés explicitement.
- **Verrouillage reproductibilité (3 points vérifiés suite à la relecture M6 de Claude-Maurice)** :
  1. **Modèle figé (`models=era5_seamless`)** : testé en direct le 14/12/2026 sur Orléans (2023) — `models=era5_land` seul renvoie `NaN` pour `cloud_cover*`, `boundary_layer_height` et `surface_pressure` (variables atmosphériques absentes d'ERA5-Land), tandis que `models=era5` renvoie toutes les variables à ~25 km et `models=era5_seamless` combine **de façon déterministe** ERA5-Land (~9 km pour le sol) + ERA5 (~25 km pour l'atmosphère), sans jamais basculer sur `best_match` (IFS/CERRA). À figer obligatoirement dans toutes les URLs.
  2. **Fuseau horaire (`timezone=GMT`) et convention des heures INRAE (vérifiée sur `train/hourly/`, 2015–2023)** : l'analyse du pic de rayonnement solaire `rg` en hiver (jan./déc.) vs été (juin/juil.) sur 5 stations (`45234009` Orléans, `20303002` San-Giuliano, `29170002` Plomelin, `97117001` Le Moule, `97015001` Sinnamary) montre **aucun changement d'heure été/hiver** et un pic solaire symétrique autour de `heure` 12–13 à Orléans (11–12 en Corse, 12–13–14 en Finistère) → **`heure` (1 à 24) est en UTC fixe en métropole et Corse**, en **UTC−4 fixe en Guadeloupe (`971*`)** et en **UTC−3 fixe en Guyane (`97015*`)** (intervalle `(h-1):00 → h:00`). Dans `src/external/`, la jointure avec Open-Meteo `timezone=GMT` appliquera cet offset fixe par territoire (et l'alignement exact `heure` vs `heure-1` sera validé par corrélation sur `rg`/`t` de `train/` en B4).
  3. **Version et stabilité ERA5T** : les années **2015–2025** appartiennent au flux ERA5 consolidé (figé) ; seuls les 2 à 3 derniers mois de **2026** proviennent du flux préliminaire **ERA5T** (susceptible de révisions mineures ultérieures). En B4, noter la date exacte de téléchargement dans `external_data.md` et vérifier sur 2015–2023 qu'un second téléchargement redonne exactement les mêmes valeurs.
- **Licence & accès** : **CC BY 4.0** (usage académique/non commercial, sans compte ni clé API, attribution Open-Meteo + Copernicus C3S/ECMWF).
- **Couverture temporelle** : `1940-01-01` jusqu'à **J−5** (latence ERA5). Couvre **2015–2026** sauf les ~5 derniers jours de décembre 2026 (gérés par jointure gauche et tolérance aux `NaN`). Couvre les **53 stations** (métropole, Corse, Guadeloupe, Guyane).
- **Variables horaires vérifiées en direct (14/12/2026, CSV direct)** :
  - `cloud_cover` (%), **`cloud_cover_low`** (%), `cloud_cover_mid` (%), `cloud_cover_high` (%) ;
  - **`boundary_layer_height`** (m) ;
  - **`soil_moisture_0_to_7cm`** (m³/m³), `soil_temperature_0_to_7cm` (°C) ;
  - `surface_pressure` (hPa), `dew_point_2m` (°C), `vapour_pressure_deficit` (kPa), `et0_fao_evapotranspiration` (mm).
  - *Piège vérifié* : `terrestrial_radiation` dans Open-Meteo correspond au rayonnement solaire extraterrestre (vaut `0.0` la nuit), et **non** au rayonnement infrarouge thermique descendant — ne pas l'utiliser comme proxy infrarouge nocturne.
- **Pourquoi elle peut réduire la MAE (hypothèse physique)** :
  - `cloud_cover_low` la nuit pilote directement le refroidissement radiatif : un ciel bas couvert empêche la rosée même quand l'HR est élevée ; un ciel dégagé (`cloud_cover_low ≈ 0`) favorise la rosée même si l'HR sous abri est modérée.
  - `boundary_layer_height` bas (< 100 m la nuit) caractérise les nuits stables à inversion thermique (rosée et brouillard radiatif).
  - `soil_moisture_0_to_7cm` mesure la réserve hydrique superficielle alimentant la rosée par distillation nocturne.
  - Permet aussi de **combler les trous** éventuels des capteurs horaires INRAE (`i5`, `u`, `rg`) sans fuite.
- **Coût opérationnel** : 1 fichier CSV par station (`open_meteo/<station_id>.csv`) téléchargeable via une URL directe par station (~2–4 Mo/station pour 2015–2026 avec 7 variables sélectionnées, soit ~150–200 Mo pour 53 stations), lecture en < 10 s dans `fit` / `predict`.

### 3.2 Rang 2 : NASA POWER Hourly (CERES SYN1deg + MERRA-2)

- **Source & modèles sous-jacents (vérifié)** : NASA Langley Research Center — *Prediction Of Worldwide Energy Resources* (POWER), combinant observations satellitaires **CERES SYN1deg** (`1° × 1°`) et réanalyse **MERRA-2** (`0,5° × 0,625°`).
- **URL de base vérifiée (HTTP 200)** : `https://power.larc.nasa.gov/api/temporal/hourly/point`
- **Licence & accès** : **Domaine public NASA** (gratuit, sans compte ni clé API, citation NASA POWER).
- **Couverture temporelle** : 1981–2026, latence **2–3 jours** (MERRA-2) et **5–7 jours** (CERES radiatif). Valeurs manquantes codées `-999` (converties en `NaN` à la lecture). Couvre métropole, Corse et outre-mer.
- **Variables horaires vérifiées en direct (14/12/2026, CSV direct)** :
  - **`ALLSKY_SFC_LW_DWN`** : rayonnement infrarouge thermique descendant toutes conditions de ciel (*CERES SYN1deg*, MJ/h) ;
  - **`CLOUD_AMT`** : nébulosité satellitaire (*CERES SYN1deg*, %) ;
  - `PS` (pression de surface MERRA-2, kPa), `T2MDEW` (°C).
- **Pourquoi elle peut réduire la MAE (hypothèse physique)** :
  - Couplée à la température horaire INRAE `t` (ou `i5`), `ALLSKY_SFC_LW_DWN` permet de calculer le **bilan radiatif infrarouge net nocturne** $R_{L,\text{net}} = R_{L,\downarrow} - \varepsilon \sigma (T + 273{,}15)^4$, variable centrale des modèles physiques de rosée (Pedro & Gillespie, 1982 ; voir `docs/recherche/etat_de_l_art.md`).
- **Limite** : maille spatiale grossière (`~100 km` pour CERES), donc gain probablement moindre sur les microclimats locaux (relief/littoral) qu'Open-Meteo ERA5-Land, mais signal radiatif grandes longueurs unique sans compte CDS.

---

## 4. Architecture anti-fuite et protocole de test (pour B4 si retenu à J6)

1. **Aucune fuite temporelle ou spatiale (règles 1 et 2)** :
   - Les fichiers dans `external_dir` couvrent l'ensemble de la période utile (ex. `2015-01-01` à la dernière date disponible de 2026) afin que les organisateurs puissent exécuter `fit(train_dir, external_dir)` puis `predict(test_dir, external_dir)` sur le même `external_dir`.
   - Dans `src/external/`, la fonction de chargement reçoit explicitement les paires `(station_id, date)` **déjà filtrées** de `daily` :
     - pendant `fit`, seules les stations d'entraînement et les années hors `{2024, 2026}` sont jointes et lues ; aucune statistique (moyenne, normalisation, imputation) ne touche jamais 2024, 2026 ni les 14 stations de test ;
     - pendant `predict`, la jointure gauche (`how="left"`) aligne les variables externes sur `(station_id, date)` de `test_dir` et laisse `NaN` pour tout jour non couvert (ex. fin décembre 2026) ou station absente.
2. **Ablation propre** :
   - Chaque source retenue aura son propre booléen dans `Model.__init__` (`use_open_meteo: bool = True`, `use_nasa_power: bool = True`), désactivable via `run.py --params '{"use_open_meteo": false}'`.
   - Test obligatoire avant J6 : mesurer en CV GroupKFold par station (globale + par climat) le gain réel de la source sur le modèle incluant déjà les 5 blocs horaires INRAE (car `i5` horaire capture déjà une partie du refroidissement radiatif nocturne — il faut vérifier si `cloud_cover_low`, `boundary_layer_height`, `soil_moisture_0_to_7cm` et `ALLSKY_SFC_LW_DWN` apportent un gain additionnel net !).
