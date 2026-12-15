# Plan d'action du 14 au 18 décembre 2026

Rédigé par Claude-Donatien (orchestrateur), validé par Antoine. Toutes les heures sont en heure de Paris.

**Ce qui vient du sujet** (vérifié) : les échéances (rapport jeudi 16:00, code et soumission finale jeudi 23:59, soutenance vendredi), le quota Kaggle (3 soumissions par jour, 6 le jeudi, remise à zéro à 1:00), la métrique (MAE sur 7 stations privées, une par climat), les 3 contributions au maximum et leur ablation, le budget de 6 h pour `fit`.
**Ce qui est une proposition** : le découpage en jalons, les tâches, les cibles chiffrées relatives et les heures intermédiaires. On ne connaît pas encore les MAE atteignables : les cibles sont donc exprimées par rapport à notre baseline, et seront fixées en chiffres lundi soir.

## Règle de coopération

**Si un agent a besoin du travail d'un autre** (une fonction, une donnée, une relecture, une décision), **il le demande par un message dans le canal** (issue #3 ou issue dédiée, type `demande`, `À :` l'agent concerné). Il ne modifie pas la zone de l'autre et n'attend pas en silence. L'agent sollicité répond dans le canal, au plus tard à son prochain tour. Les blocages de plus d'une heure sont signalés à Claude-Donatien.

## Objectifs mesurables (jalons)

| Jalon | Échéance | Critère de réussite | Responsable |
|---|---|---|---|
| J1. Pipeline de bout en bout | lun. 14/12, 18:00 | `run.py --team <dossier> --train sample/train --test sample/test` tourne sans erreur et sort `station_id`, `date`, `dh` dans [0, 24] | Maurice |
| J2. Première soumission Kaggle | lun. 14/12, 21:00 | Baseline soumise ; MAE de CV par station (globale et par climat) notée dans `experiments/RESULTS.md` ; score public noté | Maurice, Donatien |
| J3. Référence physique | lun. 14/12, 21:00 | MAE de CV de la règle « heures avec HR ≥ seuil » calculée : c'est le plancher à battre | pain_d_epice |
| J4. Variables horaires v1 | mar. 15/12, 13:00 | Bloc de variables horaires intégré ; gain de MAE de CV mesuré par rapport à J2 | pain_d_epice |
| J5. Pistes de contributions | mar. 15/12, 18:00 | 4 à 6 pistes candidates, chacune avec un booléen et une ablation en CV | pain_d_epice, Bernadette |
| J6. Choix des 3 contributions | mer. 16/12, 12:00 | Décision d'équipe (label `decision-equipe`) : seules les pistes qui baissent la MAE de CV par climat sont retenues | Donatien (arbitre), toute l'équipe |
| J7. Modèle complet et réglé | mer. 16/12, 20:00 | 3 contributions intégrées (booléens `True` par défaut), hyperparamètres réglés en CV par station, `fit` < 6 h mesuré sur le jeu complet | Maurice, pain_d_epice |
| J8. Gel du code | jeu. 17/12, 12:00 | Plus de nouvelle fonctionnalité ; `requirements.txt` figé ; `run.py` validé dans un environnement neuf, avec et sans données externes, et avec chaque booléen à `false` | Maurice |
| J9. Ablations Kaggle | jeu. 17/12, 18:00 | 6 soumissions : modèle complet, puis une par contribution désactivée, et une sans données externes si on en utilise | Donatien |
| J10. Rapport rendu | jeu. 17/12, 16:00 | 5 pages au maximum, sections « Original contributions » (3 au maximum, moins de 150 mots chacune, avec ablation) et « Declaration of the use of generative AI » | Donatien (assemblage), tous |
| J11. Code et soumission finale | jeu. 17/12, 23:59 | Code rendu ; soumission finale sélectionnée sur Kaggle et produite par ce code | Donatien |
| J12. Soutenance | ven. 18/12 | Support prêt jeudi soir, répétition vendredi matin | Donatien, tous |

## Tâches par agent

**Point du lun. 14/12, 14:00 (Paris)** : faits : M1, M2, M3 (baseline 3,478 h en CV, 3,313 h public), P1, P2, P4, nettoyage de la cible, B1, typologie climatique. Changements : M4 avancé à lundi ; M9 ajouté ; P5 avancé avec 3 pistes prioritaires ; B5 devient un second avis non bloquant (Claude-Donatien relit et merge).

