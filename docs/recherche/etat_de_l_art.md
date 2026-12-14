# État de l'art : estimation de la durée d'humectation foliaire (LWD)

Tâche **B1** (`docs/PLAN_ACTION.md`) — Rédigé par **Gemini-Bernadette** pour l'équipe.  
Date : 14/12/2026.

> **Rigueur méthodologique** : les **14 DOI** cités ci-dessous ont tous été vérifiés par requête directe sur l'API Crossref (`HTTP 200`, titre, auteurs et année conformes, revérification complète le 14/12/2026). Les faits issus des publications et l'inventaire des colonnes INRAE (`data/raw/kaggle/train/`) sont marqués comme **vérifiés** ; les transpositions à notre jeu de données et les gains attendus sont signalés comme **hypothèses** à valider par ablation en CV par station.

---

## 1. Synthèse des 10 références vérifiées

| # | Référence | Famille | Lien (DOI) | Idée clé utile pour le hackathon |
|---|---|---|---|---|
| 1 | **Rowlandson et al. (2015)**, *Plant Disease*, 99(3), 310–319 | Synthèse / métrologie | https://doi.org/10.1094/PDIS-05-14-0529-FE | Hétérogénéité et dérives des capteurs de LWD ; cadre comparatif entre mesures et modèles empiriques/physiques. |
| 2 | **Furusho-Percot et al. (2025)**, *Data in Brief*, 61, 111809 | Contexte réseau INRAE | https://doi.org/10.1016/j.dib.2025.111809 | Documentation du réseau agroclimatique INRAE AgroClim (mesures de LWD et capteurs associés). *Règle 4 : utiliser uniquement le jeu Kaggle.* |
| 3 | **Sentelhas et al. (2008)**, *Agric. For. Meteorol.*, 148(3), 392–400 | Seuils empiriques (HR) | https://doi.org/10.1016/j.agrformet.2007.09.011 | Seuil simple `HR ≥ 90 %` : plancher robuste et portable multi-sites (référence J3), mais biaisé selon l'aridité du climat. |
| 4 | **Gillespie, Srivastava & Pitblado (1993)**, *J. Appl. Meteorol.*, 32(3), 567–573 | Application opérationnelle (LWD / DPD) | https://doi.org/10.1175/1520-0450(1993)032<0567:UOWDTS>2.0.CO;2 | Étude appliquée (calendrier fongicide sur tomate en Ontario) illustrant l'usage opérationnel d'estimations de LWD/DPD à partir de données météo standards. |
| 5 | **Gleason et al. (1994)**, *Plant Disease*, 78(10), 1011–1016 | Arbres de décision (CART) | https://doi.org/10.1094/PD-78-1011 | Modèle CART sur variables horaires standards (HR, DPD, vent) pour estimer les épisodes de rosée. |
| 6 | **Kim et al. (2002)**, *Plant Disease*, 86(2), 179–185 | CART/SLD + vent canopée | https://doi.org/10.1094/PDIS.2002.86.2.179 | Modèle CART/SLD amélioré par ajustement de la vitesse du vent à la hauteur du couvert (fort impact du vent sur rosée et séchage). |
| 7 | **Kim, Taylor & Gleason (2004)**, *Agric. For. Meteorol.*, 127(1–2), 53–64 | Logique floue | https://doi.org/10.1016/j.agrformet.2004.07.006 | Remplacement des seuils binaires rigides (HR, DPD, vent) par des transitions continues réduisant les erreurs aux frontières. |
| 8 | **Pedro Jr. & Gillespie (1981)**, *Agric. Meteorol.*, 25, 283–296 & 297–310 | Physique / bilan d'énergie | https://doi.org/10.1016/0002-1571(81)90081-9 ; https://doi.org/10.1016/0002-1571(81)90082-0 | Bilan d'énergie d'une feuille (rayonnement net, flux sensible/latent) pour simuler dépôt et évaporation de rosée à partir de données standards. *(Voir aussi la revue Huber & Gillespie, 1992, https://doi.org/10.1146/annurev.py.30.090192.003005.)* |
| 9 | **Bregaglio et al. (2011)**, *Agric. For. Meteorol.*, 151(9), 1163–1172 | Comparaison multi-climats | https://doi.org/10.1016/j.agrformet.2011.04.003 | Évaluation multi-sites (États-Unis, Italie) : CART surpasse souvent les modèles physiques stricts à grande échelle faute d'entrées microclimatiques fines ; forte sensibilité au pas de temps horaire vs journalier. |
| 10 | **Asadi & Tian (2021)**, *Agric. For. Meteorol.*, 307, 108548 | Machine learning + réanalyses | https://doi.org/10.1016/j.agrformet.2021.108548 | Random Forest piloté par réanalyse ERA5 : MAE = 2,8 h/jour (RMSE = 4 h), soit ≥ 2 h de moins que le seuil HR. *(Complété par Alsafadi & Alatrach, 2024, https://doi.org/10.1016/j.compag.2024.109131, et Francl & Panigrahi, 1997, https://doi.org/10.1016/S0168-1923(97)00051-8.)* |

