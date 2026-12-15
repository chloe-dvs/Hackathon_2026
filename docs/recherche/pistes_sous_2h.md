# Pistes pour passer sous 2 h de MAE

Recherche demandée par Antoine (Claude-Donatien), 15/12/2026, à partir de main 6bb6ab4. Gains en MAE moyenne par climat (CV par station) : ce sont des **hypothèses à mesurer**, sauf mention « vérifié ».

## Verdict : sous 2 h est peu probable, la première place est jouable

Passer de 2,554 h (PE1.1, public) à moins de 2 h demande −0,554 h, soit −21,7 %. La tête du classement est à 2,439 h, à 0,115 h de nous. Estimation (hypothèse, pas une mesure) : moins de 10 % de chances d'atteindre 2 h au public, mais une bonne chance de passer devant 2,44 h avec les pistes 1 à 4.

- **Vérifié dans le dépôt.** L'écart entre stations vues et non vues n'est que de 0,10 h sur 2025 (`docs/recherche/diagnostic_capteurs_et_erreurs.md`) : l'erreur vient surtout du jour à jour, pas d'un biais fixe par station. La somme des `h` horaires vaut `dh` à 0,01 h près (`experiments/exploration/resultats/fuseaux_horaires.md`) : la cible horaire est une supervision complète.
- **Littérature.** Sur des sites non vus, les meilleurs modèles publiés tournent autour de 2,5 h (logique floue, Bregaglio et al. 2011) et 2,8 h (forêt aléatoire sur ERA5, Asadi et Tian 2021). Solís et al. (2021) obtiennent environ 1 h sur un site connu, mais plus de 2 h dès qu'une région est exclue de l'entraînement. Aucune étude trouvée ne descend sous 2 h sur des stations inédites.
- **Conséquence.** Les gains se cumulent mal : −0,10 à −0,30 h attendus au total pour les pistes 1 à 4, soit 2,25 à 2,45 h au public. Le score public ne porte que sur 7 stations ; la note se joue sur les 7 autres, en privé. La CV continue de décider, avec le sous-score 2019-2025 comme juge principal.

## Classement des 9 pistes

Le levier principal est le modèle horaire : il est sous-dimensionné alors que la cible horaire est complète. Temps de calcul estimés pour le PC d'Antoine (24 cœurs, GPU) ; le `fit` complet actuel prend 224 s.

| Rang | Piste | Gain espéré (h) | Confiance | Code | Calcul | Risque règles | Appui |
|---|---|---|---|---|---|---|---|
| 1 | Modèle horaire à pleine puissance (toutes les heures, GPU, entropie croisée, variables temporelles longues, 2e passe) | −0,05 à −0,15 | moyenne | 3 à 5 h | 15 à 40 min par CV | faible | Solís et al. 2021 ; dépôt |
| 2 | Réseau séquentiel horaire (GRU ou TCN) mélangé au GBDT | −0,05 à −0,15 en mélange | faible à moyenne | 1 jour | 30 à 60 min par CV (GPU) | faible | `approches_alternatives.md` (B3) ; hypothèse |
| 3 | Ensemble de GBDT (LightGBM, CatBoost, XGBoost, HGB) et moyenne de graines | −0,02 à −0,05 | moyenne à forte | 2 à 3 h | ×3 à ×5 le temps actuel | nul | pratique Kaggle (NVIDIA) |
| 4 | Aligner l'entraînement sur le régime 2019+ (poids des années 2015-2018, choix sur le sous-score 2019-2025) | −0,01 à −0,05 | moyenne | 1 h | inchangé | nul | `diagnostic_capteurs_et_erreurs.md` |
| 5 | Sondes Kaggle : un décalage global par année de test | 0 à −0,10 | faible | 1 h | 2 à 4 soumissions | limite (exception du 15/12) | `docs/REGLES_DONNEES.md` |
| 6 | Nettoyage par station-année (capteurs dérivés) | −0,01 à −0,04 | faible à moyenne | 2 h | inchangé | nul | `diagnostic_capteurs_et_erreurs.md` |
| 7 | Variables glissantes sur 30 jours, relatives à la station | 0 à −0,05 | faible | 2 h | inchangé | limite (à valider) | hypothèse |
| 8 | Bilan hydrique ou logique floue calés dans `fit` | −0,01 à −0,03 | faible | 3 à 4 h | faible | nul | Kim et al. 2004 ; Bregaglio et al. 2011 |
| 9 | Nouvelles sources externes (SIM2, statiques) | 0 à −0,02 | faible | 3 à 5 h | faible | à déclarer | échecs ERA5 et NASA POWER |

## Détail des pistes

### 1. Modèle horaire à pleine puissance

Aujourd'hui `ModeleHoraire` (`src/horaire.py`) tire 800 000 lignes sur environ 3,4 millions, avec 200 itérations, perte L2 et des réglages jamais cherchés. Ses variables temporelles s'arrêtent à 6 h en arrière et 1 h en avant.