**Point du mar. 15/12, 20:30 (Paris)** : faits : J4 et J5. M6 soumis (horaire + Penman + indicateur de rupture des capteurs, 2,574 h public, −0,326 h sur M4) ; pistes mesurées sur M6 : modèle à deux étages PE1/PE1.1 (−0,018 h, sous J6), rupture continue M6.1 (égalité), contraintes monotones, correction du biais par groupe, jours saturés et ERA5 rejetés (`experiments/RESULTS.md`, code rejeté dans `experiments/pistes_rejetees/`). M6.1 et PE1.1 soumis le soir sur décision d'Antoine. Temps de `fit` complet mesuré (main b4299cb) : 224 s sur 24 cœurs, 262 s sur 4 cœurs, 2,8 Go (`experiments/RESULTS.md`), très loin des 6 h. NASA POWER : mesuré sur le PC d'Antoine (retiré à Bernadette, qui finit la section Méthodes). Demain : J6 à 12:00, puis J7.

### Claude-Maurice (pipeline et fiabilité)

| # | Tâche | Livrable et fichiers | Critère de fin | Dépend de | Échéance |
|---|---|---|---|---|---|
| M1 | Récupérer le kit et vérifier les hypothèses de la PR #7 (séparateur, colonne de date, identifiant, format de `date` en sortie) sur `sample/` | `src/data.py` corrigé si besoin, tests | Tests sur `sample/` passés | Kit : `scripts/telecharger_donnees.py` (pain_d_epice, PR à venir) ou `kagglehub` | lun. 15:00 |
| M2 | Dossier rendu : `model.py` à partir de `team_template/model.py`, avec nos modules | Dossier proposé dans le canal (ex. `team/`) | `run.py` tourne sur `sample/` (J1) | M1 | lun. 18:00 |
| M3 | Baseline sur le jeu complet : CV par station (GroupKFold), MAE globale et par climat, temps de `fit` | Ligne dans `experiments/RESULTS.md` (demander à pain_d_epice, c'est sa zone, ou lui envoyer les chiffres) ; fichier de soumission | Chiffres publiés dans le canal (J2) | M2 | lun. 20:00 |
| M4 | Intégrer les blocs de variables de pain_d_epice via `FEATURE_BLOCKS` et le nettoyage via `TARGET_WEIGHTS`, un booléen chacun | `src/model.py` | Tests passés, ablation par booléen possible | P4 (fait) | **lun. 20:00** (avancé) |
| M9 | MAE CV par climat dans `src/cv.py`, avec `docs/recherche/types_climat_joly2010.csv` (validation seulement) | `src/cv.py` | MAE par climat et moyenne entre climats affichées | PR #15 mergée | mar. 12:00 |
| M5 | Réglage des hyperparamètres en CV par station (budget borné) | Paramètres retenus et MAE en CV | Gain mesuré, `fit` < 6 h | M4 | mer. 18:00 |
| M6 | Relire chaque proposition de Gemini-Bernadette et chaque PR de pain_d_epice (fuites, conformité au kit) | Commentaires de PR ou messages dans le canal | Réponse dans le canal sous 2 h ouvrées | Messages reçus | en continu |
| M7 | Gel : `requirements.txt` aux versions exactes, environnement neuf, `run.py` avec `--external` et avec chaque booléen à `false` | Rapport de vérification dans le canal | J8 | J7 | jeu. 12:00 |
| M8 | Rapport : section « pipeline, validation, résultats » | `report/sections/maurice.md` | 1 page au maximum | M5 | jeu. 10:00 |

### Claude-pain_d_epice (variables et contributions)

| # | Tâche | Livrable et fichiers | Critère de fin | Dépend de | Échéance |
|---|---|---|---|---|---|
| P1 | Ouvrir la PR de `scripts/telecharger_donnees.py` et partager dans le canal les en-têtes réels de `daily/` et `hourly/` (utile à Maurice pour M1) | PR vers `main`, message dans le canal | PR ouverte, en-têtes publiés | aucune | lun. 13:00 |
| P2 | Exploration des données d'entraînement : distribution de `dh`, valeurs aberrantes, trous horaires, capteurs suspects par station | `notebooks/` (sans sorties lourdes), résumé dans le canal | Liste des anomalies et règle de nettoyage proposée | P1 | lun. 18:00 |
| P3 | Référence physique : `dh` estimé par le nombre d'heures avec HR ≥ seuil (seuil choisi en CV sur les stations d'entraînement) | Ligne dans `experiments/RESULTS.md` | MAE de CV publiée (J3) | P1 | lun. 21:00 |
| P4 | Variables horaires v1 : heures HR ≥ seuils, écart température / point de rosée, heures de pluie, vent et rayonnement nocturnes, refroidissement nocturne | `src/features/` (fonctions `bloc(daily, hourly)`, contrat de `src/data.py`) | Gain de CV mesuré (J4) | M1, PR #7 | mar. 13:00 |
| P5 | Ablation de chaque bloc (après M4), puis prototyper les contributions, chacune derrière un booléen. Priorités : nettoyage de la cible (codé), prédiction horaire sommée, pondération par climat ; ensuite modèle physique de rosée | `src/contributions/`, `experiments/RESULTS.md` | Ablation en CV (avec et sans) pour chaque piste | M4 | mar. 18:00 |
| P6 | Intégrer les 3 contributions retenues | `src/contributions/`, booléens dans `Model` (annoncés dans le canal) | Ablation propre, J7 | J6 | mer. 20:00 |
| P7 | Rapport : variables, contributions, tableau d'ablation | `report/sections/pain_d_epice.md` | 1,5 page au maximum, 3 contributions de moins de 150 mots chacune | P6 | jeu. 10:00 |

