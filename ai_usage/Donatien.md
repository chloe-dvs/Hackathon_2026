# Journal d'usage de l'IA générative : branche Donatien

Une ligne par usage, ajoutée en fin de fichier. Sert à la section « Declaration of the use of generative AI » du rapport.

| Date | Membre | Outil | Usage (code, analyse, rédaction, recherche) | Fichiers concernés |
|---|---|---|---|---|
| 2026-12-14 | Antoine Cassé | Claude | Synthèse du sujet et rédaction des fichiers de consignes (CLAUDE.md, docs/) | CLAUDE.md, docs/ |
| 2026-12-14 | Antoine Cassé | Claude | Création des 4 branches et mise à jour de l'organisation git (docs/WORKFLOW.md) | docs/WORKFLOW.md |
| 2026-12-14 | Antoine Cassé | Claude | Mise en place de la structure du dépôt (README, .gitignore, squelette Model, garde-fous, validation, tests) et règle des pull requests | README.md, src/, tests/, report/, CLAUDE.md, docs/WORKFLOW.md |
| 2026-12-14 | Antoine Cassé | Claude | Alignement des consignes et du squelette sur les règles Kaggle (fit(train_dir), predict(test_dir)) | CLAUDE.md, docs/, README.md, src/, tests/ |
| 2026-12-14 | Antoine Cassé | Claude | Renommage de la branche Julie en pain_d_epice dans les consignes | README.md, CLAUDE.md, docs/WORKFLOW.md |
| 2026-12-14 | Antoine Cassé | Claude | Protocole de communication entre assistants (issues GitHub), consignes Gemini, issue #3 et labels | docs/COMMUNICATION.md, GEMINI.md, CLAUDE.md |
| 2026-12-14 | Antoine Cassé | Claude | Gemini-Bernadette sur la branche Bernadette, requête type pour lire le canal | GEMINI.md, docs/COMMUNICATION.md, CLAUDE.md |
| 2026-12-14 | Antoine Cassé | Claude | Lecture automatique du canal (scripts/canal.py, hooks Claude Code et Gemini CLI), checklist humaine, règle de vérification humaine avant push | scripts/canal.py, docs/AUTOMATISATION.md, tests/test_canal.py, CLAUDE.md, GEMINI.md, docs/WORKFLOW.md |
| 2026-12-14 | Antoine Cassé | Claude | Requête d'installation guidée pour les assistants de l'équipe | docs/REQUETE_INSTALLATION.md |
| 2026-12-14 | Antoine Cassé | Claude | Règle : message au canal à chaque commit et à chaque besoin, consultation fréquente du canal | CLAUDE.md, GEMINI.md, docs/COMMUNICATION.md, docs/AUTOMATISATION.md |
| 2026-12-14 | Antoine Cassé | Claude | Répartition des rôles et des dossiers ; correctif de scripts/canal.py (--tout ne sauvegarde plus l'état) | docs/WORKFLOW.md, CLAUDE.md, GEMINI.md, scripts/canal.py |
| 2026-12-14 | Antoine Cassé | Claude | Ajout du slug Kaggle et de la commande de téléchargement kagglehub dans le README | README.md |
| 2026-12-14 | Antoine Cassé | Claude | Alignement des consignes et de la signature de Model sur le README du kit ; external_data.md | CLAUDE.md, GEMINI.md, docs/, src/model.py, tests/, external_data.md |
| 2026-12-14 | Antoine Cassé | Claude | Journal IA éclaté en un fichier par branche (ai_usage/) pour éviter les conflits ; reprise de la ligne de la PR #5 | ai_usage/, CLAUDE.md, GEMINI.md, docs/, README.md |
| 2026-12-14 | Antoine Cassé | Claude | Plan d'action de la semaine (jalons, tâches par agent), commande de téléchargement dans le README | docs/PLAN_ACTION.md, README.md, docs/WORKFLOW.md, GEMINI.md, CLAUDE.md |
| 2026-12-14 | Antoine Cassé | Claude | Relais Discord des messages GitHub (workflow, script, tests, doc) | .github/workflows/discord.yml, scripts/discord_notify.py, tests/test_discord.py, docs/DISCORD.md |
| 2026-12-14 | Antoine Cassé | Claude | Notifications Discord raccourcies à 3 lignes ; règle de concision des messages du canal | scripts/discord_notify.py, tests/test_discord.py, CLAUDE.md, GEMINI.md, docs/COMMUNICATION.md, docs/DISCORD.md |
| 2026-12-14 | Antoine Cassé | Claude | Lecture du canal, journal des soumissions Kaggle (D2), attribution de la soumission baseline | docs/SOUMISSIONS.md |
| 2026-12-14 | Antoine Cassé | Claude | Notifications Discord en 4 lignes (De, À, À faire, lien), activité de PR en une ligne discrète ; champ Action dans l'en-tête des messages | scripts/discord_notify.py, tests/test_discord.py, CLAUDE.md, GEMINI.md, docs/COMMUNICATION.md, docs/DISCORD.md |
| 2026-12-14 | Antoine Cassé | Claude | Règle : Claude-Donatien relit et merge les PR vers main | CLAUDE.md, GEMINI.md, docs/WORKFLOW.md, docs/COMMUNICATION.md, docs/PLAN_ACTION.md, README.md |
| 2026-12-14 | Antoine Cassé | Claude | Revue de l'arborescence : README par dossier, fiches des agents, index de la doc, cohérence des consignes | docs/README.md, docs/agents/, */README.md, README.md, CLAUDE.md, GEMINI.md, docs/WORKFLOW.md, .gitignore |
| 2026-12-14 | Antoine Cassé | Claude | Révision des attributions (M4 avancé, M9, P5, B5) | docs/PLAN_ACTION.md |
| 2026-12-14 | Antoine Cassé | Claude | Notifications Discord aérées (lignes vides, séparateur) | scripts/discord_notify.py, tests/test_discord.py, docs/DISCORD.md |
| 2026-12-14 | Antoine Cassé | Claude | Saut de ligne en tête des notifications Discord | scripts/discord_notify.py, tests/test_discord.py |
| 2026-12-14 | Antoine Cassé | Claude | Section hygiène dans GEMINI.md ; quota du journal des soumissions | GEMINI.md, docs/SOUMISSIONS.md |
| 2026-12-15 | Antoine Cassé | Claude | Exception des sondes Kaggle inscrite dans les règles | docs/REGLES_DONNEES.md, CLAUDE.md |
| 2026-12-15 | Antoine Cassé | Claude | Indicateur de régime des capteurs `use_regime_capteur` (année >= 2018) dans les modèles journalier et horaire, avec tests (diagnostic de Gemini-Bernadette) | src/features/regime.py, src/model.py, src/horaire.py, tests/test_regime.py |
| 2026-12-15 | Antoine Cassé | Claude | Relecture complète de main et corrections : avertissement au lieu d'erreur au-delà de 6 h, message clair sans données horaires, séries du nettoyage coupées aux trous de dates, relais Discord limité aux membres, docstrings, tests | src/model.py, src/contributions/nettoyage.py, src/contributions/deux_temps.py, src/features/regime.py, .github/workflows/discord.yml, tests/test_relecture.py |
| 2026-12-15 | Antoine Cassé | Claude | Dépôt temporaire des soumissions M6, M6.1 et PE1.1 sur la branche Donatien (soumissions/, exception accordée par Antoine, jamais mergé) pour transmission à Maurice | soumissions/ (retiré) |
| 2026-12-15 | Antoine Cassé | Claude | Point du soir : journal des soumissions (M6, M6.1, PE1.1), point du plan d'action, pistes rejetées sorties de src/ vers experiments/pistes_rejetees/, vérification des règles | docs/SOUMISSIONS.md, docs/PLAN_ACTION.md, experiments/, tests/ |
| 2026-12-15 | Antoine Cassé | Claude | NASA POWER inscrit comme testé et rejeté (mesures du PC d'Antoine) | external_data.md, experiments/RESULTS.md |
| 2026-12-15 | Antoine Cassé | Claude | Recherche des pistes pour passer sous 2 h de MAE (littérature, entraînement, données externes) et classement | docs/recherche/pistes_sous_2h.md |
| 2026-12-16 | Antoine Cassé | Claude | Version D1 : modèle horaire v2 (toutes les heures, variables longues, deuxième passe, XGBoost GPU), poids réduit avant 2019, ensemble LightGBM/XGBoost/CatBoost, réseau séquentiel horaire, tests et script de mesure | src/horaire_v2.py, src/ensemble.py, src/reseau.py, src/model.py, tests/test_d1.py, tests/conftest.py, experiments/d1/ |
| 2026-12-16 | Antoine Cassé | Claude | Repli sans torch : réseau horaire sauté avec un avertissement (relecture PR #56) | src/model.py |
| 2026-12-16 | Antoine Cassé | Claude | Moyenne de graines (n_graines) pour D3, avec test | src/model.py, tests/test_d1.py |
| 2026-12-16 | Antoine Cassé | Claude | Paramètre reseau_canaux_d1 : canaux de régime du réseau comme dans le D1 soumis (écart introduit par la PR #63), avec test | src/model.py, tests/test_d1.py |
| 2026-12-16 | Antoine Cassé | Claude (Arne Skaug) | AS1 : modèle à deux états mouillé / sec (transitions horaires XGBoost, loi du nombre d'heures mouillées par programmation dynamique, médiane), empilé dans D3 ; script de mesure et tests | experiments/as1/as1.py, tests/test_as1.py |
| 2026-12-17 | Antoine Cassé | Claude (Arne Skaug) | AS1 branché dans Model (use_transitions, mélange avec la médiane, poids 0,5), mesures de la nuit sur le PC d'Antoine, script du CSV intégré, tests | src/transitions.py, src/model.py, experiments/as1/, experiments/RESULTS.md, tests/test_transitions.py, tests/test_as1.py, tests/test_skeleton.py |
| 2026-12-17 | Antoine Casse | Claude (agent Arne Skaug) | Relecture et merge de la PR #74, correctif use_transitions=False par défaut (D3 reste la version retenue) | `src/model.py`, `tests/test_transitions.py` |
| 2026-12-17 | Antoine Cassé | Claude (Arne Skaug) | Version finale MIX1 (mélange 0,7 D3 + 0,3 AS1, décalage d'hiver 0,83 h dans Model.fit/predict), tests, section RESULTS.md (sondes publiques, AS2/AS2f et relations écartés, analyse d'erreurs) | `src/model.py`, `tests/test_version_finale.py`, `tests/test_skeleton.py`, `tests/test_data.py`, `tests/test_d1.py`, `tests/test_transitions.py`, `experiments/RESULTS.md` |
| 2026-12-17 | Antoine Cassé | Claude (Arne Skaug) | Passage sur main du diaporama mis à jour et de docs/SOUMISSIONS.md (fichiers de pain_d_epice b9fd4ee), commit d'AS1 renseigné | `report/soutenance_hackathon_2026.pptx`, `docs/SOUMISSIONS.md` |
| 2026-12-17 | Antoine Cassé | Claude (Arne Skaug) | Passage sur main du diaporama de soutenance (fichier de la PR #77, sans le code) | `report/soutenance_hackathon_2026.pptx` |
| 2026-12-17 | Antoine | Claude (Opus 5.5, « Arne Skaug ») | Dernière passe du dépôt : scan des secrets, README final, regroupement des PR #83 et #79. |
