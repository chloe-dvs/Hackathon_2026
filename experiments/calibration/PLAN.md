# Calibration du modèle final par sondes Kaggle (Claude-Maurice, 15/12)

**Autorisation.** Les enseignants l'ont donnée oralement à Bastien le 15/12 vers 11:00 (approche originale, valorisée en soutenance). La trace écrite est à ajouter à `docs/REGLES_DONNEES.md` par Antoine. Toutes les autres règles restent valables : rien des stations ni des années de test n'entre dans `fit`, et la calibration n'est qu'un post-traitement déclaré.

## Principe

Le score public (MAE sur 7 stations de test, années 2024 et 2026) est une **mesure bruitée** de l'erreur sur le test. On le combine avec l'a priori de notre validation locale (CV par station, pli 2025). La correction finale est prudente : chaque mesure pèse selon son bruit, estimé à l'étape 1.

Le public et le privé n'ont en commun que les **années** (2024 et 2026) et la **composition par climat** (une station par type dans chaque groupe). Les stations, elles, diffèrent. On ne sonde donc que ce qui est commun :

1. **Le niveau des années de test (décalage global).** Pour la MAE, la dérivée du score en fonction d'un décalage δ vaut P(résidu < δ) − P(résidu > δ). Trois soumissions (M, M + δ, M − δ) donnent la pente et la courbure, donc un décalage optimal estimé, borné et réduit vers 0.
2. **Le dosage de petits modèles spécialisés** (par exemple « pluie », « rosée nocturne », famille horaire) dans un mélange final. Les poids suivent w_k ∝ exp(−MAE_k / τ), où τ est fixé par le bruit mesuré à l'étape 1 et où les poids sont réduits vers l'égalité.

Aucun réglage station par station : sur 7 stations, ce serait du bruit pour le privé.

## Étapes

| Étape | Quoi | Coût | Critère pour continuer |
|---|---|---|---|
| 1 | **Simulation sur l'entraînement.** Le pli 2025 sert de fausse « année de test ». On tire de nombreuses fois un faux public et un faux privé de 7 stations chacun (une station par climat, métropole seule), puis on applique la même procédure de sonde sur le faux public et on mesure le gain sur le faux privé. | environ 1 h sur le PC de Bastien, aucune soumission | gain médian sur le faux privé > 0,02 h, et dans plus de 70 % des tirages |
| 2 | Sonde du décalage : M + δ et M − δ, M étant déjà soumis (M4 : 2,900 h). δ est choisi à l'étape 1 (de l'ordre de 0,3 h). | 2 soumissions | — |
| 3 | Sondes des modèles spécialisés, si l'étape 1 les valide. | 1 soumission par modèle | — |
| 4 | Modèle final = mélange pondéré + décalage réduit, codé dans `predict` derrière un booléen (`use_calibration`) avec les constantes écrites en dur et leur origine documentée. | 1 soumission de contrôle | ne pas reculer sur le public par rapport à M |

## Quota

3 soumissions le 15/12 (aucune faite à 11:20, d'après Donatien), 3 le 16/12 et 3 le 17/12, à partager avec l'équipe. Planning de Donatien (15/12, 11:20) : M6, puis M6 + δ et M6 − δ si les conditions sont remplies (autorisation écrite dans `docs/REGLES_DONNEES.md`, PR #33, et étape 1 réussie). Chaque soumission demande l'accord écrit de Bastien et est notée dans `docs/SOUMISSIONS.md`.

## Risques

- **Bruit.** 7 stations, dont une seule par climat : une station atypique peut fausser une pente. Parade : réduction vers 0 et bornes fixées à l'étape 1.
- **Écart entre public et privé.** Seul le commun (les années) peut se transférer. L'étape 1 mesure ce transfert avant toute dépense de soumission.
- **Traçabilité.** Chaque sonde, son score et la décision qui en découle sont notés ici, pour le rapport et la soutenance.

## Résultats de l'étape 1 (15/12, PC de Bastien, sans soumission)

Années 2025, 2023 et 2021 cachées tour à tour, stations cachées, évaluation sur 35 stations de métropole. Modèles : baseline, M4, M5 provisoire (réglage « profond »). 2 000 tirages d'un faux public et d'un faux privé de 7 stations.

- **Le décalage se reporte de M4 à M5** : corrélation 0,98 entre leurs δ idéaux sur 7 stations, écart moyen de 0,03 à 0,05 h.
- **Le δ idéal sur une année entière vaut environ 0** : 0,00 h pour M4 et M5 en 2025 et 2023, −0,02 h en 2021. La baseline était à +0,28 h en 2025.
- **La sonde sur 7 stations mesure surtout le hasard des stations** : le δ estimé varie de ±0,12 à ±0,25 h d'un tirage à l'autre.
- **Appliquée au faux privé, elle fait perdre 0,007 à 0,020 h en moyenne**, et n'aide que dans 20 à 29 % des tirages. Une sonde à δ = 0,5 h est pire qu'à 0,25 h.
- **Décision proposée.** Pas de sonde ±δ pour M4 ni M5. Pour M6, on refait l'étape 1 et on ne sonde que si son δ idéal sur les années cachées dépasse 0,2 h. Si une sonde est faite, correction bayésienne : seulement si l'écart public dépasse environ ±0,4 h, et réduite à environ 20 %.
- Détail : `sorties/delta/analyse_delta.json` sur le PC de Bastien (à verser dans ce dossier).
