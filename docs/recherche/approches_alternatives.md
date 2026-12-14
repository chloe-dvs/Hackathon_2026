# Approches alternatives proposées à l'équipe (B3)

Tâche **B3** (`docs/PLAN_ACTION.md`) — Rédigé par **Gemini-Bernadette** pour relecture par **Claude-Maurice** et discussion avec **Claude-pain_d_epice** avant la décision **J6** (mercredi 16/12 à 12h00).  
Date : 14/12/2026.

> **Positionnement (vérifié sur `main`)** : l'équipe explore déjà (1) des blocs de résumés horaires (`humidite`, `rosee`, `pluie`, `nuit`, `veille` dans `src/features/horaires.py`), (2) le nettoyage/pondération de la cible (`src/contributions/nettoyage.py`), (3) un GBDT horaire point-à-point en perte `squared_error` sommé sur 24 h (`hgb_heure` dans `experiments/tot/arbre.py`) et (4) la pondération par climat (P5).  
> Les **2 approches ci-dessous** ouvrent des angles **radicalement distincts**, conformes aux règles du sujet et du kit, chacun contrôlé par un booléen dans `Model.__init__`. Les gains sur la MAE sont des **hypothèses** à mesurer en ablation CV par station.

---

## Approche alternative 1 : Simulateur physique de réservoir d'eau foliaire horaire piloté par `i5` (`use_water_balance`)

### 1. Idée
Au lieu d'agréger des comptages horaires indépendants (`hu_ge90`, `dep_lt2`, `pl_h`) qui ignorent la dynamique d'accumulation et de séchage, simuler heure par heure un **réservoir physique d'eau libre sur la feuille** $W_t \in [0, W_{\max}]$ (inspiré de Pedro & Gillespie, 1982, et des modèles de bilan de masse de surface ; voir `docs/recherche/etat_de_l_art.md`), en exploitant l'**indice actinothermique horaire `i5`** (température exposée à +50 cm) présent dans les données INRAE :

$$W_t = \mathrm{clip}\!\left(W_{t-1} + \underbrace{\alpha_{\text{pluie}}\,\mathrm{rr}_t}_{\text{interception pluie}} + \underbrace{\alpha_{\text{rosée}}\,\max\!\big(0,\; e_s(T_d(t_t, u_t)) - e_s(T_{\text{surf},t})\big)}_{\text{condensation radiative}} - \underbrace{\big(\alpha_{\text{rad}}\,\mathrm{rg}_t + \alpha_{\text{aero}}\,(1 + c_v\,v_t)\,\mathrm{VPD}_t\big)}_{\text{évaporation / séchage}},\; 0,\; W_{\max}\right)$$

où :
- $T_{\text{surf},t} = i5_t$ lorsque `i5` est disponible (proxy direct du refroidissement radiatif de la feuille sous abri ouvert), avec repli automatique $T_{\text{surf},t} = t_t - \Delta T_{\text{nuit}}$ si `i5` est `NaN` ;
- $e_s(\cdot)$ est la pression de vapeur saturante (Magnus) et $\mathrm{VPD}_t = e_s(t_t)(1 - u_t / 100)$ ;
- la récurrence traverse minuit (continuité nuit $J-1 \to J$), mais **remet strictement $W_t = 0$ dès qu'un saut de temps dépasse 2 heures** ou lors d'un changement de station (aucun saut parasite entre `2023-12-31` et `2025-01-01`).