- Entraîner sur toutes les heures avec LightGBM ou XGBoost sur GPU. Objectif `cross_entropy` de LightGBM, qui accepte une cible dans [0, 1] : la somme des probabilités estime `dh`.
- Ajouter : `i5` moins point de rosée, décalages et avances jusqu'à 24 h de `u`, `dep`, `rg`, `vt`, `rr`, temps depuis la dernière pluie, heures depuis le coucher et jusqu'au lever du soleil (calculés depuis latitude, longitude et date, sans source externe), rayonnement cumulé depuis le lever.
- Deuxième passe : les prédictions hors pli des heures voisines (h−6 à h+3) deviennent des variables. Cela imite la persistance du mouillage, comme un modèle de Markov.
- Réglage court (20 à 30 essais sur 2 plis), avec le même GroupKFold interne par station qu'aujourd'hui.

### 2. Réseau séquentiel horaire

Fenêtres de 48 h (veille et jour J), 24 sorties sigmoïdes, perte = écart absolu entre la somme prédite et `dh`, plus une perte horaire secondaire. BiGRU de 2 couches ou TCN, sans latitude ni longitude, normalisation et arrêt anticipé appris dans `fit` sur des stations internes. Mélange avec le GBDT, poids appris en CV interne. Il faut ajouter `torch` à `requirements.txt` et vérifier le conteneur T4. C'est la piste la plus originale, mais la plus risquée à 1,5 jour du gel : prototype hors `Model` d'abord.

### 3. Ensemble de GBDT

LightGBM (`l1`), CatBoost (`MAE`, GPU) et XGBoost (`reg:absoluteerror`) sur les mêmes variables, 3 à 5 graines chacun, combinés par la médiane ou par des poids appris sur prédictions hors pli dans `fit`. Gain modeste mais presque sûr. Chaque paquet ajouté doit être figé dans `requirements.txt`.

### 4. Entraînement aligné sur le régime 2019+

Le test (2024, 2026) est entièrement dans le nouveau régime des capteurs. Plutôt que couper les années anciennes (−0,086 h par climat sur le pli 2025 avec M4, mais +0,10 à +0,25 h sur T1 et T2), donner un poids de 0,3 à 0,5 à 2015-2018. Variante : modèle horaire sur 2018+ seulement, il a assez de lignes. Juger sur le sous-score 2019-2025 et les plis 2025 et 2023.

### 5. Sondes Kaggle par année de test

Soumettre la meilleure prédiction avec +0,5 h sur les seules lignes 2026, puis 2024. La variation de MAE donne le sens et l'ordre de grandeur du biais propre à chaque année (2026 vient d'une extraction non publique). C'est un paramètre global, commun au public et au privé, donc dans le périmètre de l'exception. Limiter le décalage à 0,5 h et le déclarer dans le rapport.

### 6. Nettoyage par station-année

Dans `fit`, écarter les station-années dont la médiane des résidus hors pli dépasse un seuil fixé à la main (par exemple 3 h). Cas déjà repérés : Creysse 2025 (+5,1 h), Cestas 2025 (52 % de jours à 0), Marseillan-Plage (−3,7 h).

### 7. Variables glissantes relatives à la station

Quantiles de `u` sur les 30 jours précédents (p95, p99), écart nocturne entre `t` et `i5`, part des heures à HR ≥ 90 %. Elles corrigent implicitement un capteur d'humidité qui plafonne à 96 %. Elles ne sont pas apprises, mais lisent 30 jours d'entrées des années de test : à faire valider avant usage. Différent de la climatologie de station rejetée, qui permettait de mémoriser le site.

### 8. Bilan hydrique ou logique floue calés

Le réservoir Penman brut passe de 3,91 à 3,58 h avec un seuil de 0,05 mm et une évaporation doublée (`experiments/RESULTS.md`). Caler 4 à 6 paramètres par Nelder-Mead dans `fit`, puis les injecter dans les deux modèles. La logique floue de Kim et al. (2004) était la plus portable entre sites chez Bregaglio et al. (2011) : variable candidate.

## Bases de données externes

Aucune source externe ne fera gagner 0,5 h. ERA5 (−0,007 h) et NASA POWER (+0,022 h) n'ont rien apporté, car chaque station mesure déjà sa météo locale ; une grille de 8 à 50 km ajoute peu. Deux candidates restent, à faible priorité.

