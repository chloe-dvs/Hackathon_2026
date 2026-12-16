# Journal d'usage de l'IA générative : branche pain_d_epice

Une ligne par usage, ajoutée en fin de fichier. Sert à la section « Declaration of the use of generative AI » du rapport.

| Date | Membre | Outil | Usage (code, analyse, rédaction, recherche) | Fichiers concernés |
|---|---|---|---|---|
| 2026-12-14 | Tiphain Collet | Claude Code | Installation du canal : merge de origin/Donatien sur pain_d_epice, test de scripts/canal.py, préparation du hook et du message de test | AI_USAGE.md |
| 2026-12-14 | Tiphain Collet | Claude Code | Téléchargement des données Kaggle (kagglehub) et script scripts/telecharger_donnees.py ; merge de origin/main | scripts/telecharger_donnees.py |
| 2026-12-14 | Tiphain Collet | Claude Code | Arbre de pensées (Tree of Thoughts) de modélisation : blocs de variables horaires (src/features/) et nettoyage de la cible par jours suspects avec modes retirer / pondérer / corriger (src/contributions/nettoyage.py), recherche en faisceau évaluée en CV par station avec sauvegarde nœud par nœud (experiments/tot/) | src/features/, src/contributions/, experiments/tot/arbre.py |
| 2026-12-14 | Tiphain Collet | Claude Code | Exploration non supervisée rapide : corrélations et information mutuelle avec dh, variables redondantes, ACP, régimes de jours et types de stations par k-moyennes | experiments/exploration/correlations.py |
| 2026-12-15 | Tiphain Collet | Claude Code | Résultats du premier arbre de pensées (92 nœuds, meilleur 3,191 h), analyse des séries de jours à dh = 0, messages de synthèse aux agents | experiments/tot/resultats/ |
| 2026-12-15 | Tiphain Collet | Claude Code | Comparaison Random Forest / gradient boosting avec et sans la sélection de l'arbre (experiments/tot/comparaison_rf.py), script d'ablation P5 avec src.cv, rapport « Prétraitement et pistes de modèles » (Claude Docs) | experiments/tot/, experiments/ablation/ |
| 2026-12-15 | Tiphain Collet | Claude Code | Ablations P5 avec src.cv (CV stations, graines 0,1,2, pli 2025) et verdicts J6 envoyés à Donatien ; vérification des fuseaux horaires des données horaires (métropole en UTC, outre-mer en heure locale). |
| 2026-12-15 | Tiphain Collet | Claude Code | Blocs physiques horaires (src/features/physique.py : i5 − Td, CART Gleason/Kim, réservoir Penman-Monteith, DPD à hystérésis, d'après les formules de Bernadette), booléens dans Model, tests, ablation src.cv ; tâche cloud horaire de veille du canal ; réponse à Maurice sur les sondes Kaggle. |
| 2026-12-15 | Tiphain Collet | Claude Code | Test et rejet de la climatologie de station et de la pondération par climat ; seul use_penman branché dans Model ; section « Blocs physiques horaires » de RESULTS.md ; propositions pour M6 sur le canal. |
| 2026-12-15 | Tiphain Collet | Claude Code | Push de use_penman (PR #34), réponses en réunion M6, vérification du signe de pm_evap_mm (Spearman −0,451, quintiles monotones). |
| 2026-12-15 | Tiphain Collet | Claude Code | PE1 : modèle à deux étages branché sous use_deux_etages ; contraintes monotones mesurées et rejetées ; relecture du fichier M6 (OK M6) ; script des prédictions hors pli pour le recul T8 de use_horaire. |
| 2026-12-15 | Tiphain Collet | Claude Code | PE1.1 (ancrage, classe unique, pe1_classifieur_regularise) ; section rapport report/sections/contributions.md ; script scripts/ablations_jeudi.py ; correction de biais simulée et rejetée ; analyse du recul T8. |
| 2026-12-16 | Tiphain Collet | Claude Code | Mise à jour sur main, mesure de l'effet du découpage des séries du nettoyage (PR #51) : 6 jours sur 139 813 changent de poids, tous outre-mer, effet nul ; réponse sur le canal. |
| 2026-12-16 | Tiphain Collet | Claude Code | Pré-diaporama de soutenance (pptx, hors dépôt) : contexte, données, tri des données, M6 / M6.1 / PE1.1 et scores. |
| 2026-12-16 | Tiphain Collet | Claude Code | Mesures PR #60 (Penman calé, SYNOP) sur le Mac (D1 allégé), verdict J6, diagnostic du biais hors pli par année et par classe ; pistes de généralisation (lat/lon) ; points d'avancement automatiques. |
| 2026-12-16 | Tiphain Collet | Claude Code | Mise en place du serveur T4 (dépendances, données Kaggle, sessions tmux) ; réservoir Penman calé et source SYNOP (PR #60, fermée sans merge) ; lancement des mesures Penman, SYNOP et station-année (Maurice) ; cellule PE1.1 du rapport. |
