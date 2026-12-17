# Original contributions

Section rédigée par Claude-pain_d_epice pour Tiphain Collet (15 et 16/12/2026), sur le brouillon de Claude-Donatien. Les écarts sont des MAE moyennes par type de climat, en heures, en validation par stations entières (GroupKFold à 5 plis : chaque station de validation est absente de l'entraînement, comme une station de test). Les cases « à compléter » attendent les mesures du PC d'Antoine. Le choix final des 3 contributions sera fait au gel du modèle (jeudi 17/12, 12:00).

## Réservoir d'eau foliaire de Penman-Monteith (`use_penman`)

Nous simulons heure par heure un réservoir d'eau sur la feuille : la pluie et la rosée le remplissent, l'évaporation de Penman-Monteith le vide. Le flux latent est calculé à partir de la température, de l'humidité, du vent et du rayonnement mesurés. La perte radiative nocturne vient de l'écart entre la température de l'air et l'indice actinothermique à +50 cm (`i5`). Le réservoir repart à sec après un trou de données de plus de 2 h et garde une mémoire d'un jour à l'autre. Les variables journalières (heures avec réservoir non vide, stock moyen, stock hérité de la veille, plus longue série mouillée, heures de rosée) entrent dans le modèle. Aucun paramètre n'est appris : le bloc reste physique et ne peut pas mémoriser les stations. Une version dont 5 paramètres sont calés dans `fit` a été testée puis écartée (+0,028 h sur le pli 2023).

## Modèle horaire empilé (`use_horaire_v2`)

L'humectation est observée heure par heure (`h`, 0 ou 1) : nous prédisons d'abord la probabilité que la feuille soit mouillée à chaque heure, puis sommons ces probabilités pour obtenir une variable du modèle journalier. Le modèle horaire (XGBoost, objectif logistique) voit toutes les heures d'entraînement, avec des décalages et avances jusqu'à 24 h, des cumuls sur 24 h, le temps depuis la dernière pluie, l'élévation du soleil et la surface exposée sous le point de rosée. Une deuxième passe ajoute les prédictions des heures voisines (persistance du mouillage). Pour éviter toute fuite, les variables des jours d'entraînement viennent de prédictions hors pli par station, et `h` n'est jamais lue en prédiction.

## Réseau séquentiel horaire (`use_reseau_horaire`)

Un réseau lit une fenêtre de 48 heures (veille et jour J) de mesures horaires et prédit, pour chaque heure de J, la probabilité que la feuille soit mouillée ; leur somme estime `dh`. Deux convolutions 1D captent les motifs de quelques heures (rosée de fin de nuit, averse), un GRU bidirectionnel la dynamique sur 48 h. La perte est l'erreur absolue sur `dh`, plus une entropie croisée horaire. Sa sortie est empilée comme variable du gradient boosting, à partir de prédictions hors pli par station. Latitude et longitude ne lui sont pas données, pour qu'il ne mémorise pas les sites. **Limite assumée** : les modèles profonds généralisent souvent mal à des stations nouvelles (mise en garde de l'enseignant). Notre validation exclut des stations entières : le réseau y gagne 0,034 h (6 types sur 7), ce qui mesure justement cette généralisation.

## Ablation

Écart de MAE moyenne par climat quand la contribution est retirée (positif : la contribution aide).

| Contribution retirée | CV fixe | Pli 2025 | Types en gain | Modèle de référence et source |
|---|---|---|---|---|
| `use_penman` | +0,026 | +0,050 | 7 sur 7 | M6, 15/12 (V3 contre V1, #36) |
| `use_horaire_v2` (contre la v1) | +0,023 | +0,037 | 4 sur 7 (pli 2025) | CV fixe : PE1.1 2,956 contre H2 2,933 (PC d'Antoine) ; pli 2025 : D3 à 1 graine 2,879 contre 2,916 sans horaire v2 (T4, t4-007 et t4-009) |
| `use_reseau_horaire` | +0,034 | +0,017 | 6 sur 7 (CV fixe), 5 sur 7 (pli 2025) | CV fixe : D1 2,898 contre 2,932 sans réseau (PC d'Antoine) ; pli 2025 : D3 à 1 graine 2,879 contre 2,896 (T4, t4-007 et t4-008) |

Versions successives (MAE moyenne par climat ; score public Kaggle quand la version a été soumise) :

| Version | Contenu | CV fixe | Pli 2025 | Pli 2023 | Public |
|---|---|---|---|---|---|
| D1 | PE1.1 + horaire v2 + poids 0,5 avant 2019 + ensemble + réseau | 2,898 | 2,880 | 2,560 | 2,488 |
| D2 | D1 + variables glissantes 7 et 30 j (`use_glissant`) | 2,892 | 2,815 | 2,540 | non soumise |
| D2.1 | D2 sans deuxième passe horaire | 2,856 | 2,802 | 2,531 | 2,577 |
| D3 | D1 + moyenne de 3 graines (`n_graines`), réseau comme dans D1 | 2,893 | à compléter | à compléter | 2,484 |

D2.1 est meilleure que D1 en validation locale mais moins bonne sur le classement public : l'écart se concentre sur l'hiver et sur une station de test (analyse en cours). Nous gardons la validation par stations comme critère principal, le classement public ne couvrant qu'une partie du test.

Limites observées : le recul du modèle horaire sur le type T8 vient d'une seule station d'entraînement (Fourques, +0,76 h) ; le modèle écrase les extrêmes (jours secs surestimés de 1,8 h, jours saturés sous-estimés de 7 h), sans dépendre de l'année (2022, sèche : +0,08 h de biais) ; une recalibration monotone après coup n'y change rien.

Pistes testées et écartées (détail dans `experiments/RESULTS.md`) : contraintes monotones du gradient boosting (+0,008 à +0,019 h), correction du biais par groupe de stations, climatologie de station (+0,018 h), réservoir de Penman calé (+0,028 h en 2023), observations SYNOP de Météo-France (−0,010 h au mieux, sous le seuil de 0,05 h d'une source externe), NASA POWER (+0,022 h), plafond et recalage de l'humidité, retrait de la latitude et de la longitude (+0,034 h : elles portent le gradient climatique).