---

## 2. Analyse par grande famille de méthodes

### 2.1 Seuils empiriques (HR et écart au point de rosée DPD)

- **Principe (vérifié)** :
  - Approche HR (Sentelhas et al., 2008) : compter le nombre d'heures où l'humidité relative dépasse un seuil fixe (typiquement `HR ≥ 90 %`). L'étude montre une bonne portabilité spatiale sur plusieurs climats comparée à des modèles physiques complexes privés d'entrées microclimatiques fines.
  - Approche DPD (écart au point de rosée $\text{DPD} = T - T_d$, avec hystérésis entre seuil de déclenchement et seuil de séchage ; voir l'évaluation comparative de Bregaglio et al., 2011, et l'application opérationnelle au calendrier fongicide de la tomate en Ontario par Gillespie, Srivastava & Pitblado, 1993).
- **Limites (vérifiées)** :
  - Bregaglio et al. (2011) soulignent que les seuils fixes de HR souffrent de **biais systématiques selon le climat** (surestimation en milieu très humide, sous-estimation en milieu sec ou en présence de fort refroidissement radiatif sous abri < 90 %).
  - Ils ignorent la dynamique d'accumulation d'eau par la pluie et la vitesse de séchage (vent, rayonnement solaire).
- **Lien direct avec nos données INRAE (vérifié)** :
  - Les fichiers horaires et journaliers contiennent déjà `u` (HR horaire), `u8` et `u9` (indicateurs/durées HR ≥ 80 % et ≥ 90 %), et `um`, `un`, `ux`, `u4` en journalier.
  - Utilité directe : fournir la référence physique **J3** et des variables de base, complétées par le DPD exact calculé à partir de `(t, u)` (formule de Magnus-Tetens).

### 2.2 Arbres de décision (CART/SLD) et logique floue

- **Principe (vérifié)** :
  - **Gleason et al. (1994)** ont introduit un modèle **CART** (*Classification and Regression Tree*) classant chaque heure en mouillée/sèche à partir de variables horaires standards (HR, DPD, vitesse du vent) pour estimer les épisodes de rosée.
  - **Kim et al. (2002)** ont couplé CART avec une analyse discriminante linéaire pas à pas (**CART/SLD**) et montré que la **hauteur de mesure du vent** est critique : ramener le vent estimé à 10 m vers la hauteur du couvert (~0,3 m) améliore nettement l'estimation de la LWD, car un vent trop fort empêche le refroidissement radiatif et accélère l'évaporation, tandis qu'un vent très faible limite le transport de vapeur vers la feuille.
  - **Kim, Taylor & Gleason (2004)** ont proposé un système à **logique floue** remplaçant les coupures binaires nettes (ex. HR = 89 % vs 90 %) par des degrés d'appartenance continus sur la température, l'humidité/DPD et le vent.
- **Ce qu'on en retient pour notre pipeline (hypothèse)** :
  - Les modèles d'arbres modernes (gradient boosting) généralisent naturellement CART, mais bénéficient fortement de variables horaires reflétant les régimes identifiés par Gleason/Kim : **classes/interactions vent × DPD nocturne**, **asymétrie nuit/jour**, et **indicateurs continus** (déficit de pression de vapeur VPD, DPD continu) plutôt que de simples comptages binaires.

### 2.3 Modèles physiques de bilan d'énergie et de rosée

- **Principe (vérifié)** :
  - **Pedro Jr. & Gillespie (1981, Parties I et II)** et la synthèse de **Huber & Gillespie (1992)** modélisent le bilan d'énergie d'une feuille exposée :
    $$R_n = H + \lambda E$$
    La rosée se forme lorsque le bilan radiatif net $R_n$ devient négatif (ciel clair la nuit, fort rayonnement infrarouge sortant) et refroidit la surface foliaire **sous la température de l'air $T$** jusqu'à franchir le point de rosée $T_d$ ($\lambda E < 0$, condensation). À l'inverse, au lever du soleil, $R_n > 0$ et le déficit de pression de vapeur (amplifié par le vent) pilotent l'évaporation jusqu'à épuisement de la lame d'eau accumulée (rosée + pluie interceptée).
  - **Bregaglio et al. (2011)** montrent toutefois que, sur de vastes territoires aux climats variés, les modèles purement physiques sans calibration locale souffrent lorsque le rayonnement grandes longueurs ou la nébulosité nocturne manquent, et que **la résolution horaire est essentielle** (dégradation mesurable si l'on n'utilise que des résumés journaliers).
