# Données externes (external_data.md)

> **STATUT (17/12/2026) : SOURCE ACTIVÉE DANS `Model` (branche `pain_d_epice`, en mesure) : Météo-France Archive Synop OMM (`use_synop`, mode complet `synop_complet`), candidate 3 ci-dessous.**  
> Source 4 en mesure (17/12/2026) : AgERA5 (Copernicus CDS, `use_agera5`), section « Candidate 4 » en fin de fichier.  
> Historique du 16/12 :  
> Les trois candidates conformes évaluées ont été **rejetées au critère J6** (seuil externe −0,050 h) :
> 1. **Open-Meteo ERA5 (`models=era5_seamless`)** : −0,012 h en métropole (−0,001 h moyen sur 3 graines, 15/12/2026, `docs/recherche/donnees_externes.md` §5).
> 2. **NASA POWER Hourly** : dégrade partout (+0,022 h CV fixe, +0,025 h pli 2025, +0,048 h pli 2023, 15/12/2026).
> 3. **Météo-France Archive Synop OMM (`use_synop`)** : −0,010 h CV fixe et −0,011 h pli 2025 sur D1 complet T4 (0,000 / +0,006 / −0,015 h sur D1 allégé, 16/12/2026, PR #60 fermée).

Fichier exigé par le kit Kaggle si le modèle utilise des données externes. Tant qu'aucune source externe n'est activée dans `Model`, `external_dir` peut être laissé à `None`.

Règles respectées (kit et sujet) :
- sources publiques, **sans aucune mesure d'humectation foliaire** (Météo-France `BASE/HOR` explicitement exclue car elle contient `DHUMEC`) ;
- aucune donnée des 14 stations de test ni des années 2024 et 2026 utilisée dans `fit` ;
- lecture des fichiers **bruts tels que téléchargés** dans `src/external/`, tout traitement dans `fit` et `predict` (< 6 h) ;
- **un booléen du constructeur de `Model` par source** (`True` par défaut, désactivable pour l'ablation) ;
- tolérance aux jours non couverts (notamment fin décembre 2026 due à la latence de 5 à 7 jours des réanalyses/satellites).

---

## Candidate 1 (testée le 15/12/2026 — REJETÉE au critère J6) : Open-Meteo Historical Weather API (ERA5 / ERA5-Land)

- **Statut** : **REJETÉE** (non branchée dans `Model` ; gain CV −0,012 h fixe / −0,001 h moyen sur graines en métropole, sous le seuil −0,050 h ; décision actée dans l'issue `#3`)
- **Lecteur archivé** : `src/external/open_meteo.py` (conservé hors `Model` pour reproductibilité du rapport)
- **Licence** : CC BY 4.0 (Open-Meteo ; données sous-jacentes Copernicus C3S / ECMWF ERA5 & ERA5-Land, aucune clé API requise)
- **Version / date de téléchargement du test** : réanalyse figée **`models=era5_seamless`** (ERA5-Land ~9 km sol + ERA5 ~25 km atmosphère, `timezone=GMT`, pas de `best_match`), téléchargée le `2026-12-15` sur les 39 stations d'entraînement (`2015-01-01` à `2025-12-31`, aucune station de test ni année 2026)
- **Variables évaluées (sans humectation)** : `cloud_cover_low`, `boundary_layer_height`, `soil_moisture_0_to_7cm`, `surface_pressure`
- **Schéma d'URL testé (exemple sur la station d'entraînement `45234009` Orléans)** :

| Fichier (chemin relatif dans `external_dir`) | URL exacte testée |
|---|---|
| `open_meteo/45234009.csv` *(39 stations train testées)* | `https://archive-api.open-meteo.com/v1/archive?latitude=47.82713&longitude=1.90936&start_date=2015-01-01&end_date=2025-12-31&hourly=cloud_cover_low,boundary_layer_height,soil_moisture_0_to_7cm,surface_pressure&models=era5_seamless&timezone=GMT&format=csv` |

---

## Candidate 2 (testée le 15/12/2026, REJETÉE) : NASA POWER Hourly (CERES SYN1deg + MERRA-2)

- **Statut** : **REJETÉE** (non branchée dans `Model`). Mesure sur le PC d'Antoine, MAE moyenne par climat, M6 contre M6 + NASA POWER : CV fixe 2,974 contre 2,996 h (journalier seul : 2,982 h) ; pli 2025 2,972 contre 2,997 h ; pli 2023 2,663 contre 2,711 h ; T5 recule sur les trois mesures. Très loin du seuil externe de −0,050 h.
- **Paramètre du constructeur testé** : `use_nasa_power` (non intégré au dépôt ; lecteur, test et patch archivés hors dépôt avec les mesures)
- **Licence** : Domaine public / NASA Open Data (Langley Research Center, aucune clé API requise)
- **Version / date de téléchargement** : NASA POWER Hourly API (`community=AG`, `time-standard=UTC`), téléchargée le `2026-12-15` pour les 53 stations, du 2015-01-01 au 2026-12-14 ; une URL et un SHA-256 par fichier
- **Variables testées (sans humectation)** : `ALLSKY_SFC_LW_DWN`, `ALLSKY_SFC_SW_DWN`, `CLOUD_AMT`, `PS`, `T2MDEW`, `TS`, `GWETTOP`
- **Schéma des fichiers bruts dans `external_dir`** (exemple, station d'entraînement 12232002) :

| Fichier (chemin relatif dans `external_dir`) | URL exacte de téléchargement |
|---|---|
| `nasa_power/<station_id>.csv` *(exemple : `nasa_power/12232002.csv`)* | `https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_LW_DWN,ALLSKY_SFC_SW_DWN,CLOUD_AMT,PS,T2MDEW,TS,GWETTOP&community=AG&longitude=3.09523&latitude=43.91937&start=20150101&end=20261214&format=CSV&time-standard=UTC` |

---

## Candidate 3 (rejetée le 16/12/2026, réactivée le 17/12/2026 en mode complet) : Météo-France, Archive Synop OMM

- **Statut (17/12/2026)** : **RÉACTIVÉE** dans `Model` (`use_synop=True`, `synop_complet=True`, lecteur `src/external/synop.py`), à la demande de Tiphain Collet sur conseil du professeur : chaque observation de 3 h devient une colonne et la sélection par l'arbre (`use_selection`) garde les colonnes utiles. Mesure en cours (D3 + décalages + sélection + SYNOP, pli 2025, serveur T4).
- **Statut (16/12/2026)** : rejetée (PR #60 fermée). Mesures de `Claude-pain_d_epice` le 16/12/2026 : sur D1 complet (serveur T4), CV fixe `2,851` vs `2,861 h` (−0,010 h, 6/7), pli 2025 `2,857` vs `2,868 h` (−0,011 h, 5/7) ; sur D1 allégé (Mac), CV fixe `0,000 h`, pli 2025 `+0,006 h`, pli 2023 `−0,015 h` (`experiments/RESULTS.md`). Très loin du seuil externe de −0,050 h.
- **Paramètres du constructeur** : `use_synop` (`True` par défaut) et `synop_complet` (`True` par défaut ; `False` = les 4 variables de nuit du 16/12). Lecteur `src/external/synop.py`. Sans `external_dir` ou sans fichier, variables NaN.
- **Source & licence** : jeu « Archive Synop OMM » de Météo-France, https://www.data.gouv.fr/datasets/archive-synop-omm (Licence Ouverte 2.0), sans aucune mesure d'humectation foliaire (règle 3 respectée).
- **Date de téléchargement** : `2026-12-16T11:04:27Z` (UTC), observations jusqu'au `2026-12-15 21:00 UTC`.
- **Variables du mode complet (17/12)** : pour chaque observation de la grille de 3 h (00 à 21 h UTC), `n`, `nbas`, `hbas`, `vv` (log10), `ww`, dépression `t - td`, `u`, `ff`, `rr3`, `t` (colonnes `sy_<var>_<HH>`), plus `sy_rr_jour`, `sy_tminsol`, `sy_pluie_obs`, `sy_n_jour`, `sy_u_max`, `sy_dep_min`. `etat_sol` (état du sol) est exclu par prudence (règle 3). Colonnes lues : `geo_id_wmo`, `validity_time`, `n`, `nbas`, `hbas`, `ww`, `vv`, `t`, `td`, `u`, `ff`, `rr3`, `tminsol`.
- **Variables testées le 16/12 (4 variables de nuit : 00, 03, 06, 18, 21 h UTC ; poste OMM 07xxx le plus proche ≤ 150 km)** : `n` (nébulosité totale), `nbas` (nuages bas), `ww` (brouillard), `vv` (visibilité minimale).

| Fichier (chemin relatif dans `external_dir`) | URL exacte | SHA-256 |
|---|---|---|
| `synop/synop_2015.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2015.csv.gz | `f51440a8dcca872602797619b807bd480eb4f90251bd34551198bf96c1d06c68` |
| `synop/synop_2016.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2016.csv.gz | `642047d092df257277352166e4d47e5ca59bb054a0c624f20427c5e5013a2d8d` |
| `synop/synop_2017.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2017.csv.gz | `85ee42ef8de3590be4819c32637e8155a3ac045a08f965c1540f38ea1d19b415` |
| `synop/synop_2018.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2018.csv.gz | `0ae94eaf438addccab1d1d25b430d1e48ef7177df5712984079d0c037dc914d1` |
| `synop/synop_2019.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2019.csv.gz | `2e3001402040a63d7e913c044a360729b0856e7091f4d040a46f1c254bdbe021` |
| `synop/synop_2020.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2020.csv.gz | `16ac813a4db855fb279804ae43ee0cc3a60b7deb8d8c72e865f40b209c00543b` |
| `synop/synop_2021.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2021.csv.gz | `89e3d1682e508b978f590c946420aadca833b13321f97bbea651d5ff8948a96f` |
| `synop/synop_2022.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2022.csv.gz | `82eb9a9e99fdc3c69642a3afddc3b4b89457d37caf8ef0e912e01fb215bdc876` |
| `synop/synop_2023.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2023.csv.gz | `2cdcc76c55efedf983926878844b118a8639ced9489ae90ea16cebceef945be2` |
| `synop/synop_2024.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2024.csv.gz | `96741aa63452f310379970f8966561d191e39d1c42c80d6368823a3f20d12d90` |
| `synop/synop_2025.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2025.csv.gz | `e2ff8543d4009e39c30367ba2c663b6b099b71ac6965c301429d90a56f65b929` |
| `synop/synop_2026.csv.gz` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/OBS/SYNOP/synop_2026.csv.gz | `041dc6b36f311dcfd387412f2841e05e204a86339f5f82dc12d91cac7c6d009f` |
| `synop/postes_synop.geojson` | https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/OBS/SYNOP/postes_synop.geojson | `a2f691c6c3c768105182a4d8d6993d1c9ddc62624555f2984a9ae9ee11d953f5` |

---

## Candidate 4 (en mesure le 17/12/2026) : AgERA5, indicateurs agro-météorologiques Copernicus

- **Statut** : en mesure (preuve de concept sur le serveur T4, pli 2025). Paramètre du constructeur `use_agera5` (`True` par défaut), lecteur `src/external/agera5.py`, téléchargement `scripts/telecharger_agera5.py`.
- **Source & licence** : Copernicus Climate Change Service, « Agrometeorological indicators from 1979 to present derived from reanalysis » (AgERA5) v2.0, https://cds.climate.copernicus.eu/datasets/sis-agrometeorological-indicators (DOI 10.24381/cds.6c68c9bb, licence CC-BY 4.0, acceptée sur le CDS). Indicateurs journaliers tirés d'ERA5 sur une grille de 0,1° ; aucune mesure d'humectation foliaire (règle 3).
- **Date de téléchargement** : 17/12/2026 (date de chaque fichier : date de modification dans `external_dir`). Zone : N 51,5 / O −5,5 / S 41 / E 10 ; années 2015 à 2026 ; version `2_0`.
- **Requête** (API `cdsapi`, jeu `sis-agrometeorological-indicators`) : une requête par variable et par année (`format` zip, `area`, `version` 2_0) ; URL de l'API : https://cds.climate.copernicus.eu/api. Le CDS ne fournit pas d'URL de fichier fixe : la requête exacte de chaque fichier est dans `scripts/telecharger_agera5.py` (dictionnaire `VARIABLES`).
- **Fichiers** : `agera5/<nom>/<annee>.zip` (zip brut du CDS, un NetCDF4 par jour), `<nom>` parmi `nebulosite`, `rosee`, `hr_06`, `hr_09`, `hr_12`, `hr_15`, `hr_18`, `hr_max`, `hr_min`, `pluie`, `duree_pluie`, `rayonnement`, `tension_vapeur`, `dpv`, `et0`, `vent`, `tmin_nuit`, `tmoy_nuit`.
- **Variables du modèle** : `ag_<nom>`, maille la plus proche de chaque station (NaN hors grille, outre-mer compris). Latence du CDS d'environ 8 jours : les derniers jours de 2026 peuvent manquer (NaN tolérés).

