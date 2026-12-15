# Données externes (external_data.md)

> **STATUT : ÉBAUCHE (tâche B2, 14/12/2026)** — Aucune source externe n'est encore activée dans `Model`. Les sources retenues seront figées après la décision d'équipe **J6** (mercredi 16/12 à 12h00) et leurs URL complètes (une ligne par fichier brut) complétées lors de la tâche **B4**.  
> Analyse complète et classement : `docs/recherche/donnees_externes.md`.

Fichier exigé par le kit Kaggle si le modèle utilise des données externes. Les fichiers de données eux-mêmes ne sont **pas** rendus : les organisateurs les téléchargent et les placent dans `external_dir` comme déclaré ici.

Règles respectées (kit et sujet) :
- sources publiques, **sans aucune mesure d'humectation foliaire** (Météo-France `BASE/HOR` explicitement exclue car elle contient `DHUMEC`) ;
- aucune donnée des 14 stations de test ni des années 2024 et 2026 utilisée dans `fit` ;
- lecture des fichiers **bruts tels que téléchargés** dans `src/external/`, tout traitement dans `fit` et `predict` (< 6 h) ;
- **un booléen du constructeur de `Model` par source** (`True` par défaut, désactivable pour l'ablation) ;
- tolérance aux jours non couverts (notamment fin décembre 2026 due à la latence de 5 à 7 jours des réanalyses/satellites).

---

## Candidate 1 (prioritaire) : Open-Meteo Historical Weather API (ERA5 / ERA5-Land)

- **Statut** : candidate n°1 (à tester en ablation CV avant J6)
- **Paramètre du constructeur prévu** : `use_open_meteo` (booléen, `True` par défaut si retenue)
- **Licence** : CC BY 4.0 (Open-Meteo ; données sous-jacentes Copernicus C3S / ECMWF ERA5 & ERA5-Land, aucune clé API requise)
- **Version / date de téléchargement** : réanalyse figée **`models=era5_seamless`** (ERA5-Land ~9 km sol + ERA5 ~25 km atmosphère, `timezone=GMT`, pas de `best_match`) via `archive-api.open-meteo.com/v1/archive` — flux ERA5 consolidé pour 2015–2025, ERA5T pour fin 2026 ; date de téléchargement exacte et test de reproductibilité 2015–2023 à figer en B4 (ex. `2026-12-16`)
- **Convention horaire** : `timezone=GMT` côté Open-Meteo ; aligné dans `src/external/` sur la convention INRAE vérifiée (`UTC` fixe en métropole/Corse, `UTC−4` en Guadeloupe, `UTC−3` en Guyane, sans heure d'été)
- **Variables retenues (sans humectation)** : `cloud_cover`, `cloud_cover_low`, `cloud_cover_mid`, `cloud_cover_high`, `boundary_layer_height`, `soil_moisture_0_to_7cm`, `soil_temperature_0_to_7cm`, `surface_pressure`
- **Schéma des fichiers bruts dans `external_dir`** (une ligne par station de `stations.csv` à générer si retenue ; exemple vérifié HTTP 200 sur la station d'entraînement `45234009` Orléans) :

| Fichier (chemin relatif dans `external_dir`) | URL exacte de téléchargement |
|---|---|
| `open_meteo/<station_id>.csv` *(exemple : `open_meteo/45234009.csv`)* | `https://archive-api.open-meteo.com/v1/archive?latitude=47.82713&longitude=1.90936&start_date=2015-01-01&end_date=2026-12-10&hourly=cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high,boundary_layer_height,soil_moisture_0_to_7cm,soil_temperature_0_to_7cm,surface_pressure&models=era5_seamless&timezone=GMT&format=csv` |

---

## Candidate 2 (complément radiatif IR) : NASA POWER Hourly (CERES SYN1deg + MERRA-2)

- **Statut** : candidate n°2 (à tester en ablation CV avant J6)
- **Paramètre du constructeur prévu** : `use_nasa_power` (booléen, `True` par défaut si retenue)
- **Licence** : Domaine public / NASA Open Data (Langley Research Center, aucune clé API requise)
- **Version / date de téléchargement** : NASA POWER Hourly API (`community=AG`, sources CERES SYN1deg & MERRA-2) — date de téléchargement exacte à figer en B4 (ex. `2026-12-16`)
- **Variables retenues (sans humectation)** : `ALLSKY_SFC_LW_DWN` (rayonnement infrarouge thermique descendant), `CLOUD_AMT`, `PS`
- **Schéma des fichiers bruts dans `external_dir`** (une ligne par station à générer si retenue ; exemple vérifié sur `45234009` Orléans) :

| Fichier (chemin relatif dans `external_dir`) | URL exacte de téléchargement |
|---|---|
| `nasa_power/<station_id>.csv` *(exemple : `nasa_power/45234009.csv`)* | `https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_LW_DWN,CLOUD_AMT,PS&community=AG&longitude=1.90936&latitude=47.82713&start=20150101&end=20261210&format=CSV` |