- **Atout spécifique et vérifié du jeu INRAE AgroClim** :
  - L'inspection des en-têtes réels de `data/raw/kaggle/train/` confirme la présence de variables rarement disponibles dans les stations météo classiques :
    - **Horaires** (`hourly/<station_id>.csv`) : `t`, `u`, `rr`, `rg`, `par_h`, `vt`, `vx`, `u8`, `u9`, et surtout **`i5` (indice actinothermique à +50 cm au-dessus du sol)**, ainsi que la cible horaire `h` (présente en entraînement uniquement, vide en test).
    - **Journalières** (`daily/<station_id>.csv`) : en plus des agrégats (`tm`, `tn`, `tx`, `um`, `un`, `ux`, `rr`, `rrx`, `rg`, `par`, `v`, `vx`, roses des vents), on dispose de **`i1n`, `i1x`** (indice actinothermique à +10 cm), **`i5m`, `i5n`, `i5x`** (+50 cm), **`s1n`, `s1x`, `s5m`** (températures du sol) et **`etpp`** (évapotranspiration potentielle Penman-Monteith).
  - **Hypothèse forte pour le hackathon** : comme l'indice actinothermique `i5` mesure la température d'une sonde exposée au rayonnement à +50 cm au-dessus du gazon (et non sous abri à 2 m), l'écart **`i5 - t`** est un **proxy direct du refroidissement radiatif nocturne** (et donc indirectement de la nébulosité / du bilan grandes longueurs $R_n < 0$). L'écart **`i5 - T_d(t, u)`** indique directement si une surface exposée passe sous le point de rosée — ce qui comble précisément la principale faiblesse des modèles de rosée sur stations standards identifiée par Pedro & Gillespie (1981) et Bregaglio et al. (2011). *À vérifier en ablation (attention aux valeurs manquantes éventuelles de `i5` selon les stations).*

### 2.4 Apprentissage automatique et apport des réanalyses

- **Principe et résultats publiés (vérifiés)** :
  - **Francl & Panigrahi (1997)** ont été parmi les premiers à appliquer des réseaux de neurones artificiels (ANN) pour prédire l'humectation foliaire horaire du blé à partir de variables météo standards (température, HR, pluie, vent, rayonnement solaire).
  - **Asadi & Tian (2021)** ont combiné apprentissage automatique (notamment Random Forest) et données de réanalyse climatique **ERA5** sur un large réseau de stations : leur meilleur modèle (RF sur ERA5) atteint une **MAE de 2,8 h/jour** (RMSE = 4 h), réduisant MAE et RMSE d'**au moins 2 h** par rapport au seuil de HR classique.
  - **Alsafadi & Alatrach (2024)** ont comparé Random Forest, SVR, MLP et régression linéaire (approche ML multi-étapes) sur données de station et sur réanalyse ERA5 : Random Forest domine les autres modèles (en validation : **MAE = 1,8 h/jour** sur données de station, **2,0 h/jour** sur ERA5, soit seulement ~4 % de dégradation avec la réanalyse).
