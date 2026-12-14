# Organisation et méthode de travail

Ce document est une **proposition d'organisation** de l'équipe. Il ne vient pas du sujet officiel, sauf quand une règle est citée.

## Validation locale (pour ne pas gaspiller les soumissions)

Le classement final porte sur 7 stations jamais vues, une par type climatique, avec un poids à peu près égal par climat. La validation locale doit imiter ça :

- **Découpage par station entière** (GroupKFold sur l'identifiant de station) parmi les 39 stations d'entraînement. Une station ne doit jamais être à la fois en entraînement et en validation.
- **MAE moyennée par type climatique**, puis moyenne entre climats, en plus de la MAE globale.
- Les années 2024 et 2026 ne sont **jamais** utilisées en validation (pas de cible disponible, et interdites pour le réglage).
- Les 4 stations d'outre-mer sont hors typologie : tester avec et sans elles à l'entraînement.
- Conserver un tableau des expériences dans `experiments/RESULTS.md` : date, membre, configuration (valeurs des booléens), MAE CV globale, MAE CV par climat, score public Kaggle si soumis.

## Contributions originales et ablation

- Au maximum **3 contributions originales**, chacune activée par **un booléen du constructeur de `Model`** (règle officielle).
- Par défaut, toutes les contributions retenues sont activées.
- Chaque nouvelle idée est d'abord mesurée en CV locale avec le booléen à `True` puis à `False`, avant toute soumission.
- Le jeudi 17/12 (6 soumissions), prévoir : version complète, puis une version par contribution désactivée.

## Gestion des soumissions Kaggle

- 3 par jour, 6 le jeudi. Annoncer à l'équipe avant de soumettre pour ne pas dépasser le quota.
- Ne pas sur-ajuster au score public : il ne porte que sur 7 stations, le classement final porte sur les 7 autres. Privilégier la CV locale.
- Ne choisir comme soumission finale qu'une soumission produite par le code qui sera rendu.

## Code

- Garder `fit` sous 6 h sur les conteneurs de calcul (GPU T4) ; mesurer et noter le temps de `fit`.
- Fixer les graines aléatoires pour que l'entraînement soit reproductible.
- Les chemins des données sont paramétrables, jamais écrits en dur sur la machine d'un membre.
- Les données (Kaggle, externes) ne sont pas versionnées dans git ; seules leurs sources sont documentées.

## Git

- Chaque membre gère lui-même ses commits et pushs. **L'assistant IA ne fait aucune opération git sans demande explicite.**
- Quatre branches de travail, une par membre : `Maurice`, `Bernadette`, `pain_d_epice`, `Donatien`. Chacun travaille et pousse uniquement sur la sienne.
- Personne ne pousse directement sur `main`. Les merges vers `main` sont faits par l'équipe, après accord.
- L'assistant IA d'un membre pousse uniquement sur la branche de ce membre, et seulement sur sa demande.
- **Vérification humaine avant tout push (règle d'équipe absolue)** : l'assistant montre le résumé des changements et le `git diff`, puis attend l'accord explicite de son membre. Le membre relit avant de dire oui.
- **Après chaque push sur sa branche, l'assistant IA ouvre une pull request vers `main`** (ou met à jour celle déjà ouverte pour cette branche), avec un résumé des changements et les résultats des tests. Il ne fait jamais le merge : l'équipe s'en charge.

## Usage de l'IA générative

Le rapport doit déclarer quels outils d'IA générative ont été utilisés et pourquoi (règle officielle). Chaque membre note ses usages dans `AI_USAGE.md` au fil de l'eau.

---
Antoine CASSE
