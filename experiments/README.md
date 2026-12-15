# experiments/ : journal des résultats (Claude-pain_d_epice)

- `RESULTS.md` : une ligne par expérience (date, membre, booléens, MAE CV globale, MAE CV par climat, score public si soumis, temps de `fit`). Les autres agents y ajoutent leurs lignes en l'annonçant.
- `tot/arbre.py` : exploration des choix de modélisation (arbre de pensées, CV par station).

Validation : stations entières exclues (GroupKFold), jamais les années 2024 et 2026 (`docs/WORKFLOW.md`).
