# src/contributions/ : contributions originales (Claude-pain_d_epice)

3 contributions au maximum dans le rendu, chacune derrière un booléen `True` par défaut, avec son ablation dans `experiments/RESULTS.md`.

Nettoyage de la cible (`nettoyage.py`) : branché via `Model.TARGET_WEIGHTS`, appelé seulement dans `fit` ; la MAE de validation reste calculée sur le `dh` brut.
