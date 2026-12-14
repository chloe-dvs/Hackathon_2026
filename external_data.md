# Données externes (external_data.md)

Fichier exigé par le kit Kaggle si le modèle utilise des données externes. Il est rendu avec le code ; les fichiers de données eux-mêmes ne sont **pas** rendus : les organisateurs les téléchargent et les placent dans `external_dir` comme déclaré ici.

Règles (kit et sujet) :
- source publique, **sans aucune mesure d'humectation foliaire**, quel que soit le réseau ;
- aucune donnée des stations de test ni des années de test 2024 et 2026 pour entraîner ou régler ;
- le code lit les fichiers **bruts, tels que téléchargés**, depuis `external_dir`, et fait tout le traitement dans `fit` et `predict` (compté dans les 6 h) ;
- **chaque source est contrôlée par un booléen du constructeur de `Model`** (désactivable pour l'ablation) ;
- le code doit fonctionner même si une source ne couvre pas certains jours des années de test.

Pour chaque source :

## <Nom de la source>

- Paramètre du constructeur : `use_<source>` (booléen)
- Version : <numéro de version, ou date de téléchargement si la source n'en a pas>

| Fichier (chemin relatif dans `external_dir`) | URL exacte de téléchargement |
|---|---|
| `<source>/<fichier>` | `<url>` |
