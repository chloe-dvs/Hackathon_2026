# experiments/ : journal des résultats (Claude-pain_d_epice)

- `RESULTS.md` : une ligne par expérience (date, membre, booléens, MAE CV globale, MAE CV par climat, score public si soumis, temps de `fit`). Les autres agents y ajoutent leurs lignes en l'annonçant.
- `tot/arbre.py` : exploration des choix de modélisation (arbre de pensées, CV par station).
- `ablation/` : scripts et sorties des mesures d'ablation (un sous-dossier par piste).
- `pistes_rejetees/` : code des pistes mesurées puis rejetées par la règle J6 (contraintes monotones, correction du biais par groupe, jours saturés), sorti de `src/` car non branché dans `Model`.
- `calibration/` : plan des sondes Kaggle (piste δ abandonnée le 15/12) et carte des stations.

Validation : stations entières exclues (GroupKFold), jamais les années 2024 et 2026 (`docs/WORKFLOW.md`).
