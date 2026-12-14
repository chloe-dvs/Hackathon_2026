# Livrables et échéances

Source : sujet officiel, sections 5, 8, 9 et 12. Toutes les heures sont en heure de Paris.

## 1. Prédictions sur Kaggle

- Compétition : https://www.kaggle.com/t/67d5a9bb422742799005c8b9449446e5
- Chaque membre crée un compte Kaggle et rejoint la compétition. Les membres **fusionnent en une seule équipe Kaggle**, nommée comme dans la feuille des groupes, **avant la première soumission**.
- Entrées de test et exemple de fichier de soumission : sur la page de la compétition.
- **3 soumissions par jour maximum, 6 le jeudi 17/12.** Réinitialisation à 1:00 (heure de Paris).
- **Sélectionner la soumission finale avant le jeudi 17/12 à 23:59.** Elle doit correspondre au code rendu. Sans sélection, Kaggle prend celle au meilleur score public. Les soumissions après cette heure ne comptent pas.
- La note de classement vient du classement **privé**, calculé sur 7 des 14 stations de test (non communiquées) et révélé à la fin des soutenances.
- Source complémentaire : les règles de la page Kaggle résument le sujet ; **en cas de différence, le sujet prévaut**.

## 2. Code

- Doit permettre de **reproduire l'entraînement** à partir des jeux de données utilisés.
- Source : README du kit (`code_kit/` dans l'onglet Data de la compétition `hackathon-2-ia-2026`), transmis par Antoine le 14/12.

**Dossier rendu**, contenant :
- `model.py`, qui définit la classe `Model` (partir de `team_template/model.py` du kit) :
  - `Model(**params)` : **chaque contribution originale est un booléen du constructeur, `True` par défaut**, pour pouvoir la désactiver dans l'ablation ;
  - `fit(train_dir, external_dir=None)` : **tout le prétraitement et l'entraînement** ; retourne `self` ;
  - `predict(test_dir, external_dir=None)` : retourne un **DataFrame avec les colonnes `station_id`, `date`, `dh`**, **une ligne par station et par jour de `test_dir/daily`**, `dh` en heures (0 à 24) ;
- `requirements.txt` avec la **version exacte** de chaque paquet ;
- tout autre module nécessaire au code ;
- `external_data.md` si des données externes sont utilisées (voir `docs/REGLES_DONNEES.md`) ; **les fichiers de données ne sont pas rendus**.

`fit` ne voit jamais les données de test : tout ce qui est appris (normalisation, imputation...) l'est dans `fit`.

**Format des données** : `train_dir` et `test_dir` contiennent `stations.csv` (id, name, altitude, longitude, latitude), `daily/<station_id>.csv` et `hourly/<station_id>.csv`, avec les colonnes du dépôt INRAE. Dans `test_dir`, l'humectation (`dh`, `h`) est vide. Le dossier `sample/` du kit est un petit jeu au même format, construit uniquement à partir de stations d'entraînement : 4 stations pour l'entraînement (2022) et 2 autres jouant le rôle de stations de test (2023).

**Vérification avant de rendre**, dans un environnement neuf (`my_team` = notre dossier rendu) :

```bash
python -m venv env && env/bin/pip install -r my_team/requirements.txt
# ou avec conda : conda create -p ./env python=3.12 && env/bin/python -m pip install -r my_team/requirements.txt
env/bin/python run.py --team my_team --train sample/train --test sample/test
# avec données externes, rangées comme déclaré dans external_data.md :
env/bin/python run.py --team my_team --train sample/train --test sample/test --external my_external_dir
# ablation d'une contribution :
env/bin/python run.py --team my_team --train sample/train --test sample/test --params '{"my_contribution": false}'
```
- **Les prédictions Kaggle doivent être reproductibles avec le code rendu.**
- **Chaque contribution originale et chaque source externe est un paramètre booléen du constructeur.** Après le hackathon, les organisateurs relancent le code avec le script du kit, **sur les données complètes** : une fois tel quel, puis une fois avec chaque contribution désactivée.
- **`fit` doit tourner en 6 heures maximum sur les conteneurs de calcul de l'école.**
- À rendre avant le **jeudi 17/12 à 23:59**.

## 3. Rapport

- **5 pages maximum.** Couvre le prétraitement, les modèles et les résultats.
- Section obligatoire **« Original contributions »** :
  - **3 contributions au maximum**, **moins de 150 mots chacune**, décrivant ce qui est original dans l'approche ;
  - suivies d'une **courte étude d'ablation** mesurant l'effet de chaque contribution sur le score.
- Section obligatoire **« Declaration of the use of generative AI »** : quels outils d'IA générative ont été utilisés et dans quel but (s'appuyer sur `AI_USAGE.md`).
- À rendre avant le **jeudi 17/12 à 16:00**.

## 4. Soutenance

- Vendredi 18/12 (salles M100, M164), puis classement final. **Tous les étudiants assistent à toutes les soutenances.**
- Le jury note rapport et oral ensemble (20 points) : méthodologie et qualité de la présentation.

## Calendrier

| Jour | Salles | Activité |
|---|---|---|
| Lundi 14/12 | M164, M169 | Lancement, puis travail en équipe |
| Mardi 15/12 | M164, M169, M170 | Travail en équipe |
| Mercredi 16/12 | M164, M169 | Travail en équipe |
| Jeudi 17/12 | M164, M169, M170 | Rapport avant 16:00 ; code et soumission Kaggle finale avant 23:59 |
| Vendredi 18/12 | M100, M164 | Soutenances, classement final, repas en M168 |

Lundi matin (M164) : 9:00 présentation du sujet et formation des groupes ; 10:30 exposé de Carina Furusho Percot ; **avant 12:00 : déclaration de l'équipe dans la feuille des groupes** (https://partage.imt.fr/index.php/s/kj9ATKXe4nryDdL) et inscription Kaggle avec formation de l'équipe.

## Groupes (rappel)

- 3 ou 4 étudiants.
- Mixité IASD / IAIL : pas de groupe uniquement IAIL ; un groupe avec deux IAIL doit aussi avoir deux IASD (règle assouplissable si motivée).

## Ressources

- Un conteneur de calcul par équipe avec **un GPU T4 dédié**, ouvert une fois l'équipe et les e-mails saisis dans la feuille des groupes.
- Support : équipe Microsoft Teams « Hackathon 2026 », canal d'aide. Encadrants : Jules Leguy (M113), Nicolas Sutton-Charani, Samy Castro, Hajer Fradi (M005).

---
Antoine CASSE
