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
- Définit une classe **`Model`** avec deux méthodes **`fit(train_dir)`** et **`predict(test_dir)`**, en suivant le kit de code fourni sur Kaggle (`code_kit/` dans l'onglet Data). **`code_kit/README.md` donne l'interface et les dépendances requises : s'y conformer exactement.**
- **Les prédictions Kaggle doivent être reproductibles avec le code rendu.**
- **Chaque contribution originale est un paramètre booléen du constructeur.** Après le hackathon, les organisateurs relancent le code avec le script du kit, **sur les données complètes** : une fois tel quel, puis une fois avec chaque contribution désactivée.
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