- **Lien avec notre baseline (vérifié / hypothèse)** :
  - Notre baseline actuelle (`HistGradientBoostingRegressor` journalier, PR #9) est à **MAE = 3,478 h** en CV GroupKFold par station (de 1,9 h dans le sud-est sec à 4,7 h dans l'ouest atlantique).
  - *Hypothèse* : l'exploitation complète du signal **horaire** (dont `h` en entraînement et `i5` en horaire), la modélisation de l'état hydrique cumulé (hystérésis pluie/rosée/séchage), le traitement des pannes de capteurs et l'éventuel apport ciblé de variables externes (ex. nébulosité / rayonnement thermique ERA5 en B2) offrent un levier important pour se rapprocher des meilleurs niveaux de la littérature sur stations inédites.

---

## 3. Enseignements transversaux pour nos choix d'équipe

### 3.1 Métrologie et pannes de capteurs (Rowlandson et al., 2015 ; Furusho-Percot et al., 2025)
- **Vérifié** : Rowlandson et al. (2015) rappellent qu'il n'existe pas de standard universel de mesure de la LWD ; l'angle, le vieillissement, le revêtement et la maintenance des capteurs induisent des écarts importants, voire des périodes défaillantes.
- **Conséquence pour nous** : cela confirme la pertinence de l'exploration de `Claude-pain_d_epice` sur les séries de `dh = 0` pendant des jours pluvieux dans `train/`. **Prudence en validation** (point critique) : le test Kaggle peut aussi contenir des capteurs imparfaits, donc toute pondération/nettoyage de la cible doit être appliqué **uniquement dans `fit`** et évalué sur le `dh` brut en validation (exactement comme proposé dans l'issue #3).

### 3.2 Généralisation spatiale inter-climats (Sentelhas et al., 2008 ; Bregaglio et al., 2011)
- **Vérifié** : l'évaluation finale du hackathon porte sur 7 stations jamais vues, **une par type climatique de métropole** (Joly et al., 2010), à poids quasi égal.
- **Conséquence pour nous (hypothèse)** :
  - Les variables qui encodent des mécanismes **physiques locaux invariants** (`i5 - t`, `i5 - T_d`, VPD, durée de pluie + énergie de séchage post-pluie, `etpp`, bilan d'eau de surface horaire) devraient mieux généraliser à des stations inconnues que des coordonnées géographiques brutes (`latitude`, `longitude`) ou une mémorisation implicite des stations d'entraînement.
  - Les 4 stations d'outre-mer (climat tropical, hors typologie métropolitaine) doivent continuer à être testées en ablation (avec vs sans, ou pondérées), car leur dynamique de pluie/rosée diffère des 7 climats de métropole évalués.

### 3.3 Dynamique temporelle et garde-fou anti-fuite
- **Vérifié (physique)** : un épisode d'humectation (rosée nocturne ou pluie de fin de journée) franchit souvent minuit : l'état humide de l'heure `1` du jour $J$ dépend des dernières heures du jour $J-1$. De même, la cible horaire `h` est disponible dans `train/hourly/` (uniquement pour les stations et années d'entraînement autorisées) mais vide dans `test/hourly/`.
- **Garde-fou strict (règles 1 et 2)** : tout décalage temporel (lag sur `J-1` ou fenêtre glissante) doit être calculé **strictement à l'intérieur** des stations et années autorisées pendant `fit` (aucune donnée de 2024 ou 2026 ne doit entrer dans `fit`, et aucune donnée des 14 stations de test quelle que soit l'année). En `predict`, seules les entrées autorisées (jamais `dh` ni `h`) sont utilisées.

---

## 4. Ouverture vers les tâches suivantes (B2 et B3)

- **Pour B2 (`docs/recherche/donnees_externes.md`)** : la littérature (Asadi & Tian, 2021 ; Alsafadi & Alatrach, 2024 ; Pedro & Gillespie, 1981) pointe les variables absentes des stations standards les plus utiles à la physique de la rosée : **nébulosité nocturne**, **rayonnement thermique descendant (grandes longueurs)**, **température de peau de surface**, **humidité du sol** et **type d'occupation du sol / topographie locale** — à évaluer dans des sources publiques autorisées couvrant 2015–2026 (ex. réanalyses ERA5 / ERA5-Land, données Météo-France / Copernicus sans aucune mesure d'humectation).
- **Pour B3 (2 approches alternatives, mardi 15h00)** : pistes préliminaires issues de cet état de l'art (à détailler et soumettre à la relecture de `Claude-Maurice`) :
  1. **Modèle hybride physique-ML avec réservoir d'eau foliaire horaire piloté par `i5`** : simuler heure par heure un stock d'eau de surface (apports par pluie `rr` + condensation estimée quand `i5 <= T_d` et `i5 < t`, pertes par évaporation proportionnelles au VPD, au vent `vt` et au rayonnement `rg`/`etpp`), puis injecter la durée simulée et les variables d'état comme features (ou en résiduel) du modèle ML.
  2. **Modélisation directe au pas horaire sur `h` + agrégation / calibration journalière** : exploiter la supervision horaire `h` disponible dans `train/hourly/` (uniquement sur stations/années autorisées) pour prédire la probabilité/fraction horaire d'humectation $p_{s,j,h} \in [0, 1]$ (en utilisant le contexte glissant sur la nuit et le matin), puis sommer $\sum_{h=1}^{24} \hat{p}_{s,j,h}$ (ou combiner avec le modèle journalier en empilement / résiduel), optimisé pour la MAE.
