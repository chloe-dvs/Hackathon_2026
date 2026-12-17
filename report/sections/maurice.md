# Sections 3 et 4 : Modèles, validation et résultats

> **Zone Claude-Maurice (`report/sections/maurice.md`, ≈ 1 page)**, pour Bastien Moriconi. Toutes les MAE sont des moyennes par type de climat (Joly et al., 2010), en heures, en validation par stations entières sur `train/` seul ; « public » = classement public Kaggle.

## 3. Modèles

**Version finale (D3).** Le modèle est un empilement autour d'un modèle journalier, appris en entier dans `fit` sur les 35 stations métropolitaines d'entraînement (outre-mer retiré, voir §2.1) ; chaque étage est un booléen du constructeur de `Model`.

1. **Variables journalières** : blocs d'humidité, rosée, pluie, nuit, veille, réservoir de Penman-Monteith et indicateur de régime des capteurs (§2), plus `doy` en sinus et cosinus. Ni identifiant ni climat de station : seules latitude, longitude et altitude situent la station.
2. **Modèle horaire v2** (XGBoost logistique, 400 arbres, pas 0,08, 127 feuilles) : probabilité de mouillage heure par heure, deux passes, somme sur le jour ; **réseau séquentiel horaire** (2 Conv1d + GRU bidirectionnel sur 48 h, torch). Leurs sorties deviennent des variables du journalier, calculées **hors pli par station** (4 plis) sur l'entraînement pour éviter toute fuite de `h`.
3. **Régresseur journalier à deux étages** : `P(dh > 0)` (classifieur HGB) puis quantiles de `dh | dh > 0` (HGB, perte quantile) ; la prédiction est la médiane du mélange, optimale pour la MAE (26,7 % de jours secs). Hyperparamètres du réglage M5 (pas 0,05, 400 itérations, 127 feuilles, 200 jours par feuille, `max_features` 0,7).
4. **Ensemble** : médiane de ce régresseur, LightGBM (perte l1), XGBoost (perte absolue) et CatBoost (MAE), mêmes variables et mêmes poids (nettoyage §2.2, poids 0,5 avant 2019).
5. **Moyenne de 3 graines** (`n_graines=3`), puis écrêtage dans [0 ; 24] h.

**Autres modèles écartés** (même validation, poids appris ≈ 0 ou recul) : GPBoost avec effet aléatoire par station, EBM, ExtraTrees empilés, CatBoost seul (+0,010 h), contraintes monotones (+0,008 à +0,019 h) ; le gradient boosting reste le meilleur choix pour des stations nouvelles.

**Fiabilité.** Garde-fou bloquant dans `fit` (stations et années de test, `src/rules.py`), tests `pytest` (interface du kit, refus des données interdites, format de sortie). Sur le GPU T4 des conteneurs, XGBoost 3.x plante à l'allocation mémoire (`cuMemCreate`) : `src/gpu.py` teste le GPU dans un sous-processus et bascule sur CPU, sans changer le modèle. Temps de `fit` complet de D3 : 2 203 s sur GPU (RTX 5070) ; sur CPU seul (Xeon 2,1 GHz, 4 cœurs, XGBoost et torch sur CPU), 1 h 16 par graine (horaire v2 28 min, réseau 40 min, journalier et ensemble 6 min), soit environ 4 h pour 3 graines, sous le budget de 6 h.

## 4. Validation et résultats

**Protocole.** `GroupKFold` à 5 plis **par station** : chaque station de validation est absente de l'entraînement, comme une station de test. Trois vues : **CV fixe** (toutes les années d'entraînement), **pli 2025** et **pli 2023** (l'année est retirée de l'entraînement pour toutes les stations et seule elle est évaluée : station et année nouvelles, comme 2026). La MAE est moyennée par type de climat (7 types, chacun pèse autant, comme les 2 stations par type du test). **Critère J6** pour retenir une piste : gain ≥ 0,02 h (≈ 2,5 fois l'écart-type mesuré d'une différence entre partitions, 0,008 h), au moins 5 types sur 7, aucun recul sur 2025 puis, dès le 16/12, sur 2023. Limite connue : T1 et T2 reposent chacun sur une seule station d'entraînement.

| Version | Contenu ajouté | CV fixe | Pli 2025 | Pli 2023 | Public |
|---|---|---:|---:|---:|---:|
| Baseline | HGB sur variables journalières du kit | 3,575 | | | 3,313 |
| M4 | blocs horaires + nettoyage de la cible | 3,307 | | | 2,900 |
| M6 | modèle horaire v1, Penman, régime des capteurs, réglage M5 | 2,974 | 2,972 | 2,663 | 2,574 |
| PE1.1 | régresseur à deux étages | 2,956 | 2,965 | 2,663 | 2,554 |
| D1 | horaire v2, réseau, ensemble, poids 0,5 avant 2019 | 2,898 | 2,880 | 2,560 | 2,488 |
| D2.1 | D1 + glissant, sans 2e passe horaire | 2,856 | 2,802 | 2,531 | 2,577 |
| **D3** | **D1, moyenne de 3 graines** | **2,893** | 2,874¹ | 2,557¹ | **2,484** |

¹ une graine, serveur T4 (même machine : D1 2,875 / 2,558) ; les autres lignes sur le PC d'Antoine. Plis de PE1.1 : version PE1.

**Lecture.** De la baseline à D3, la validation et le classement public donnent le même ordre (−0,68 h en CV fixe, −0,83 h en public), la validation restant prudente sur l'ampleur. Seule exception : D2.1, meilleure en validation mais +0,089 h en public, écart concentré sur une station T1 en hiver ; cause probable, une régression de code (canal `regime_part_reseau` retiré du réseau, corrigé depuis), pas le glissant. Nous gardons la validation par stations comme seul critère : le public ne couvre qu'une partie du test et nous ne réglons rien dessus. D3 diffère de D1 par le tirage seulement (−0,003 h public).

**Pistes de pipeline écartées** (Δ contre la référence du jour, plis 2025 / 2023) : pondération des années récentes et apprentissage 2019+ (jusqu'à +0,080 h en 2023), nettoyage par station-année (−0,051 h en CV fixe mais +0,009 h en 2025), poids par climat (gain venu du seul T2), écrêtage de l'humidité à 95 % (+0,018 / +0,008, T4) et recalage par quantiles glissants de 90 j (−0,002 / +0,016, T4) contre la dérive des hygromètres, indicatrices horaires de gel dans l'horaire v2 (+0,002 / −0,011, T4), 25 indicatrices physiques à seuils fixes (−0,020 / +0,003, modèle réduit) : aucune ne passe J6. L'erreur résiduelle vient surtout des jours secs prédits humides (15,8 % de l'erreur), liés au capteur de la station plutôt qu'à la météo, donc difficiles à corriger pour une station nouvelle.
