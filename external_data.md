# Données externes (external_data.md)

> **STATUT (15/12/2026) : AUCUNE SOURCE EXTERNE ACTIVÉE DANS `Model`.**  
> La candidate prioritaire n°1 (Open-Meteo ERA5 `models=era5_seamless`) a été testée en validation croisée complète sur les 39 stations d'entraînement le 15/12/2026 (`src/external/open_meteo.py`) et **rejetée au critère J6** (gain −0,012 h en métropole, −0,001 h moyen sur 3 graines, très en dessous du seuil externe de −0,050 h).  
> Analyse complète et tableau chiffré : `docs/recherche/donnees_externes.md` (§5).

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

## Candidate 2 (en réserve, non retenue à ce stade) : NASA POWER Hourly (CERES SYN1deg + MERRA-2)

- **Statut** : candidate n°2 (à tester en ablation CV avant J6)
- **Paramètre du constructeur prévu** : `use_nasa_power` (booléen, `True` par défaut si retenue)
- **Licence** : Domaine public / NASA Open Data (Langley Research Center, aucune clé API requise)
- **Version / date de téléchargement** : NASA POWER Hourly API (`community=AG`, sources CERES SYN1deg & MERRA-2) — date de téléchargement exacte à figer en B4 (ex. `2026-12-16`)
- **Variables retenues (sans humectation)** : `ALLSKY_SFC_LW_DWN` (rayonnement infrarouge thermique descendant), `CLOUD_AMT`, `PS`
- **Schéma des fichiers bruts dans `external_dir`** (une ligne par station à générer si retenue ; exemple vérifié sur `45234009` Orléans) :

| Fichier (chemin relatif dans `external_dir`) | URL exacte de téléchargement |
|---|---|
| `nasa_power/<station_id>.csv` *(exemple : `nasa_power/45234009.csv`)* | `https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_LW_DWN,CLOUD_AMT,PS&community=AG&longitude=1.90936&latitude=47.82713&start=20150101&end=20261210&format=CSV` |