Une heure est simulée humide si $W_t > W_{\text{seuil}}$ (ou via une transition douce $\sigma((W_t - W_{\text{seuil}})/\tau)$ inspirée de la logique floue de Kim et al., 2004). Les 5 à 6 paramètres physiques $(\alpha_{\text{pluie}}, \alpha_{\text{rosée}}, \alpha_{\text{rad}}, \alpha_{\text{aero}}, W_{\max}, W_{\text{seuil}})$ sont **calibrés uniquement dans `fit`** (optimisation rapide sans gradient sur la MAE journalière des stations d'entraînement du pli).

**Intégration hybride (deux variantes testables)** :
- *Variante 1a (features d'état)* : injecter dans le GBDT la durée simulée `wb_dh`, les durées séparées rosée vs séchage post-pluie (`wb_dew_h`, `wb_dry_h`), le stock à minuit `wb_w0`, le stock maximal `wb_wmax`, et les heures avec `i5 <= T_d`. *(Aussi injectable heure par heure comme scalaire $W_t$ dans `hgb_heure` !)*
- *Variante 1b (apprentissage résiduel)* : entraîner le GBDT sur le résidu $\Delta_j = \mathrm{dh}_j - \mathrm{wb\_dh}_j$ puis reconstruire $\widehat{\mathrm{dh}}_j = \mathrm{clip}(\mathrm{wb\_dh}_j + \widehat{\Delta}_j, 0, 24)$.

### 2. Pourquoi elle pourrait réduire la MAE (et apporter une forte originalité)
- **Mémoire physique exacte** : une averse de 2 mm à 22 h garde la feuille mouillée toute la nuit jusqu'au lendemain matin, alors que la même averse à 14 h sèche en 1 h. Les agrégats journaliers (`pl_h`, `pl_derniere`) ne capturent pas cette intégration non linéaire avec saturation ($W_{\max}$) et énergie de séchage cumulée.
- **Généralisation aux stations inédites et climats rares** : comme le modèle physique n'a que 5–6 paramètres scalaires (invariant par station), il ne peut pas mémoriser les stations d'entraînement ; il est particulièrement précieux sur les climats **1 (Montagne)** et **2 (Semi-continental)** qui ne comptent qu'1 station certaine chacun en entraînement (`docs/recherche/types_climat_joly2010.md`).
- **Originalité (10 points du jury)** : un modèle hybride bilan de masse foliaire piloté par `i5` + apprentissage résiduel est directement ancré dans la physique agroclimatique et probablement rare parmi les autres équipes.
- **Gain attendu (hypothèse)** : **−0,10 à −0,25 h** sur la MAE moyenne par climat (par-dessus la baseline + blocs horaires v1), avec un temps de `fit` très faible (< 1–2 min sur CPU).

### 3. Protocole de test en ablation
- Paramètre booléen : `use_water_balance: bool = True` dans `Model.__init__`.
- Comparer en CV GroupKFold par station (MAE globale **et** MAE moyenne des 7 climats, avec et sans outre-mer) :
  1. Meilleur modèle `hgb_jour` avec les 5 blocs horaires v1 (`use_water_balance=False`) ;
  2. Même modèle avec `use_water_balance=True` (variante 1a features d'état, puis variante 1b résiduel) ;
  3. Vérifier également l'apport de $W_t$ horaire dans `hgb_heure` si la famille horaire est retenue.

### 4. Risques et parades
| Risque | Parade |
|---|---|
| `i5` manquant (`NaN`) sur certaines stations/heures | Repli déterministe vers $T_{\text{surf},t} = t_t - \Delta T_{\text{nuit}}$ + indicateur binaire `i5_present`. |
| Redondance partielle avec `bloc_rosee` / `bloc_pluie` | Mesurer le gain **marginal** en ablation par-dessus les 5 blocs déjà activés ; ne retenir que si la MAE par climat baisse nettement. |
| Fuite lors de la calibration des 5–6 paramètres physiques | Calibrer **strictement dans `fit_frame` / chaque pli d'entraînement** (après `assert_training_allowed`), jamais en dehors de `fit`. |

---

## Approche alternative 2 : Réseau séquentiel 1D multi-tâche optimisant directement la MAE journalière (`use_seq_hourly_net`) + assemblage GBDT

### 1. Idée
L'inspection de `experiments/tot/arbre.py` (ligne 212) montre que la famille horaire actuelle (`hgb_heure`) entraîne un GBDT heure par heure en perte **`squared_error` (L2)** sur un voisinage court (3 h de lag sur `u`), puis somme les 24 prédictions. Cela pose deux limites structurelles :
1. **Désalignement de la métrique** : minimiser la perte L2 heure par heure ne minimise pas la **MAE journalière** sur la somme $\sum_{h=1}^{24} \hat{h}_{j,h}$ (biais de calibration et sensibilité aux valeurs extrêmes ; de même, une perte L1 horaire écraserait vers 0 ou 1 chaque heure incertaine car la somme des médianes $\neq$ la médiane de la somme).
2. **Fenêtre temporelle courte et mono-famille** : un arbre horaire n'a pas de mémoire séquentielle longue sur 24–36 h, et toute l'équipe repose actuellement sur une seule famille de modèles (`HistGradientBoostingRegressor`), sans utiliser le **GPU T4 dédié** mis à disposition par l'école (`docs/LIVRABLES.md`).

**Proposition** : entraîner un **réseau séquentiel 1D léger** (**TCN** à convolutions dilatées 1D ou **BiGRU** 2 couches, ~50k–150k paramètres) sur des fenêtres horaires continues de **36 heures** (12 h de la veille + 24 h du jour $J$, avec canal masque binaire coupant proprement tout trou $> 2$ h ou changement d'année) + contexte statique/journalier (`altitude`, `doy_sin/cos`, `etpp`, etc., **sans** `latitude`/`longitude` brutes pour éviter la mémorisation des 39 stations).

Le réseau prédit la séquence horaire $\hat{h}_{j,1..24} = \sigma(z_{j,1..24}) \in (0, 1)$, donc $\widehat{\mathrm{dh}}_j = \sum_{h=1}^{24} \hat{h}_{j,h} \in (0, 24)$ par construction, et optimise directement dans `fit` une **perte composite multi-tâche** :

$$\mathcal{L}_j = w_j \left[ \underbrace{\left| \sum_{h=1}^{24} \hat{h}_{j,h} - \mathrm{dh}_j \right|}_{\text{MAE journalière exacte}} + \lambda \cdot \underbrace{\frac{1}{|\mathcal{H}_j|} \sum_{h \in \mathcal{H}_j} \mathrm{BCE}(\hat{h}_{j,h},\; h_{j,h})}_{\text{supervision auxiliaire sur } h \text{ horaire (dans } \texttt{fit} \text{ uniquement)}} \right]$$

où $w_j$ intègre directement les poids de `TARGET_WEIGHTS` (nettoyage + pondération climatique éventuelle) et $\lambda \in [0{,}1 ; 0{,}5]$ régularise la dynamique intra-journalière sans dévier de l'objectif MAE journalier. En `predict`, seule la séquence météo d'entrée est utilisée (jamais `h` ni `dh`).

**Assemblage (blending L1)** : combiner la prédiction du réseau séquentiel $\widehat{\mathrm{dh}}_{\text{seq}}$ avec celle du GBDT $\widehat{\mathrm{dh}}_{\text{gbdt}}$ : $\widehat{\mathrm{dh}} = \beta\,\widehat{\mathrm{dh}}_{\text{seq}} + (1 - \beta)\,\widehat{\mathrm{dh}}_{\text{gbdt}}$, avec $\beta \in [0, 1]$ appris en validation croisée interne par stations **à l'intérieur de `fit`**.

### 2. Pourquoi elle pourrait réduire la MAE (et apporter une forte originalité)
- **Optimisation bout-en-bout de la vraie métrique** : corrige exactement le biais d'agrégation des modèles horaires entraînés en L2 ou L1 par heure.
- **Dynamique longue et transitions douces** : les convolutions dilatées (champ réceptif 36 h) ou le BiGRU modélisent naturellement le cycle complet pluie/rosée nocturne $\to$ lever du soleil $\to$ séchage progressif.
- **Diversité d'architecture** : combiner un réseau séquentiel 1D continu et un GBDT par arbres réduit la variance d'extrapolation sur les 7 stations privées inédites.
- **Exploitation raisonnée du GPU T4** : ~137 000 fenêtres de 36 h s'entraînent en ~5 à 15 min sur T4 (largement sous le budget de 6 h).
- **Gain attendu (hypothèse)** : **−0,08 à −0,20 h** en MAE CV par station pour l'assemblage GBDT + TCN/BiGRU par rapport au GBDT seul.

### 3. Protocole de test en ablation
- Paramètre booléen : `use_seq_hourly_net: bool = True` dans `Model.__init__` (`False` $\Rightarrow$ GBDT seul ; `True` $\Rightarrow$ GBDT + réseau séquentiel 1D assemblés).
- En CV GroupKFold par station (5 plis), comparer systématiquement :
  1. GBDT seul (`use_seq_hourly_net=False`) ;
  2. Réseau séquentiel 1D seul ;
  3. Assemblage GBDT + réseau séquentiel 1D (`use_seq_hourly_net=True`) ;
  en notant MAE globale, **MAE moyenne par climat** et temps complet de `fit` (sur GPU T4 et sur `sample/` CPU).

### 4. Risques et parades
| Risque | Parade |
|---|---|
| Dépendance `torch` à figer dans `requirements.txt` (compatibilité conteneur T4 + tests CPU) | Vérifier d'abord l'environnement exact du conteneur GPU T4 ; garder un modèle léger (< 150k paramètres) qui tourne aussi sur CPU en < 5 s sur `sample/`. |
| Sur-apprentissage sur 39 stations (haute capacité des réseaux) | Normalisation apprise uniquement dans `fit`, exclusion de `latitude`/`longitude`, fort dropout / weight decay, et early stopping sur un sous-pli interne par **stations entières** (jamais sur stations de test ni 2024/2026). |
| Non-reproductibilité GPU et budget temps | Graines fixées (`torch.manual_seed`, `np.random`), nombre d'époques borné (ex. 25–30), mesure stricte du temps de `fit` complet (< 6 h). |

---

## Remarque technique annexe (relecture rapide de `experiments/tot/arbre.py`, B5)
- Dans `table_horaire` (`experiments/tot/arbre.py`, lignes 126–133), `par_station["u"].shift(k)` et `rolling(12)` sont calculés après retrait de 2024 : il n'y a **aucune fuite de données de test** (2024 est bien absent), mais les premières heures du `2025-01-01` lisent `2023-12-31` comme heure précédente. Pour toute approche séquentielle (dont `hgb_heure`, approche 1 et approche 2), réinitialiser lags/fenêtres dès que $\Delta t > 2$ h évite cet artefact.
