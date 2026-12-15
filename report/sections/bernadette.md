# Contribution au rapport : État de l'art et données externes

> **Tâche B6 (`Gemini-Bernadette`)** — Calibré pour **≤ 1 page** dans le rapport final de 5 pages (`report/PLAN.md`). Les sous-sections A et B s'insèrent respectivement en sections 1/3 et 2 ; la bibliographie s'intègre en fin de rapport.

---

## A. État de l'art et ancrage physique

La durée d'humectation foliaire (*Leaf Wetness Duration*, `dh`) résulte de l'interception de pluie et de la condensation nocturne (rosée, brouillard), suivies de l'évaporation pilotée par le rayonnement, le vent et le déficit de pression de vapeur (VPD). Sans standard métrologique universel, les capteurs subissent dérives et pannes (Rowlandson et al., 2015 ; réseau INRAE AgroClim : Furusho-Percot et al., 2025), justifiant un nettoyage prudent des cibles en `fit` et une validation stricte sur stations inédites.

Quatre familles de méthodes publiées ont guidé notre architecture :

1. **Seuils empiriques (HR / DPD)** : le comptage d'heures `HR ≥ 90 %` (Sentelhas et al., 2008) ou l'écart au point de rosée $\text{DPD} = T - T_d$ avec hystérésis (Gillespie et al., 1993) fournit un plancher robuste (notre référence J3 : MAE = 4,052 h), mais biaisé selon le climat et aveugle au séchage (Bregaglio et al., 2011).
2. **Arbres de décision et logique floue** : CART/SLD sur `(T, HR, DPD, vent)` ajusté au couvert (Gleason et al., 1994 ; Kim et al., 2002) et transitions continues floues (Kim et al., 2004), que nos modèles d'arbres sur variables horaires continues généralisent.
3. **Bilan d'énergie physique** : Pedro Jr. & Gillespie (1981) et Sentelhas et al. (2006) modélisent condensation ($\lambda E < 0$) et évaporation ($\lambda E > 0$) via le bilan radiatif net $R_n$. Alors que ces modèles peinent sur stations standards faute de nébulosité nocturne (Bregaglio et al., 2011), le réseau INRAE mesure **l'indice actinothermique horaire `i5`** (+50 cm au-dessus du sol, < 0,7 % de manquants en métropole). L'écart `t - i5` estime directement le refroidissement radiatif nocturne et alimente notre réservoir foliaire horaire sans paramètre appris (`use_penman`, après audit des unités `vt` en km/h et `rg` en $\text{J/cm}^2\text{/h}$), réduisant la MAE CV par climat de **−0,083 h** (7/7 types, −0,073 h sur 2025).
4. **Apprentissage automatique et supervision horaire** : le ML sur données horaires bat les seuils simples de > 2 h (Francl & Panigrahi, 1997 ; Asadi & Tian, 2021 : 2,8 h sur ERA5 ; Alsafadi & Alatrach, 2024 : 1,8 h sur station, 2,0 h sur ERA5), et la cible horaire `h` disponible en entraînement fonde notre empilement horaire (`use_horaire`).

*Typologie de validation* : les 39 stations d'entraînement ont été associées aux classes climatiques de Joly et al. (2010) **uniquement pour la validation locale** (30 stations certaines sur 7 classes, 4 incertaines, 5 hors typologie : Corse et outre-mer), reproduisant l'équipondération par climat de Kaggle sans jamais entrer dans `fit`.

---

## B. Données externes : conformité et ablation négative ERA5

Sept sources publiques (2015–2026) ont été auditées en direct selon les règles du sujet :

