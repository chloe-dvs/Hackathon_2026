# Règles sur les données (à respecter sans exception)

Source : sujet officiel, sections 3 et 5.

## Interdit pour l'entraînement et le réglage des modèles

« Entraînement ou réglage » couvre tout : apprentissage, choix d'hyperparamètres, sélection de variables, calibration, normalisation, imputation, détection d'aberrants, early stopping, et toute statistique calculée pour construire le modèle.

1. **Toute donnée mesurée aux 14 stations de test**, quelle que soit la variable et quelle que soit l'année :
   Chaux-des-Prés, Laqueuille, Bergheim, Mirecourt, Le Pin-au-Haras, Mons-en-Chaussée, Le Rheu, Montreuil-Bellay, Ploudaniel, Saint-Laurent-de-la-Prée, Auzeville-Tolosane, Prigonrieux, Avignon, Gruissan.
2. **Toute donnée des années de test 2024 et 2026**, quelle que soit la source (données distribuées ou externes, y compris aux stations d'entraînement).
3. **Toute source externe contenant des mesures d'humectation foliaire**, quel que soit le réseau.
4. **Le jeu de données public INRAE** : on utilise obligatoirement la version distribuée sur Kaggle (les données des stations de test et l'humectation des années de test en ont été retirées).

## Seul usage permis des années de test

Pendant 2024 et 2026, les entrées (distribuées ou externes) servent **uniquement à calculer les prédictions**. Concrètement, `fit` ne doit jamais voir une ligne de 2024 ou 2026 ni une ligne d'une station de test.

## Autorisé

- Tout le reste, y compris l'identifiant et les coordonnées des stations.
- Les sources externes publiques : réanalyses, satellite, Météo-France, etc.
- Écarter des données d'entraînement jugées peu fiables.

## Exception : sondes Kaggle (autorisation des enseignants, 15/12)

Les enseignants ont autorisé oralement, le 15/12 vers 11:00, à calibrer le modèle final à partir des scores publics de soumissions spécifiques (« sondes »). Autorisation rapportée par Bastien Moriconi et confirmée par Tiphain Collet ; inscription décidée par Antoine Cassé le 15/12. Une trace écrite des enseignants sera ajoutée ici si elle est obtenue.

Périmètre retenu par l'équipe :
- seulement des paramètres globaux, communs aux scores public et privé (par exemple un décalage global des prédictions, ou les poids de 2 ou 3 modèles) ; jamais de réglage station par station ;
- un paramètre par sonde, chaque sonde comptée dans le quota et notée dans `docs/SOUMISSIONS.md` ;
- méthode, scores et décisions tracés dans `experiments/calibration/` et déclarés dans le rapport ;
- `fit` ne voit toujours aucune donnée des stations ni des années de test : la calibration est un post-traitement de `predict`, aux constantes écrites en dur.

## Traçabilité obligatoire des données externes

Déclaration dans **`external_data.md`** (exigé par le kit), pour chaque source : nom, **URL exacte de chaque fichier**, **version exacte** (ou date de téléchargement si la source n'en a pas), **chemin relatif** du fichier dans `external_dir`. Les fichiers de données ne sont pas rendus : les organisateurs les téléchargent et les placent dans `external_dir`.

Exigences du kit sur le code :
- lire les fichiers externes **bruts, tels que téléchargés**, depuis `external_dir`, et faire tout le traitement dans `fit` et `predict` (compté dans les 6 h) ;
- **un booléen du constructeur par source externe**, comme une contribution originale ;
- fonctionner même si une source ne couvre pas certains jours des années de test.

## Garde-fous à mettre dans le code (recommandation de l'équipe)

- Une fonction de filtrage unique qui retire stations de test et années de test avant tout `fit`, et une assertion qui échoue si une telle ligne passe.
- Les statistiques de prétraitement (moyennes, écarts types, seuils d'aberrants) sont calculées dans `fit`, sur les seules données d'entraînement autorisées. Le kit l'exige : tout ce qui est appris (normalisation, imputation...) l'est dans `fit`, qui ne voit jamais les données de test.
- Point d'attention : les variables « décalées » (lags, moyennes glissantes) au 1er janvier 2024 ou 2026 ne doivent pas faire entrer de cible des années de test dans l'entraînement.

---
Antoine CASSE