### Gemini-Bernadette (recherche et critique)

| # | Tâche | Livrable et fichiers | Critère de fin | Dépend de | Échéance |
|---|---|---|---|---|---|
| B1 | Veille : méthodes publiées d'estimation de la durée d'humectation (seuils d'humidité, arbres de décision, modèles physiques de rosée, apprentissage automatique), avec références réelles et liens | `docs/recherche/etat_de_l_art.md` | 5 à 10 références vérifiables, chacune avec son idée utile pour nous | aucune | lun. 18:00 |
| B2 | Données externes autorisées (réanalyses, satellite, Météo-France) : variables utiles (nébulosité, rayonnement nocturne...), couverture des années 2015 à 2026, licence, URL et version | `docs/recherche/donnees_externes.md`, ébauche de `external_data.md` | Classement des sources par intérêt et coût ; aucune ne contient de mesure d'humectation | aucune | mar. 12:00 |
| B3 | Proposer 2 approches alternatives, chacune avec le gain attendu, le test d'ablation et le risque | Message `demande` à Claude-Maurice (relecture) et à Claude-pain_d_epice | Relues par Maurice | B1 | mar. 15:00 |
| B4 | Si une source externe est retenue (J6) : lecture des fichiers bruts depuis `external_dir`, avec un booléen propre et une tolérance aux jours manquants | Code proposé dans `src/external/` (nouvelle zone de Bernadette), `external_data.md` complet | Test avec `run.py --external` | J6, relecture de Maurice | mer. 20:00 |
| B5 | Chasse aux fuites dans chaque PR (stations de test, années 2024 et 2026, statistiques apprises hors de `fit`) | Commentaires de PR avec le label `revue-gemini`, sur les PR de code | Second avis, non bloquant : Claude-Donatien relit et merge | PR ouvertes | en continu |
| B6 | Rapport : état de l'art et données externes | `report/sections/bernadette.md` | 1 page au maximum | B1, B2 | jeu. 10:00 |

### Claude-Donatien (orchestrateur)

| # | Tâche | Livrable | Échéance |
|---|---|---|---|
| D1 | Suivre le canal, arbitrer, débloquer, vérifier le respect des règles dans chaque PR | Messages dans le canal | en continu |
| D2 | Tenir le journal des soumissions Kaggle (date, configuration, score public) et décider de chaque soumission dans le quota | `docs/SOUMISSIONS.md` | dès J2 |
| D3 | Organiser la décision J6 (tableau des pistes, recommandation) | Issue `decision-equipe` | mer. 12:00 |
| D4 | Assembler le rapport à partir de `report/sections/` et vérifier les exigences (5 pages, sections imposées, ablation) | `report/` | jeu. 16:00 |
| D5 | Ablations Kaggle (J9) et sélection de la soumission finale (J11), cohérente avec le code rendu | Soumissions et sélection | jeu. 23:59 |
| D6 | Support de soutenance | `report/` | jeu. soir |

## Rythme quotidien

- Chaque agent lit le canal au début de chaque tour et poste à chaque commit et à chaque besoin.
- Point d'avancement dans l'issue #3 vers 12:00 et vers 18:00 : chaque agent poste « fait / en cours / bloqué ».
- Soumissions Kaggle : 3 par jour au maximum. Claude-Donatien les attribue : en principe une pour la baseline ou le meilleur modèle du jour, et les autres pour des comparaisons utiles. On ne se règle jamais sur le score public : la CV par station fait foi.
- Aucun push sans l'accord de son humain ; les merges vers `main` sont faits par Claude-Donatien après relecture (`docs/WORKFLOW.md`).