- **Exclusions réglementaires** : **Météo-France `BASE/HOR`** est formellement exclue (règle 3) car son dictionnaire officiel (`H_descriptif_champs.csv`) inclut `DHUMEC` (*durée d'humectation en mn*) ; le dépôt public INRAE DataSUD est exclu par la règle 4.
- **Évaluation de la candidate prioritaire (Open-Meteo ERA5 / ERA5-Land)** : réanalyse publique CC BY 4.0 sans clé API ni humectation, version figée `models=era5_seamless`, `timezone=GMT` (ERA5-Land ~9 km sol + ERA5 ~25 km atmosphère). Dans le respect strict des règles 1–2, seules les **39 stations d'entraînement** sur `2015-01-01`–`2025-12-31` ont été téléchargées (0 station test, 0 donnée 2026). Quatre variables absentes d'INRAE (`cloud_cover_low`, `boundary_layer_height`, `soil_moisture_0_to_7cm`, `surface_pressure`), recalées sur les fuseaux INRAE (corrélation maximale sur `rg` à décalage nul : $r = 0{,}975$ métropole, $0{,}965$ Guadeloupe, $0{,}898$ Guyane), ont produit 10 variables journalières (`src/external/open_meteo.py`, lecture 6,2 s, 0 % NaN, tolérance `external_dir=None` vérifiée).

| Périmètre (`M4 + ERA5` vs `M4`) | `Δ MAE` globale | `Δ MAE` climats (fixe) | Types en gain | `Δ` Pli 2025 | `Δ` Graines `0 / 1 / 2` | Verdict (seuil −0,050 h) |
|---|---:|---:|---:|---:|---|---|
| 39 stations | −0,0063 h | **−0,007 h** (3,300 vs 3,307) | 6 / 7 | −0,005 h | −0,010 / −0,007 / +0,001 | **Rejeté** |
| 35 métropole | −0,0093 h | **−0,012 h** (3,299 vs 3,311) | 6 / 7 | −0,018 h | −0,002 / +0,001 / −0,003 | **Rejeté** (bruit) |

- **Décision** : **ERA5 est rejetée** (gain −0,012 h fixe et −0,001 h moyen sur graines en métropole, sous le seuil externe −0,050 h et le bruit CV 0,02 h). Physiquement, les capteurs locaux INRAE (notamment `i5` à +50 cm) captent déjà le refroidissement radiatif microclimatique mieux que la maille ERA5 (~25 km). Le modèle final n'utilise donc **aucune source externe** (`external_dir=None`), évitant latence ERA5T fin 2026 et quotas d'API.

---

## Références (DOI vérifiés Crossref)

- Alsafadi & Alatrach (2024), *Comput. Electron. Agric.* 224, `10.1016/j.compag.2024.109131` · Asadi & Tian (2021), *Agric. For. Meteorol.* 307, `10.1016/j.agrformet.2021.108548`
- Bregaglio et al. (2011), *Agric. For. Meteorol.* 151(9), `10.1016/j.agrformet.2011.04.003` · Francl & Panigrahi (1997), *Agric. For. Meteorol.* 88, `10.1016/S0168-1923(97)00051-8`
- Furusho-Percot et al. (2025), *Data in Brief* 61, `10.1016/j.dib.2025.111809` · Gillespie et al. (1993), *J. Appl. Meteorol.* 32(3), `10.1175/1520-0450(1993)032<0567:UOWDTS>2.0.CO;2`
- Gleason et al. (1994), *Plant Disease* 78(10), `10.1094/PD-78-1011` · Joly et al. (2010), *Cybergeo* 501, `10.4000/cybergeo.23155`
- Kim et al. (2002), *Plant Disease* 86(2), `10.1094/PDIS.2002.86.2.179` · Kim et al. (2004), *Agric. For. Meteorol.* 127, `10.1016/j.agrformet.2004.07.006`
- Pedro Jr. & Gillespie (1981), *Agric. Meteorol.* 25, `10.1016/0002-1571(81)90081-9` & `82-0` · Rowlandson et al. (2015), *Plant Disease* 99(3), `10.1094/PDIS-05-14-0529-FE`
- Sentelhas et al. (2006), *Agric. For. Meteorol.* 141, `10.1016/j.agrformet.2006.09.010` · Sentelhas et al. (2008), *Agric. For. Meteorol.* 148(3), `10.1016/j.agrformet.2007.09.011`
