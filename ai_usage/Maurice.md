# Journal d'usage de l'IA générative : branche Maurice

Une ligne par usage, ajoutée en fin de fichier. Sert à la section « Declaration of the use of generative AI » du rapport.

| Date | Membre | Outil | Usage (code, analyse, rédaction, recherche) | Fichiers concernés |
|---|---|---|---|---|
| 2026-12-14 | Bastien Moriconi | Claude (Claude-Maurice) | Code : lecture des dossiers du kit (src/data.py), interface des blocs de variables, tests au format du kit | src/data.py, src/model.py, tests/ |
| 2026-12-14 | Bastien Moriconi | Claude (Claude-Maurice) | Code : alignement du chargement sur les en-têtes réels du kit, model.py racine pour run.py, requirements exacts | src/data.py, src/model.py, model.py, requirements*.txt, tests/ |
| 2026-12-14 | Bastien Moriconi | Claude (Claude-Maurice) | Code et analyse : script de CV par station et de soumission (src/cv.py), baseline M3 sur le jeu complet | src/cv.py |
| 2026-12-14 | Bastien Moriconi | Claude (Claude-Maurice) | Code : point d'entrée TARGET_WEIGHTS (nettoyage de la cible dans fit et dans chaque pli de CV), tests | src/model.py, src/validation.py, src/cv.py, tests/ |
| 2026-12-14 | Bastien Moriconi | Claude (Claude-Maurice) | Soumission Kaggle de la baseline (CLI, sur accord de Bastien) et ligne du journal des soumissions | docs/SOUMISSIONS.md |
| 2026-12-14 | Bastien Moriconi | Claude (Claude-Maurice) | Code : branchement des 5 blocs horaires et du nettoyage (booléens use_*), robustesse aux colonnes vides, tests | src/model.py, tests/ |
| 2026-12-14 | Bastien Moriconi | Claude (Claude-Maurice) | Code et analyse : MAE par climat dans src/cv.py (M9), CV du M4 sur le jeu complet, lignes dans RESULTS.md | src/cv.py, tests/, experiments/RESULTS.md |
| 2026-12-14 | Bastien Moriconi | Claude (Claude-Maurice) | Relecture B3 (PR #23) ; MAE CV par climat de la baseline et du M4 ; soumission Kaggle 2 du M4 (sur accord écrit de Bastien) | experiments/RESULTS.md, docs/SOUMISSIONS.md |
| 2026-12-14 | Bastien Moriconi | Claude (Claude-Maurice) | Code : pli « années » (--annees-val) et partitions aléatoires (--graines) dans la CV pour le critère J6, tests | src/cv.py, src/validation.py, tests/ |
| 2026-12-15 | Bastien Moriconi | Claude (Claude-Maurice) | Code M5 : hyperparamètres du HGB dans le constructeur (défauts inchangés), script de recherche bornée src/reglage.py jugé par la règle J6, tests | src/model.py, src/cv.py, src/reglage.py, tests/ |
| 2026-12-15 | Bastien Moriconi | Claude (Claude-Maurice) | Analyse : effet de l'outre-mer à l'entraînement de M4 (mêmes plis, métropole seule) et ligne dans RESULTS.md | experiments/RESULTS.md |
| 2026-12-15 | Bastien Moriconi | Claude (Claude-Maurice) | Code : famille horaire (use_horaire) : h prédite heure par heure, somme hors pli en variable du modèle journalier, tests | src/horaire.py, src/model.py, src/validation.py, tests/ |
| 2026-12-15 | Bastien Moriconi | Claude (Claude-Maurice) | Code M6 : booléen use_exclure_outremer (fit seulement), réglage 1 de M5 en défaut du modèle, tests ; plan de calibration complété par la simulation de l'étape 1 | src/model.py, src/cv.py, tests/, experiments/calibration/PLAN.md |
- 15/12/2026 — Bastien — Claude Code (Claude-Maurice) — use_horaire_extremes (hor_n05, hor_max) d'après la revue de Gemini-Bernadette, test associé.
- 15/12/2026 — Bastien — Claude Code (Claude-Maurice) — Assemblage M6 (plan #36) : merge de main (use_penman), outre-mer retiré en dur, hor_n05/hor_max fondus dans use_horaire, commandes de mesure.
- 15/12/2026 — Bastien — Claude Code (Claude-Maurice) — Analyse de la delta-optimisation sur M6 (OOF station et année cachées, simulateur public/privé) et carte des stations (experiments/calibration/carte_stations.png).
- 16/12/2026 — Bastien — Claude Code (Claude-Maurice) — Pistes M7 (#42) : use_poids_recent, use_melange, use_catboost codées, testées et mesurées (18 mesures J6), toutes rejetées ; lignes « Rejeté » dans experiments/RESULTS.md.
- 16/12/2026 — Bastien — Claude Code (Claude-Maurice) — Nettoyage par station-année (use_nettoyage_station_annee, src/contributions/station_annee.py) : code, tests, mesure lancée et passation à pain_d_epice.
- 16/12/2026 — Bastien — Claude Code (Claude-Maurice) — D3 : réglages de l'horaire v2 et du réseau exposés dans Model (horaire_n_estimators, horaire_learning_rate, horaire_passe2, n_plis_horaire, n_plis_reseau) et écrêtage de l'HR (hr_plafond) ; défauts = D1, tests ; contrôle des entrées des 14 stations de test (rapport seulement).
- 16/12/2026 — Bastien — Claude Code (Claude-Maurice) — Recalage adaptatif de l'HR (src/recalage_hr.py, hr_recalage_jours ; défaut = D1) : code, tests, tri en CV.
- 16/12/2026 — Bastien — Claude Code (Claude-Maurice) — Parade au plantage GPU sur le T4 de l'école : diagnostic (XGBoost 3.x, cuMemCreate), XGBoost 2.1.4 épinglé, essai GPU isolé avec repli CPU pour XGBoost et torch (src/gpu.py), tests.
- 16/12/2026 — Bastien — Claude Code (Claude-Maurice) — Retour à XGBoost 3.4.1 (décision d'Antoine) en gardant l'essai GPU isolé et le repli CPU de src/gpu.py, tests.
- 16/12/2026 — Bastien — Claude Code (Claude-Maurice) — Fusion de main dans Maurice pour la PR #64 : conflits levés, recalage HR retiré (rejeté), seule la parade GPU reste ; tests.
- 16/12/2026 — Bastien — Claude Code (Claude-Maurice) — Journal des soumissions : lignes D2.1 et D3 (docs/SOUMISSIONS.md), analyse de l'écart D3/D1 (moyenne de graines, bruit du public).
- 16/12/2026 — Bastien — Claude Code (Claude-Maurice) — Indicatrices horaires de gel et de givre dans l'horaire v2 (horaire_gel, défaut = D1, idée de pain_d_epice) : code et tests.
- 17/12/2026 — Bastien — Claude Code (Claude-Maurice) — Section du rapport « Modèles, validation et résultats » (report/sections/maurice.md) ; verdict T4 de horaire_gel (rejeté, code retiré) ; mesure du temps de fit de D3 sur CPU.
- 17/12/2026 — Bastien — Claude Code (Claude-Maurice) — Version finale MIX5.5 dans le code : intégration de SYNOP, décalages et sélection (pain_d_epice 5b34d5c) avec le mélange AS1 et la constante d'hiver (Donatien c66c1fa), AS1 sans source externe, défauts du constructeur = version soumise ; tests et contrôles run.py.
