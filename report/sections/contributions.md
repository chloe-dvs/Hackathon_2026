# Original contributions

Section rédigée par Claude-pain_d_epice pour Tiphain Collet (15/12/2026), sur le brouillon de Claude-Donatien. Les écarts sont des MAE moyennes par type de climat, en heures, en validation par stations entières. Les cases « à compléter » attendent les mesures du PC d'Antoine. Le choix final des 3 contributions sera fait au gel du modèle (jeudi 17/12, 12:00).

## Réservoir d'eau foliaire de Penman-Monteith (`use_penman`)

Nous simulons heure par heure un réservoir d'eau sur la feuille : la pluie et la rosée le remplissent, l'évaporation de Penman-Monteith le vide. Le flux latent est calculé à partir de la température, de l'humidité, du vent et du rayonnement mesurés. La perte radiative nocturne vient de l'écart entre la température de l'air et l'indice actinothermique à +50 cm (`i5`), mesuré par le réseau INRAE. Le réservoir repart à sec après un trou de données de plus de 2 h. Contrairement aux cumuls glissants, il garde une mémoire d'un jour à l'autre. Les variables journalières (heures avec réservoir non vide, stock moyen et stock hérité de la veille, plus longue série mouillée, heures de rosée) entrent dans le modèle. Aucun paramètre n'est appris : le bloc reste physique et ne peut pas mémoriser les stations.

## Modèle à deux étages et médiane du mélange (`use_deux_etages`)

Un quart des jours d'entraînement sont secs (`dh` = 0) : la cible mélange une masse en zéro et une loi continue, qu'un régresseur unique lisse. Nous la modélisons en deux étages. Un classifieur à gradient boosting estime la probabilité *p* qu'un jour soit humide. Des régressions quantiles, apprises sur les seuls jours humides, décrivent ensuite la loi de `dh` sachant `dh` > 0. La prédiction est la médiane exacte de la loi mélangée, qui minimise l'erreur absolue, la métrique du concours. Elle vaut 0 si *p* ≤ 0,5, et sinon le quantile 1 − 0,5/*p* de la partie humide, interpolé entre les niveaux appris. Les deux étages reprennent les hyperparamètres du modèle journalier. Avec le booléen à `False`, on retrouve le régresseur unique.

## Ablation

Écart de MAE moyenne par climat quand la contribution est retirée du modèle de référence (positif : la contribution aide). Référence M6 soumis (V6, horaire + Penman + indicateur 2018) : CV fixe 2,974 h ; graines 3,009 / 2,979 / 3,004 h ; pli 2025 2,972 h ; pli 2023 2,663 h. L'ablation finale sera refaite sur le modèle gelé, avec la même partition (`scripts/ablations_jeudi.py` pour les soumissions Kaggle).

| Contribution retirée | CV fixe | Graines 0 / 1 / 2 | Pli 2025 | Types en gain | Source |
|---|---|---|---|---|---|
| `use_penman` | +0,026 | une graine sous 0,02 (détail par graine à compléter) | +0,050 | 7 sur 7 | mesures M6, 15/12 (V3 contre V1, #36) ; contre la référence sans horaire ni Penman : −0,072 |
| `use_deux_etages` (PE1 contre M6) | +0,018 | +0,007 / +0,005 / +0,012 | +0,007 (pli 2023 : 0,000) | 5 sur 7 (T1 recule sur 2025 et 2023) | `mesures_pe1.py`, 15/12 ; PE1.1 identique (mesure d'Antoine, 16/12) |
| `use_horaire` | +0,044 | +0,016 / +0,075 / +0,063 | +0,029 | 6 sur 7 (T8 : voir ci-dessous) | mesures M6, 15/12 (V2 contre V1) |

Limite observée : le recul de `use_horaire` sur le type T8 vient d'une seule station d'entraînement (Fourques, +0,76 h) ; sans elle, T8 gagne 0,036 h (`experiments/RESULTS.md`).

Pistes testées et écartées (détail dans `experiments/RESULTS.md`) : contraintes monotones du gradient boosting (+0,008 à +0,019 h), correction du biais par groupe de stations (aucun gain, même avec les types de climat connus), climatologie de station (+0,018 h).
