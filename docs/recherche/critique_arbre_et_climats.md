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

## 2. Recoupement k-moyennes vs `types_climat_joly2010.csv`

- **Statut** : en attente du push du commit `5a19680` sur `origin/pain_d_epice` (le fichier `experiments/exploration/resultats/correlations_20261214_1221.md` n'est pas encore sur le dépôt distant au 15/12 à 10h20).
- **Protocole prêt dès le push** : croisement exact (table de contingence 4 groupes k-moyennes × 7 types Joly + `incertain` + `hors_typologie`, indice V de Cramér / pureté par cluster) pour vérifier :
  1. si le groupe méditerranéen à 13 stations regroupe bien les 10 stations T8 + la Corse (`SAN-GIULIANO`) + 2 stations voisines (hypothèse : `SAINT-MARCEL-LÈS-VALENCE` T7 et/ou `CLERMONT-FERRAND` T3 / `SAINT-JEAN-ET-SAINT-PAUL` T2) ;
  2. où tombent nos 4 stations `incertain` (`CARQUEFOU`, `COLMAR`, `BRETENIÈRE`, `CHAMPENOUX`) dans les profils météo k-moyennes (à titre indicatif de validation uniquement).
- **Point de vigilance méthodologique (validation)** : même si les 4 groupes k-moyennes recoupent bien la coupure méditerranéen / reste de la métropole, la **typologie Joly et al. (2010) en 7 classes reste la référence pour le critère J6**, car le sujet officiel strates les 14 stations de test sur Joly (2010) (2 par type). Un regroupement en 4 clusters fusionnerait les climats rares (T1 Montagne, T2 Semi-continental) dans le bloc majoritaire de 22 stations et masquerait leur erreur spécifique. *(Rappel : usage validation uniquement, rien d'appris sur les stations de test.)*
