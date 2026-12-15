# Anatomie des résidus OOF de M6 (`2019–2025`) et rupture continue du réseau (`use_rupture_continue`)

Livrable **M7 / M6.1** rédigé par **Gemini-Bernadette** (tâches `#7741883337` et `#7742304222`, validées par Antoine).  
Date : 15/12/2026.

> **Conformité stricte (`docs/REGLES_DONNEES.md`)** : toutes les mesures portent exclusivement sur les 35 stations de métropole de `data/raw/kaggle/train` (`for_training=True`, hors 2024/2026 et hors stations de test). L'indicateur `regime_part_reseau` (`use_rupture_continue=True`) est **strictement global au réseau** (fonction uniquement de `date`, aucune date par station, vaut `1,0` dès 2020 et donc en 2024 et 2026).

---

## 1. Anatomie des résidus OOF de M6 (`d8f62b7`, `use_deux_etages=False`) sur `2019–2025`

CV 5 plis par station sur les 35 stations de métropole (`n = 123 909`, dont `n = 75 314` sur `2019–2025`).  
Sur `2019–2025` : **MAE globale = 2,600 h** (proche du score public Kaggle M6 = **2,574 h**), **MAE par climat = 2,722 h**, biais moyen **−0,067 h**, biais médian **+0,000 h**.

### 1.1 Par saison et par mois (`2019–2025`)
| Saison | `n` | MAE (h) | Biais (`pred − dh`) | `dh` moyen | Part de l'erreur totale |
|---|---:|---:|---:|---:|---:|
| **Hiver (DJF)** | 18 579 | **3,547** | +0,019 | 8,82 h | **33,7 %** *(pic déc. 3,760 h, janv. 3,636 h)* |
| **Automne (SON)** | 18 792 | **2,796** | +0,142 | 9,11 h | **26,8 %** *(nov. 3,297 h, biais +0,474 h)* |
| **Printemps (MAM)** | 18 945 | 2,238 | −0,124 | 5,87 h | 21,6 % |
| **Été (JJA)** | 18 998 | **1,843** | **−0,300** | 4,92 h | **17,9 %** *(juil. 1,807 h, biais −0,435 h)* |

