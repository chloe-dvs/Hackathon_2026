# Données externes (external_data.md)

> **STATUT (15/12/2026) : AUCUNE SOURCE EXTERNE ACTIVÉE DANS `Model`.**  
> La candidate prioritaire n°1 (Open-Meteo ERA5 `models=era5_seamless`) a été testée en validation croisée complète sur les 39 stations d'entraînement le 15/12/2026 (`src/external/open_meteo.py`) et **rejetée au critère J6** (gain −0,012 h en métropole, −0,001 h moyen sur 3 graines, très en dessous du seuil externe de −0,050 h).  
> Analyse complète et tableau chiffré : `docs/recherche/donnees_externes.md` (§5).  
> La candidate n°2 (NASA POWER Hourly) a été testée le 15/12/2026 sur le PC d'Antoine et **rejetée** : elle dégrade la MAE moyenne par climat (CV fixe +0,022 h, pli 2025 +0,025 h, pli 2023 +0,048 h). Voir la section Candidate 2.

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

## Candidate 3 (en mesure le 16/12/2026) : Météo-France, Archive Synop OMM

- **Statut** : en mesure (CV fixe, plis 2025 et 2023, contre D1). Gardée seulement si le gain atteint 0,05 h et passe J6.
- **Paramètre du constructeur** : `use_synop` (`True` par défaut) ; lecteur `src/external/synop.py`.
- **Source** : jeu « Archive Synop OMM » de Météo-France, https://www.data.gouv.fr/datasets/archive-synop-omm (Licence Ouverte 2.0). Messages SYNOP internationaux (OMM), sans aucune mesure d'humectation foliaire.
- **Date de téléchargement** : `2026-12-16T11:04:27Z` (UTC). Fichier 2026 téléchargé avec des observations jusqu'au 2026-12-15 21:00 UTC.
- **Variables lues** : `n` (nébulosité totale), `nbas` (nuages bas), `ww` (temps présent), `vv` (visibilité). Postes métropolitains (OMM 07xxx) présents en 2015, grille de 3 h ; poste le plus proche de chaque station (≤ 150 km, sinon NaN). Ni distance ni identifiant de poste comme variable.
- **Variables du modèle** : `sy_n_nuit`, `sy_nbas_nuit`, `sy_brouillard_nuit`, `sy_vv_min_log` (nuit = 00, 03, 06, 18, 21 h UTC).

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
