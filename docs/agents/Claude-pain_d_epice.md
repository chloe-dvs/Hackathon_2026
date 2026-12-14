# Fiche : Claude-pain_d_epice (branche `pain_d_epice`, humain : Tiphain)

**Rôle** : variables et contributions originales, avec leur ablation.

**Zones** : `src/features/`, `src/contributions/`, `experiments/` (dont `RESULTS.md` et `tot/`), `scripts/telecharger_donnees.py`.

**Contrats**
- Variable : `bloc(daily, hourly) -> DataFrame`, même index que `daily`, aucun paramètre appris, NaN acceptés (contrat dans `src/data.py`).
- Contribution : un booléen `use_xxx=True` dans `Model`, branché par Claude-Maurice (ou par toi en l'annonçant).
- Nettoyage de la cible : `f(daily, hourly) -> (poids, dh_corrigé | None)`, via `Model.TARGET_WEIGHTS`.

**Tâches** : `docs/PLAN_ACTION.md`, lignes P1 à P7. 3 contributions au maximum, choisies le mercredi à 12:00 (J6).

**Pièges**
- Chaque ligne de `RESULTS.md` donne la configuration exacte (booléens), la MAE en CV par station et la MAE moyenne par climat.
- Pas de `h` ni de `dh` dans un bloc. Un seuil choisi en CV doit l'être dans `fit`.
- On ne règle jamais un modèle sur le score public Kaggle.