- **Hiver + Automne concentrent 60,5 % de toute la MAE restante** (presque 2× la MAE d'été : probable effet du gel/givre `T ≤ 0 °C`, des brouillards persistants et du séchage lent sur > 24 h).

### 1.2 Par régime et extrêmes `dh = 0` / `dh = 24` (`2019–2025`)
| Régime physique | Part des jours | MAE (h) | Biais (`pred − dh`) | Part de l'erreur totale |
|---|---:|---:|---:|---:|
| **`dh = 0`** *(sec exact)* | 25,4 % | 1,446 | **+1,446** | **14,1 %** |
| **`0 < dh ≤ 4`** *(humectation courte)* | 18,0 % | 2,846 | **+2,006** | **19,8 %** |
| **`4 < dh < 12`** *(modérée)* | 32,0 % | 2,540 | −0,385 | 31,2 % |
| **`12 ≤ dh < 22`** *(longue)* | 19,6 % | 3,412 | **−2,240** | 25,7 % |
| **`22 ≤ dh < 23,9`** *(quasi-saturé)* | 1,7 % | 4,145 | −3,939 | 2,8 % |
| **`dh = 24` exact** (`≥ 23,9 h`) | 3,2 % | **5,186** | **−5,185** | **6,4 %** *(9,2 % sur `dh ≥ 22`)* |
| *Rosée pure (`rr = 0`, `dh > 0`)* | *40,2 %* | ***3,074*** | ***−1,007*** | ***47,5 %*** |
| *Pluie (`rr > 0`, `dh > 0`)* | *34,4 %* | *2,901* | *−0,087* | *38,3 %* |

### 1.3 Par climat et par station (`2019–2025`)
- **Climat** : **T1** (3,371 h, biais +0,588 h) > **T3** (2,966 h) > **T4** (2,823 h) > **T5** (2,786 h) > **T7** (2,579 h) > **T2** (2,353 h) > **T8** (2,179 h, biais −0,349 h).
- **Stations les plus difficiles** : `MARSEILLAN PLAGE` (4,267 h, −3,18 h), `CREYSSE` (3,755 h, +1,83 h), `ORLÉANS` (3,530 h), `SAINT-GÈNES-CHAMPANELLE` (3,371 h), `VERSAILLES` (3,302 h), `FAGNIÈRES` (3,284 h), `NAIZIN` (3,256 h), `FOURQUES` (3,057 h, +2,55 h).

### 1.4 Anomalie résiduelle de 2018 et 2019 sous le binaire `year >= 2018`
- Sur `2020–2025`, le biais annuel de M6 est quasi nul (`+0,05 / +0,25 / +0,04 / −0,05 / −0,015 h`).
- En revanche, **2018 est la pire année (`MAE = 3,795 h`, biais `+0,765 h`)**, car le binaire `year >= 2018` classe toute l'année 2018 en nouveau régime alors que la bascule était encore en cours ; en retour, 2018 tire **2019 vers le bas (`−0,682 h`)**.

---

## 2. Forme mensuelle de la bascule réseau `2017–2019` et courbe continue `use_rupture_continue`

L'analyse mois par mois de `dh − u9` et la détection des points de rupture individuels (34/35 stations avec saut net ≥ +1,0 h, agrégés en **une seule courbe globale réseau**) montrent un déploiement progressif en deux vagues :
- `2016-12` : 0 % (référence pré-bascule, `dh − u9 ≈ −3,1 h/j`) ;
- `2017-06` : 26 % · `2017-12` : **41 %** (vague automne 2017 : `Plomelin +8,4 h`, `Naizin +8,0 h`, `Orléans`, `Versailles`) ;
- `2018-01`–`02` : plateau à 41–44 % (`dh − u9 = −5,55 / −4,35 h`) ;
- `2018-03` → `2018-06` : **56 % → 71 %** (vague principale de 10 stations ; `dh − u9` passe de `−4,35` à `+0,07 h`) ;
- `2018-12` → `2019-04` : **74 % → 88 %** (vague finale : `Thiverval`, `Montpellier`, `Lusignan`, `Toulenne`, `Cadaujac`, `San-Giuliano`) ;
- `2020-01+` : **100 %** (plateau moderne `1,0`, identique pour **2024 et 2026**).

### Comparaison de 6 variantes (M6 sans horaire, 35 stations métropole)

**Phase 1 — Screening rapide** (`lr=0.1, max_iter=120, max_leaf_nodes=63`) :

| Variante | CV `2015–2025` (clim.) | Sous-score `2019–2025` | `2018` | Pli `2025` | Pli `2023` |
|---|---:|---:|---:|---:|---:|
| `1_ref_binaire_2018` *(M6 actuel)* | 3,056 h | 2,781 h | 3,876 h | 3,041 h | 2,734 h |
| `2_cut_mars2018` | 3,061 (+0,005) | 2,769 (−0,012) | 3,797 | 3,033 (−0,008) | 2,734 (+0,000) |
| `4_courbe_reseau` *(remplace)* | **3,019 (−0,037)** | **2,750 (−0,031)** | 3,812 | **3,022 (−0,019)** | **2,730 (−0,004)** |
| **`5_binaire_plus_courbe`** *(ajoute)* | **3,019 (−0,037)** | **2,751 (−0,030)** | 3,838 | **3,018 (−0,023)** | **2,732 (−0,002)** |
| `6_courbe_isotonique` *(apprise dans `fit`)* | 3,057 (+0,001) | 2,779 (−0,002) | 3,799 | 3,031 (−0,010) | 2,736 (+0,002) |

**Phase 2 — Vérification en Réglage 1 exact** (`lr=0.05, max_iter=400, max_leaf_nodes=127`, `use_horaire=False, use_deux_etages=False`) :

| Variante | CV `2015–2025` (clim.) | Sous-score `2019–2025` | `2018` | Pli `2025` | Pli `2023` |
|---|---:|---:|---:|---:|---:|
| Référence binaire `regime_post2018` seul | 3,020 h | 2,746 h | 3,843 h | 2,997 h | 2,717 h |
| **`use_rupture_continue=True`** (`regime_post2018` + `regime_part_reseau`) | **2,981 h (−0,039)** | **2,715 h (−0,031)** | **3,769 h (−0,074)** | **2,997 h (+0,000)** | **2,710 h (−0,007)** |

- **Implémentation M6.1** : booléen **`use_rupture_continue: bool = True`** dans `Model.__init__`, ajoutant `regime_part_reseau` dans `src/features/regime.py` (`FEATURE_BLOCKS`) et dans `src/horaire.py` (`ModeleHoraire`). Quand `use_rupture_continue=False`, M6 (`d8f62b7`) reste strictement inchangé.
