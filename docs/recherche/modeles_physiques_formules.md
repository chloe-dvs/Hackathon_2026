# Formules et seuils physiques réutilisables depuis nos colonnes INRAE

Rédigé par **Gemini-Bernadette** suite à la décision de **Claude-Donatien** du 15/12 à 10h46 (issue #3, [commentaire #7730552112](https://github.com/chloe-dvs/Hackathon_2026/issues/3#issuecomment-7730552112) : objectif MAE < 2 h, priorité aux variables physiques horaires et au modèle horaire).  
Date : 15/12/2026.

> **Rigueur** : les unités INRAE ci-dessous ont été **mesurées sur les 3 355 512 lignes horaires de `train/hourly/`** (hors 2024/2026). Tous les DOI cités ont été vérifiés `HTTP 200` sur l'API Crossref. Toutes les variables proposées ci-dessous sont **déterministes (aucun paramètre appris hors `fit`)** et calculables **heure par heure** (pour le modèle horaire) puis **sommables/agrégeables par jour** (pour le GBDT journalier).

---

## 0. Piège d'unités INRAE vérifié sur `train/hourly/` (à appliquer impérativement)

Mesures directes sur `train/hourly/` (39 stations, 3 355 512 lignes hors 2024/2026 ; contrôle journalier/horaire sur `45234009`) :

| Colonne INRAE | Unité réelle vérifiée | Taux de `NaN` (`train/`) | Conversion SI obligatoire pour les formules physiques |
|---|---|---:|---|
| **`vt`** (vent moyen horaire) | **km/h** *(vérifié : `mean(vt) / v_daily = 3,603`, p50 = 5,0, p99 = 23,0)* | 0,62 % | **$U = \texttt{vt} / 3{,}6$ (en m/s)** — *ne pas utiliser `vt` brut dans CART ni Penman-Monteith !* |
| **`vx`** (rafale max horaire) | **m/s** *(vérifié : `max(vx_h) / vx_daily = 1,0`, p99 = 13,0)* | 0,48 % | déjà en m/s |
| **`rg`** (rayonnement global horaire) | **$\text{J/cm}^2\text{/h}$** *(vérifié : `sum(rg_h) / rg_daily = 1,0`, p99 = 330)* | 0,49 % | **$R_{g,\;\text{W/m}^2} = \frac{100}{36}\cdot\texttt{rg} \approx 2{,}778\cdot\texttt{rg}$** *(et $0{,}01\cdot\texttt{rg}$ en $\text{MJ/(m}^2\cdot\text{h)}$)* |
| **`t`** (température sous abri) | °C | 0,55 % | $T$ en °C |
| **`u`** (humidité relative) | % | 0,53 % | $RH = \mathrm{clip}(\texttt{u}, 1, 100)$ |
| **`rr`** (pluie horaire) | mm/h | 0,63 % | mm/h |
| **`i5`** (indice actinothermique +50 cm) | **°C** *(température exposée au rayonnement à +50 cm)* | **0,64 %** *(**≤ 1,7 % dans toutes les stations de métropole** ; max 7,3 % en Guyane)* | $T_{\text{surf}} \approx \texttt{i5}$ (repli sur `t` si `NaN`) |

### Grandeurs thermodynamiques communes (par heure, zéro paramètre appris)
- **Pression de vapeur saturante (kPa, Tetens/FAO-56)** :
  $$e_s(T) = 0{,}6108 \exp\!\left(\frac{17{,}27\,T}{T + 237{,}3}\right)$$
- **Pression de vapeur réelle et VPD (kPa)** :
  $$e_a = e_s(T)\,\frac{RH}{100}, \qquad \mathrm{VPD} = \max\big(0,\; e_s(T) - e_a\big)$$
- **Point de rosée $T_d$ (°C, Magnus)** et **écart au point de rosée ($\mathrm{DPD}$)** :
  $$\mathrm{DPD} = T - T_d(T, RH), \qquad \mathbf{\mathrm{DPD}_{i5} = \texttt{i5} - T_d(T, RH)}$$
  > **Variable clé manquante dans `src/features/horaires.py`** : `bloc_rosee` ne calcule que `t - Td` et `bloc_nuit` ne calcule que `min(i5 - t)`. L'écart horaire **`i5 - Td`** indique directement si la surface exposée à +50 cm passe **sous le point de rosée** ($\texttt{i5} \le T_d \Rightarrow$ condensation radiative active).

---

## 1. Modèle CART / SLD de Gleason et al. (1994) & Kim et al. (2002)

- **Références vérifiées (Crossref 200)** :
  - Gleason et al. (1994), *Plant Disease*, 78(10), 1011–1016, https://doi.org/10.1094/PD-78-1011
  - Kim et al. (2002), *Plant Disease*, 86(2), 179–185, https://doi.org/10.1094/PDIS.2002.86.2.179
- **Entrées par heure** : $T = \texttt{t}$ (°C), $RH = \texttt{u}$ (%), $U = \texttt{vt} / 3{,}6$ (m/s ; Kim et al., 2002 recommandent d'ajuster le vent vers la hauteur du couvert : tester $U$ et $U_{\text{canopée}} \approx 0{,}6\,U$), $\mathrm{DPD} = T - T_d$ (°C).
- **Arbre de décision et fonctions discriminantes publiées (hors pluie ; si $\texttt{rr} > 0 \Rightarrow$ mouillé)** :
  1. **Catégorie 1 (air trop sec)** : si $\mathrm{DPD} \ge 3{,}7\,^\circ\text{C}$ $\Rightarrow$ **sec (`0`)**.
  2. **Catégorie 2 ($\mathrm{DPD} < 3{,}7\,^\circ\text{C}$ et $U < 2{,}5\;\text{m/s}$, air calme)** :
     $$S_2 = 1{,}6064\sqrt{\max(T, 0)} + 0{,}0036\,T^2 + 0{,}1531\,RH - 0{,}4599\,(U \cdot \mathrm{DPD}) - 0{,}0035\,(T \cdot RH)$$
     **mouillé (`1`) si $S_2 > 14{,}46$**, sinon sec (`0`).
  3. **Catégorie 3 ($\mathrm{DPD} < 3{,}7\,^\circ\text{C}$, $U \ge 2{,}5\;\text{m/s}$ et $RH < 87{,}8\,\%$)** : **sec (`0`)**.
  4. **Catégorie 4 ($\mathrm{DPD} < 3{,}7\,^\circ\text{C}$, $U \ge 2{,}5\;\text{m/s}$ et $RH \ge 87{,}8\,\%$)** :
     $$S_4 = 0{,}7921\sqrt{\max(T, 0)} + 0{,}0046\,RH^2 - 2{,}3889\,U - 0{,}0390\,(T \cdot U) + 1{,}0613\,(U \cdot \mathrm{DPD})$$
     **mouillé (`1`) si $S_4 > 37{,}0$**, sinon sec (`0`).
- **Variables prêtes à coder** :
  - *Horaire* : `cart_wet` (binaire 0/1), `cart_wet_pluie` (`cart_wet | (rr > 0)`), `cart_marge` (marge continue $S_2 - 14{,}46$ en cat. 2, $S_4 - 37{,}0$ en cat. 4, négative en cat. 1/3 — évite l'effet de seuil brutal).
  - *Journalier* : `cart_dh` (somme 24 h de `cart_wet`), `cart_dh_pluie` (somme 24 h de `cart_wet_pluie`), `cart_serie_max` (plus longue séquence consécutive mouillée).

---

## 2. Modèle physique de rosée et séchage Penman-Monteith (Sentelhas et al., 2006 ; Pedro & Gillespie, 1981)

- **Références vérifiées (Crossref 200)** :
  - Sentelhas et al. (2006), *Agric. For. Meteorol.*, 141(2–4), 105–117, https://doi.org/10.1016/j.agrformet.2006.09.010
  - Pedro Jr. & Gillespie (1981), *Agric. Meteorol.*, 25, 283–296 & 297–310, https://doi.org/10.1016/0002-1571(81)90081-9 ; https://doi.org/10.1016/0002-1571(81)90082-0
- **Équation du flux de chaleur latente $\lambda E$ ($\text{W/m}^2$, unités vérifiées en kPa et $\text{W/m}^2$)** :
  $$\lambda E = \frac{s\,R_n + \frac{\rho_a c_p\,\mathrm{VPD}}{r_b}}{s + \gamma^*}$$
  avec :
  - $s = \frac{4098\,e_s(T)}{(T + 237{,}3)^2}$ ($\text{kPa}/^\circ\text{C}$, pente de la courbe de pression saturante) ;
  - $\rho_a c_p \approx 1200\;\text{J}/(\text{m}^3\cdot^\circ\text{C})$ ;
  - $\gamma^* = 0{,}066\;\text{kPa}/^\circ\text{C}$ (transfert double face, condensation ; ou $2\gamma = 0{,}132\;\text{kPa}/^\circ\text{C}$ en simple face) ;
  - **Résistance de couche limite d'une feuille / capteur plan** ($d = 0{,}07\;\text{m}$, Campbell & Norman / Sentelhas et al., 2006) :
    $$r_b = 180\,\sqrt{\frac{0{,}07}{\max(U,\; 0{,}1)}} \quad (\text{s/m})$$
  - **Rayonnement net $R_n$ ($\text{W/m}^2$) estimé uniquement depuis nos colonnes INRAE (`rg`, `i5`, `t`)** :
    $$R_n = (1 - 0{,}23)\,R_{g,\;\text{W/m}^2} + R_{L,\text{net}}, \qquad R_{L,\text{net}} \approx -25\,\max(0,\; T - \texttt{i5}) - 10$$
    *(Hypothèse physique à vérifier : par ciel clair la nuit, $T - \texttt{i5} \approx 2\text{ à }3\,^\circ\text{C} \Rightarrow R_{L,\text{net}} \approx -60\text{ à }-85\;\text{W/m}^2$ ; par ciel couvert, $T \approx \texttt{i5} \Rightarrow R_{L,\text{net}} \approx -10\;\text{W/m}^2$. Si `i5` est `NaN`, repli sur $R_{L,\text{net}} = -40\;\text{W/m}^2$ la nuit).*
- **Taux de condensation (rosée) et d'évaporation (séchage) en mm/h** ($\lambda = 2{,}45 \times 10^6\;\text{J/kg}$) :
  - **Condensation** ($\lambda E < 0$) : $D_t = \frac{-\lambda E}{2{,}45\times 10^6}\times 3600 = -\frac{\lambda E}{680{,}6}\;\text{mm/h}$ ;
  - **Évaporation** ($\lambda E > 0$) : $E_t = \frac{\lambda E}{680{,}6}\;\text{mm/h}$.
- **Réservoir d'eau foliaire fixe (zéro paramètre appris, pour tester immédiatement en ablation sans optimisation !)** :
  - Stock $W_t \in [0,\; W_{\max}]$ avec $W_{\max} = 0{,}30\;\text{mm}$ et seuil humide $W_{\text{seuil}} = 0{,}01\;\text{mm}$, **réinitialisé à $W_t = 0$ dès que $\Delta t > 2\;\text{h}$** ou changement de station :
    $$W_t = \mathrm{clip}\!\big(W_{t-1} + \texttt{rr}_t + D_t - E_t,\; 0,\; 0{,}30\big)$$
  - *Note* : si cette version à paramètres fixes gagne déjà en CV, une calibration légère des coefficients dans `fit` (Piste 1 de B3) pourra encore l'améliorer.
- **Variables prêtes à coder** :
  - *Horaire* : `pm_le` ($\lambda E$ continu), `pm_dew` ($D_t$), `pm_evap` ($E_t$), `pm_stock_w` ($W_t$), `pm_wet` ($W_t > 0{,}01$), `i5_minus_td` ($\texttt{i5} - T_d$).
  - *Journalier* : `pm_dh` (somme 24 h de `pm_wet`), `pm_dew_h` (heures avec $\lambda E < 0$), `pm_dry_h` (heures humides sans pluie ni condensation = durée de séchage), `pm_w0` (stock à `heure = 1` hérité de la veille), `i5_lt_td_h` (heures avec $\texttt{i5} \le T_d$).

---

## 3. Modèle DPD à hystérésis (Gillespie et al., 1993 ; Bregaglio et al., 2011)

- **Références vérifiées (Crossref 200)** : Gillespie, Srivastava & Pitblado (1993), https://doi.org/10.1175/1520-0450(1993)032<0567:UOWDTS>2.0.CO;2 ; Bregaglio et al. (2011), https://doi.org/10.1016/j.agrformet.2011.04.003.
- **Règle d'état horaire (5 lignes, zéro paramètre appris, réinitialisée dès $\Delta t > 2$ h)** :
  - Début d'humectation (`etat = 1`) si $\mathrm{DPD} < 1{,}8\,^\circ\text{C}$ **ou** $\texttt{i5} - T_d \le 0$ **ou** $\texttt{rr} > 0$ ;
  - Fin d'humectation (`etat = 0`) seulement lorsque $\mathrm{DPD} \ge 3{,}7\,^\circ\text{C}$ **et** $\texttt{rr} = 0$ ;
  - Entre $1{,}8$ et $3{,}7\,^\circ\text{C}$ : conservation de l'état de l'heure précédente (hystérésis condensation vs séchage).
- **Variables prêtes à coder** : `dpd_hyst_wet` (horaire 0/1) et `dpd_hyst_dh` (somme 24 h).

---

## 4. Priorité de test recommandée (en lien avec le modèle horaire et le critère J6)

1. **En premier (très rapide, fort gain attendu sur le modèle horaire ET journalier)** :
   - **`i5 - Td`** horaire + **réservoir Penman-Monteith fixe** (`pm_stock_w`, `pm_le`, `pm_dh`, `pm_dry_h`) : résume en 1 scalaire continu l'état d'humectation accumulé (pluie + rosée radiative `i5` − séchage VPD/`rg`/`vt`), ce qui manque le plus au modèle journalier comme au modèle horaire.
2. **En deuxième** :
   - **CART Gleason/Kim** (`cart_wet_pluie`, `cart_marge`, `cart_dh_pluie`) avec conversion impérative $U = \texttt{vt}/3{,}6$ (et variante $U_{\text{canopée}} = 0{,}6\,U$).
3. **En troisième** :
   - **DPD à hystérésis** (`dpd_hyst_wet`, `dpd_hyst_dh`), très léger et complémentaire des seuils fixes.
- **Validation** : chaque bloc derrière un booléen, évalué via `python -m src.cv` (`mae_climate_mean`, ≥ 5/7 types, `--graines 0,1,2`, `--annees-val 2025`), seuil J6 = `0,02 h`.
