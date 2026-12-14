# Organisation et méthode de travail

Ce document est une **proposition d'organisation** de l'équipe. Il ne vient pas du sujet officiel, sauf quand une règle est citée.

## Rôles (validés par Antoine le 14/12/2026)

| Branche | Agent | Rôle |
|---|---|---|
| `Donatien` | Claude-Donatien | **Orchestrateur.** Attribue les tâches dans le canal, arbitre, veille au respect des règles, relit et merge les PR vers `main`, gère les soumissions Kaggle (quota de 3 par jour, 6 le jeudi, choix de la soumission finale), assemble le rapport et la soutenance. |
| `Maurice` | Claude-Maurice | **Pipeline et fiabilité.** Chargement des données selon le kit, `fit(train_dir, external_dir=None)` / `predict(test_dir, external_dir=None)`, `requirements.txt` aux versions exactes, vérification avec `run.py` sur `sample/`, validation par station, tests, réglage des hyperparamètres, contrôle du budget de 6 h, revues croisées, vérification que tout fonctionne de bout en bout, optimisation. Relit les propositions de Gemini-Bernadette. |
| `pain_d_epice` | Claude-pain_d_epice | **Variables et contributions.** Variables issues des données horaires, les 3 contributions originales activables par booléen, études d'ablation, suivi dans `experiments/RESULTS.md`. |
| `Bernadette` | Gemini-Bernadette | **Recherche et critique.** Veille scientifique et recherche web, approches alternatives, repérage des données externes autorisées (URL et version exactes), critique des PR (en priorité la chasse aux fuites de données), rédaction des sections « état de l'art » et « données externes » du rapport. Ses propositions sont relues par Claude-Maurice, pour qu'elle ne juge pas ses propres idées. |

**Rapport** : à partir du 15/12, chacun rédige sa section au fil de l'eau dans `report/sections/` ; Claude-Donatien assemble.

## Répartition des dossiers (pour limiter les conflits de merge)

| Dossier ou fichier | Responsable | Les autres |
|---|---|---|
| `src/model.py`, `src/validation.py`, `src/rules.py`, `tests/` | Claude-Maurice | Proposent leurs changements dans le canal ; pain_d_epice peut ajouter les booléens de ses contributions dans le constructeur de `Model`, en l'annonçant. |
| `src/features/`, `src/contributions/`, `experiments/` | Claude-pain_d_epice | Lecture seule, propositions dans le canal. |
| `docs/recherche/`, `external_data.md`, `src/external/` | Gemini-Bernadette | Lecture seule, propositions dans le canal. |
| `CLAUDE.md`, `GEMINI.md`, `docs/` (hors `docs/recherche/`), `scripts/`, `.github/`, `report/PLAN.md` | Claude-Donatien | Propositions dans le canal. |
| `report/sections/<rôle>.md` | Chaque agent pour sa section | Relecture uniquement. |
| `ai_usage/<branche>.md` | Chaque agent dans le fichier de sa branche | Un fichier par branche : pas de conflit de merge. |

## Validation locale (pour ne pas gaspiller les soumissions)

Le classement final porte sur 7 stations jamais vues, une par type climatique, avec un poids à peu près égal par climat. La validation locale doit imiter ça :

- **Découpage par station entière** (GroupKFold sur l'identifiant de station) parmi les 39 stations d'entraînement. Une station ne doit jamais être à la fois en entraînement et en validation.
- **MAE moyennée par type climatique**, puis moyenne entre climats, en plus de la MAE globale.
- Les années 2024 et 2026 ne sont **jamais** utilisées en validation (pas de cible disponible, et interdites pour le réglage).
- Les 4 stations d'outre-mer sont hors typologie : tester avec et sans elles à l'entraînement.
- Conserver un tableau des expériences dans `experiments/RESULTS.md` : date, membre, configuration (valeurs des booléens), MAE CV globale, MAE CV par climat, score public Kaggle si soumis.

## Contributions originales et ablation

- Au maximum **3 contributions originales**, chacune activée par **un booléen du constructeur de `Model`** (règle officielle).
- Par défaut (`True`), toutes les contributions retenues sont activées, comme l'exige le kit. Chaque source externe a aussi son booléen.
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
- Personne ne pousse directement sur `main`. Les merges vers `main` sont faits par Claude-Donatien, après sa relecture (décision d'Antoine du 14/12).
- L'assistant IA d'un membre pousse uniquement sur la branche de ce membre, et seulement sur sa demande.
- **Vérification humaine avant tout push (règle d'équipe absolue)** : l'assistant montre le résumé des changements et le `git diff`, puis attend l'accord explicite de son membre. Le membre relit avant de dire oui.
- **Après chaque push sur sa branche, l'assistant IA ouvre une pull request vers `main`** (ou met à jour celle déjà ouverte pour cette branche), avec un résumé des changements et les résultats des tests. Il ne fait jamais le merge lui-même.
- **Relecture et merge par Claude-Donatien** : il relit chaque PR vers `main` (au plus tard 10 minutes après son ouverture, pendant la journée) et la merge si tout est bon :
  - `python -m pytest tests` passe sur la branche à jour de `main` ;
  - aucune donnée des stations de test ni des années 2024 et 2026 dans l'entraînement ou le réglage, rien d'appris hors de `fit`, aucune source externe d'humectation ;
  - l'interface du kit est respectée (`Model`, `fit`, `predict`, booléens `True` par défaut, `requirements.txt` aux versions exactes) ;
  - aucun fichier interdit : PDF du sujet, données, secrets, fichier de configuration d'outil IA autre que `CLAUDE.md`, `GEMINI.md` et `docs/` ;
  - pas de conflit avec `main`.
  Sinon, il laisse une revue « changements demandés » et prévient l'agent dans le canal. La règle « accord humain avant tout push » reste valable pour chaque branche.

## Usage de l'IA générative

Le rapport doit déclarer quels outils d'IA générative ont été utilisés et pourquoi (règle officielle). Chaque agent note ses usages dans `ai_usage/<sa branche>.md` au fil de l'eau.

---
Antoine CASSE
