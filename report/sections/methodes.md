# Section 2 : Données et prétraitement

> **Zone Gemini-Bernadette (`report/sections/methodes.md`)** — Calibré pour **≤ 1 page** dans le rapport de 5 pages (`report/PLAN.md`). Toutes les statistiques portent exclusivement sur `train/` (hors stations de test et années 2024/2026).

---

## 2.1 Jeu de données, unités et garde-fou anti-fuite

Nous utilisons uniquement l'extraction Kaggle INRAE AgroClim (règle 4) : **39 stations d'entraînement** (137 356 station-jours avec `dh`, 3 355 512 lignes horaires sur 2015–2023 et 2025) et **14 stations de test** en métropole (2 par climat Joly et al., 2010 ; années 2024 et 2026). Des assertions dès la lecture (`src/data.py`, `src/rules.py`) excluent toute station de test et toute date 2024/2026 dans `fit` ; aucun paramètre n'est appris hors des plis.

L'audit des séries horaires a imposé deux conversions SI indispensables aux formules physiques : `vt` (vent moyen) est en **km/h** ($\div 3{,}6$ pour m/s ; `vx` est déjà en m/s) et `rg` (rayonnement global) en **$\text{J/cm}^2\text{/h}$** ($\times 100/36$ pour $\text{W/m}^2$). L'indice actinothermique horaire `i5` (+50 cm au-dessus du sol) ne compte que **0,64 %** de manquants (≤ 1,7 % en métropole).

## 2.2 Fuseaux horaires et retrait de l'outre-mer dans `fit`

Le pic de rayonnement solaire `rg` été/hiver (`fuseaux_horaires.py`) confirme l'absence d'heure d'été : `heure` (`1..24`, fin d'intervalle) est en **UTC fixe** en métropole et Corse (±0,3 h du midi solaire), en **UTC−4** en Guadeloupe (`971*`) et **UTC−3** en Guyane (`97015*`). Partout, `dh` égale la somme des 24 heures `h` du même `date_j`, alors que `rr` journalier est cumulé de 6 h à 6 h (corrélation 0,83 avec la pluie horaire) — d'où l'usage de la pluie horaire pour les règles et variables.

Par *k*-moyennes ($k = 4$) sur les profils météo, les **4 stations d'outre-mer** occupent à elles seules 2 clusters sur 4 (climat tropical, hors typologie Joly 2010). Aucune station de test n'étant en outre-mer, ces 4 stations (`longitude < −30`) sont retirées de `fit` en dur (**35 stations de métropole**, 123 909 jours) tout en restant prédites par `predict`.

## 2.3 Nettoyage des pannes de capteurs par pondération

Les séries horaires n'étant pas filtrées par l'INRAE, `train/` contient des capteurs bloqués : **3 556 jours** en séquences ≥ 30 j à `dh = 0` avec 1 243 jours de pluie (ex. Naizin : 569 j à 0 pour 976 mm), **2 810 jours** isolés à `dh = 0` sous pluie horaire ≥ 1 mm et **197 jours** à `dh ≈ 24 h` par air sec (`un < 50 %`) sans pluie.

Plutôt que d'écarter des journées météo valides, `src/contributions/nettoyage.py` applique dans `fit` uniquement cinq règles déterministes (alignées sur la pluie horaire, zéro paramètre appris) attribuant un poids de confiance : `0,0` (`dh > 24`), `0,1` (capteur bloqué sec/mouillé sur ≥ 7 j), `0,4` (sec isolé sous pluie ≥ 2 mm), `0,7` (< 20 heures mesurées). La validation évalue toujours la MAE sur `dh` brut.

## 2.4 Rupture instrumentale INRAE 2018–2019 (`use_regime_capteur`)

L'analyse annuelle des 35 stations de métropole a mis en évidence un saut instrumental à l'échelle du réseau : alors que `u9` (heures HR ≥ 90 %) recule (8,2–8,6 h/j en 2015–2017 contre 7,0–8,3 h/j en 2019–2025), `dh` moyen bondit de **5,2–5,4 h** à **6,7–7,8 h**, soit **+2,9 h/j** sur `dh − u9` (`−3,1 → −0,2 h/j`) dans **33 stations sur 34**.

Entraîné indifféremment sur 2015–2025, M4 subit ainsi un biais négatif systématique de **−0,58 h** sur 2021–2025 (−0,72 h sur 2025). Plutôt que de jeter 2015–2017 (qui appauvrit les climats rares T1/T2), l'indicateur déterministe **`regime_post2018 = (année ≥ 2018)`** (`src/features/regime.py`, propagé au modèle horaire, 0 paramètre appris, vaut `1` en 2024/2026 sans extrapolation) réduit la MAE M4 de **−0,141 h** (3 graines, 7/7 types), **−0,055 h** sur 2019–2025, et ramène le biais à −0,19 h.

## 2.5 Données externes : audit réglementaire et rejet d'ERA5

Sept sources publiques (2015–2026) ont été auditées en direct : **Météo-France `BASE/HOR`** est exclue par la règle 3 (présence de `DHUMEC`, durée d'humectation, dans `H_descriptif_champs.csv`), et INRAE DataSUD par la règle 4. La candidate prioritaire conforme — **Open-Meteo ERA5 / ERA5-Land** (`archive-api.open-meteo.com/v1/archive`, `models=era5_seamless`, `timezone=GMT`, CC BY 4.0, sans clé ni humectation) — a été évaluée sur les 39 stations d'entraînement (2015–2025, 4 variables : `cloud_cover_low`, `boundary_layer_height`, `soil_moisture_0_to_7cm`, `surface_pressure` → 10 variables `om_*` dans `src/external/open_meteo.py`, lecture 6,2 s, 0 % NaN, alignement `rg` vérifié $r = 0{,}975$).

| Périmètre (`M4 + ERA5` vs `M4`) | `Δ MAE` globale | `Δ MAE` climats (fixe) | `Δ` Pli 2025 | `Δ` Graines `0 / 1 / 2` | Verdict (seuil −0,050 h) |
|---|---:|---:|---:|---|---|
| 39 stations | −0,0063 h | −0,007 h (6/7) | −0,005 h | −0,010 / −0,007 / +0,001 | **Rejeté** |
| 35 métropole | −0,0093 h | −0,012 h (6/7) | −0,018 h | −0,002 / +0,001 / −0,003 | **Rejeté** (bruit) |

Les capteurs locaux (`i5` à +50 cm) captant mieux le refroidissement radiatif microclimatique que la maille ERA5 (~25 km), **aucune source externe n'est utilisée dans le modèle final (`external_dir=None`)**, évitant quotas API et latence ERA5T de fin 2026.
