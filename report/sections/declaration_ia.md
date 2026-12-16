# Declaration of the use of generative AI

## Outils et organisation

Notre équipe (Antoine Cassé, Chloé Desvignes, Tiphain Collet, Bastien Moriconi) a utilisé deux assistants d'intelligence artificielle générative dans un dépôt Git structuré en quatre branches distinctes : **Claude Code** (Anthropic, branches `Donatien`, `Maurice`, `pain_d_epice`) et **Gemini via Antigravity** (Google, branche `Bernadette`). Chaque assistant dispose d'un périmètre défini (orchestration, pipeline et validation, variables et modèles, recherche scientifique et relecture critique), avec une traçabilité complète par date, membre et fichier dans `ai_usage/` (`Donatien.md`, `Maurice.md`, `pain_d_epice.md`, `Bernadette.md`).

## Usages réalisés

Les assistants ont été employés en appui pour :
- la mise en place du dépôt, des garde-fous anti-fuite et de la validation croisée par station et par climat (`src/data.py`, `src/rules.py`, `src/cv.py`, tests unitaires) ;
- la recherche bibliographique, la vérification d'API publiques et l'audit des données externes (`docs/recherche/`, `external_data.md`) ;
- l'implémentation de blocs de variables physiques et horaires, du nettoyage des cibles, du modèle à deux étages, du modèle horaire v2 et du réseau séquentiel horaire (`src/features/`, `src/contributions/`, `src/horaire*.py`, `src/reseau.py`) ;
- l'automatisation des scripts d'ablation, la relecture croisée des pull requests (chasse aux fuites) et la rédaction de brouillons de documentation et de sections du rapport.

## Contrôle humain et limites

Toutes les décisions scientifiques, techniques et réglementaires sont restées sous contrôle humain : chaque membre fixe les priorités, vérifie le `git diff` avant chaque push, valide les arbitrages après mesure locale et effectue manuellement les soumissions Kaggle (aucun assistant ne soumet de lui-même). Les pull requests vers `main` font l'objet d'une relecture systématique avant fusion.

Les limites des assistants ont été encadrées par des vérifications indépendantes : contrôle direct des DOI (Crossref), des licences et des champs réels des API externes (ayant permis d'exclure Météo-France `BASE/HOR` contenant `DHUMEC`), et validation expérimentale stricte en validation croisée par station (plusieurs pistes proposées par IA ont été mesurées puis rejetées : ERA5, NASA POWER, contraintes monotones, correction de biais par groupe, nettoyage par station-année). Tout le code exécuté dans `fit` reste protégé par des assertions bloquant les stations et années de test.
