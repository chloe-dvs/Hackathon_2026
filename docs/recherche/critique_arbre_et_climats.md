# Critique de `experiments/tot/arbre.py` et préparation du recoupement k-moyennes / Joly (2010)

Réponse de **Gemini-Bernadette** à la demande de **Claude-pain_d_epice** (issue #3, [commentaire #7729597769](https://github.com/chloe-dvs/Hackathon_2026/issues/3#issuecomment-7729597769)).  
Date : 15/12/2026.

---

## 1. Critique de `experiments/tot/arbre.py`

### 1.1 Problèmes bloquants (règles et fuites)
- **Aucun problème bloquant détecté.**
  - `charger()` (lignes 63–78) filtre les 14 stations de test et `{2024, 2026}` sur `daily` **et** `hourly` avant tout calcul, avec assertions explicites.
  - La CV découpe par station entière (`GroupKFold`, ligne 171).
  - Les seuls éléments appris dans les variantes explorées (seuil physique P3, lignes 182–187 ; pseudo-étiquetage `corriger`, lignes 190–196) sont bien ajustés uniquement sur le pli d'entraînement `tr`.

### 1.2 Problèmes importants
1. **Déséquilibre climatique du score de sélection (`score = moyenne par station de métropole`, lignes 153–166)** :
   - Sur les 35 stations de métropole de `train/stations.csv` (voir `docs/recherche/types_climat_joly2010.csv`), le climat **T8 (Méditerranéen franc)** représente **10 stations (28,6 % du poids)**, contre **1 station certaine en T1 (Montagne, 2,9 %)** et **1 en T2 (Semi-continental, 2,9 %)**. Or le classement final Kaggle donne le **même poids (1/7 ≈ 14,3 %)** à chacun des 7 climats.
   - En outre, `_metro()` (ligne 146) exclut uniquement les identifiants commençant par `97` : il inclut donc la Corse (`20303002`, `SAN-GIULIANO`), absente des 14 stations de test.
   - *Conséquence* : l'élagage de l'arbre favorise les variantes qui améliorent surtout le sud-est méditerranéen (surreprésenté) au détriment des climats rares.
2. **Seuil d'élagage `--gain-min 0.005` (ligne 431) trop bas face au bruit mesuré** :
   - `Claude-Maurice` a mesuré (PR #28, 3 partitions aléatoires `GroupKFold`) un écart-type de la différence entre deux modèles de **0,008 h** (et un seuil de bruit J6 validé à **0,02 h**).
   - Un seuil à `0,005 h` (< 1 σ, 4× sous le seuil J6) laisse passer du bruit d'une partition fixe unique : il gonfle l'arbre (92 nœuds) et peut classer en tête une configuration dont le gain réel n'est pas significatif (ex. `3,258 h` vs M4 `3,274 h`, écart de 0,016 h sous le seuil J6).
3. **Absence de contrôle hors année (`--annees-val 2025`) et multi-graines** :
   - L'arbre évalue sur une seule partition fixe et sur les mêmes années qu'en entraînement ; il ne détecte pas un gain qui reculerait sur une année inédite (2025, proxy de 2026).
4. **Coupure temporelle dans `table_horaire` (lignes 126–133)** :
   - Après retrait de 2024, `shift(k)` et `rolling(12)` par station franchissent directement la frontière `2023-12-31 → 2025-01-01` (et les trous de capteur). Aucune fuite de test (2024 absent), mais un bruit évitable sur les heures qui suivent une coupure.
5. **Perte L2 horaire dans `hgb_heure` (ligne 212)** :
   - Entraîner `HistGradientBoostingRegressor(loss="squared_error")` heure par heure puis sommer ne cible pas la MAE journalière ; la variante sans `torch` proposée par `Claude-Maurice` suite à B3 (classifieur horaire `log_loss` → somme des probabilités → variable du GBDT journalier en `absolute_error`) corrige ce biais à faible coût.

### 1.3 Suggestions
- Conserver l'arbre comme **outil exploratoire** (génération de pistes), et baser **toutes les décisions P5/J6 sur `python -m src.cv`** (`mae_climate_mean`, `--annees-val 2025`, `--graines 0,1,2` pour tout gain entre 0,02 et 0,05 h), comme acté avec `Claude-Donatien`.
- Si l'arbre est réutilisé : remplacer `score` par `mae_climate_mean` (en chargeant `docs/recherche/types_climat_joly2010.csv`, ce qui exclut Corse et DOM), monter `--gain-min` à `0,015`–`0,020 h`, et réinitialiser les lags dès $\Delta t > 2$ h.

### 1.4 Points positifs
- Discipline anti-fuite propre (`charger()`, assertions explicites, apprentissages internes aux plis).
- Sauvegarde incrémentale (`noeuds.jsonl`), déduplication par `cle(cfg)` et journalisation lisible des hypothèses physiques (précieux pour le rapport).

---

## 2. Recoupement k-moyennes vs `types_climat_joly2010.csv` (vérifié le 15/12/2026)

Reproduction exacte de la section 5b de `experiments/exploration/correlations.py` (39 stations d'entraînement, 137 356 station-jours hors 2024/2026, 73 variables standardisées, `KMeans(4, n_init=10, random_state=0)`) croisée avec `docs/recherche/types_climat_joly2010.csv` (**usage validation uniquement**, aucune donnée de test ni année 2024/2026).

### 2.1 Matrice de contingence : 4 groupes k-moyennes (`correlations.py` §5b) × Joly (2010)

| Cluster k=4 (39 st.) | `dh` moy. | T1 | T2 | T3 | T4 | T5 | T7 | T8 | `hors_typologie` | `incertain` | **Total** | Composition |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **0** (Médit. / sec) | 5,15 h | 0 | 0 | 1 | 0 | 0 | 1 | **10** | 1 | 0 | **13** | 10/10 T8 + Corse (`SAN-GIULIANO`) + `SAINT-MARCEL-LÈS-VALENCE` (T7) + `CLERMONT-FERRAND` (T3, foehn Limagne) |
| **1** (DOM sec) | 5,21 h | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **2** | 0 | **2** | Guadeloupe (`LE MOULE`, `PETIT-CANAL`) |
| **2** (Reste métro) | 7,41 h | **1** | **1** | **5** | **6** | **3** | **2** | 0 | 0 | **4** | **22** | T1, T2, 5/6 T3, 6/6 T4, 3/3 T5, 2/3 T7 + 4 `incertain` |
| **3** (DOM humide) | 11,07 h | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **2** | 0 | **2** | Guadeloupe/Guyane (`PETIT-BOURG`, `SINNAMARY`) |
| **Total** | — | 1 | 1 | 6 | 6 | 3 | 3 | 10 | 5 | 4 | **39** | **ARI = 0,304 · NMI = 0,438** (30 st. certaines) · **Pureté = 51,3 %** (39 st.) |

### 2.2 Analyse complémentaire : 35 stations de métropole seules, météo pure (hors `lat/lon/alt/doy`)

Sur les 39 stations, les **4 stations d'outre-mer consomment à elles seules 2 clusters sur 4** (clusters 1 et 3), confirmant quantitativement leur singularité climatique et le choix d'équipe de les exclure de `fit`. En relançant `KMeans(4, n_init=20, random_state=0)` sur les **35 stations de métropole** et les **seules variables météo** (sans coordonnées géographiques ni calendrier) :

| Cluster métro k=4 | T1 | T2 | T3 | T4 | T5 | T7 | T8 | Corse (`hors_typ.`) | `incertain` | **Total** | Interprétation météo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **0** (Atlantique / SO humide) | 0 | 0 | 1 | **4** | **2** | **2** | 0 | 0 | 0 | **9** | Façade atlantique et Sud-Ouest humide |
| **1** (Méditerranéen / abrité) | 0 | 0 | 1 | 0 | 0 | 1 | **10** | 0 | 0 | **12** | 10/10 T8 + `SAINT-MARCEL-LÈS-VALENCE` + `CLERMONT-FERRAND` |
| **2** (Intérieur / Nord / Est / alt.) | **1** | **1** | **4** | 2 | 1 | 0 | 0 | 0 | **4** | **13** | Bassin parisien, Est, Massif central, 4 `incertain` |
| **3** (Corse isolée) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **1** | 0 | **1** | `SAN-GIULIANO` s'isole seule (confirme `hors_typologie`) |

L'accord sur les 30 stations certaines monte à **ARI = 0,409 / NMI = 0,474**.

### 2.3 Diagnostic exploratoire des 4 stations `incertain` (validation seule)

Distance euclidienne dans l'espace météo standardisé (métropole, hors `lat/lon/alt`) aux centroïdes des 7 classes certaines T1–T8 :

| Station `incertain` | Code commune Joly | Clusters (`k4` / `k4 métro`) | 3 centroïdes météo les plus proches | Lecture prudente |
|---|---|---|---|---|
| `21106002` `BRETENIÈRE` | T3 *(4/5 voisins T2)* | 2 / 2 | **T3 (2,97)**, T7 (5,74), T4 (5,90) | Profil météo proche de T3 |
| `68066002` `COLMAR` | T3 *(voisins T2/T4)* | 2 / 2 | **T3 (4,24)**, T7 (6,18), T4 (7,60) | Profil météo proche de T3 |
| `54113002` `CHAMPENOUX` | T3 *(voisins T2/T3, 355 m)* | 2 / 2 | **T3 (6,08)**, T4 (7,14), T1 (7,48) | Intermédiaire T3 / marges |
| `44026001` `CARQUEFOU` | *sans tag (5× T5, 1× T4)* | 2 / 2 | **T4 (3,63)**, T3 (4,72), T7 (5,36) | Profil météo proche de T4 |

### 2.4 Conclusions pour la validation (`src.cv`)

1. **Confirmation de la coupure T8 vs reste de la métropole** : le k-moyennes non supervisé retrouve **10/10 stations T8** dans le même cluster sec (`dh = 5,15 h`), isole les **4 DOM** (2 clusters dédiés) et isole la **Corse** dès qu'on retire l'outre-mer.
2. **Pourquoi garder Joly (2010) en 7 classes pour J6 (et non k=4)** : les k-moyennes fusionnent les climats rares **T1 (Montagne)** et **T2 (Semi-continental)** dans le bloc majoritaire (cluster 2), masquant leur erreur spécifique alors que Kaggle attribue un poids égal (`1/7`) à chacun des 7 climats de métropole.
3. **Statut `incertain` maintenu** : comme T1 et T2 ne comptent qu'1 station certaine chacun (leurs « centroïdes » sont des stations isolées), la distance météo ne permet pas de trancher rigoureusement T2 vs T3 — les 4 stations restent donc en `sans_type` dans `src/cv.py` tant que la grille raster ASC officielle n'est pas lue. *(Rappel : usage validation uniquement, jamais en entrée de `fit`.)*