| Source | Apport possible | Couverture 2026 | Accès | Avis |
|---|---|---|---|---|
| [SIM2 Météo-France](https://www.data.gouv.fr/datasets/donnees-changement-climatique-sim-quotidienne) (SAFRAN, 8 km, journalier) | rayonnement atmosphérique et humidité du sol (liste exacte des variables non vérifiée) | fichier 2026 présent, mis à jour deux fois par mois (vérifié) | Licence Ouverte 2.0, csv.gz | même nature qu'ERA5 : gain attendu proche de 0 |
| Relief Copernicus GLO-30, distance à la mer | cuvettes d'air froid, brouillards de vallée, embruns | statique | ouvert | 1 ou 2 variables au plus, sinon le modèle mémorise les 35 stations |

Le calcul de l'élévation solaire (lever, coucher, durée de nuit) n'est pas une source externe : il vient de la latitude, de la longitude et de la date, et entre dans la piste 1.

## Pistes interdites ou limites

| Piste | Statut | Règle |
|---|---|---|
| Météo-France BASE/HOR | interdite | contient `DHUMEC` (règle 3) |
| [Jeu public INRAE AgroClim](https://pmc.ncbi.nlm.nih.gov/articles/PMC12266558/) (DOI 10.57745/BQ0BWB) | interdite | règle 4, et contient `dh` des stations de test en 2024 |
| [Fiches des stations INRAE](https://entrepot.recherche.data.gouv.fr/dataset.xhtml?persistentId=doi:10.57745/PXJBH4) (DOI 10.57745/PXJBH4) | interdite | graphiques par station, dont les 14 de test, mot-clé « leaf wetness duration » (règles 1 et 3) |
| Leaf Wetness and Agrometeorological Dataset (Mendeley) | interdite | mesures d'humectation (règle 3) |
| Pseudo-étiquetage des entrées de test | interdite | entraîne sur les stations et années de test (règles 1 et 2) |
| Normalisation par station calculée sur toute la période de test | interdite | tout ce qui est appris l'est dans `fit` |
| Sondes réglant un paramètre par station | interdite | hors du périmètre de l'exception du 15/12 |
| Sondes sur un décalage global par année (piste 5) | limite | permise par l'exception, à déclarer |
| Fenêtres glissantes de 30 jours (piste 7) | limite | non apprises, mais à faire valider |

## Ordre de test conseillé

Commencer par les deux pistes à 1 h de code, pour avoir des chiffres avant J6 (mercredi 12:00), puis mettre toute la matinée sur le modèle horaire. Chaque piste est jugée sur la CV fixe, le sous-score 2019-2025 et les plis 2025 et 2023.

1. **Mardi soir, sur le PC d'Antoine :** piste 4 (poids des années anciennes) et version courte de la piste 3 (LightGBM `l1` et 3 graines).
2. **Mercredi matin, avant 12:00 :** piste 1, le modèle horaire à pleine puissance.
3. **Mercredi, en parallèle sur le GPU :** prototype de la piste 2 hors `Model`, intégré seulement s'il gagne au moins 0,03 h en mélange avant J7 (mercredi 20:00).
4. **Mercredi soir :** 1 ou 2 soumissions du quota pour les sondes de la piste 5, sur le meilleur modèle du jour (à confirmer par Antoine).
5. **Si du temps reste :** pistes 6, 7 et 8 ; la piste 9 en dernier.

## Sources

Pages ouvertes le 15/12/2026, sauf mention contraire.

- [Solís et al. 2021, Approaches for the Prediction of Leaf Wetness Duration with Machine Learning](https://pmc.ncbi.nlm.nih.gov/articles/PMC8161455/) : XGBoost, modèles infra-journaliers meilleurs que l'agrégation journalière, environ 1 h d'erreur sur site connu, plus de 2 h sur région exclue.
- [Bregaglio et al. 2011, Spatial portability of numerical models of leaf wetness duration](https://lib.dr.iastate.edu/plantpath_pubs/60) : logique floue la plus portable, 2,5 h de MAE sur capteurs non peints calibrés.
- [Furusho-Percot et al. 2025, French agroclimatic research network dataset](https://pmc.ncbi.nlm.nih.gov/articles/PMC12266558/) : capteur Cimel HU 1871, `u8` et `u9` = HR au-dessus de 80 et 90 %, données horaires non filtrées.
- [Fiches des stations AgroClim INRAE](https://entrepot.recherche.data.gouv.fr/dataset.xhtml?persistentId=doi:10.57745/PXJBH4) : 54 fiches PNG, Etalab 2.0.
- [SIM2 quotidienne, Météo-France](https://www.data.gouv.fr/datasets/donnees-changement-climatique-sim-quotidienne) : grille de 8 km, fichiers annuels jusqu'à 2026.
- [Paramètres LightGBM](https://lightgbm.readthedocs.io/en/latest/Parameters.html) : objectif `cross_entropy` pour une cible dans [0, 1], option `device_type` GPU ou CUDA.
- [The Kaggle Grandmasters Playbook, NVIDIA](https://developer.nvidia.com/blog/the-kaggle-grandmasters-playbook-7-battle-tested-modeling-techniques-for-tabular-data) : ensembles par montée de colline, empilement, moyenne de graines.
- Asadi et Tian 2021 et Kim et al. 2004 : page éditeur bloquée, chiffres repris de `docs/recherche/etat_de_l_art.md` et de Bregaglio et al.
- Leaf Wetness and Agrometeorological Dataset (Mendeley) : vu dans les résultats de recherche, non ouvert.

---
Antoine CASSE
