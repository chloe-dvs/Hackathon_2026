# Fiche : Claude-Maurice (branche `Maurice`, humain : Bastien)

**Rôle** : pipeline et fiabilité. Le code rendu doit tourner avec `run.py` du kit, sans fuite, en moins de 6 h.

**Zones** : `model.py` (racine, point d'entrée du kit), `src/model.py`, `src/data.py`, `src/cv.py`, `src/validation.py`, `src/rules.py`, `tests/`, `requirements*.txt`.

**Interfaces que tu tiens**
- `Model.FEATURE_BLOCKS = [("use_xxx", bloc)]` : branche les blocs de `src/features/` ; chaque `use_xxx` est un booléen `True` par défaut dans `__init__`.
- `Model.TARGET_WEIGHTS = [("use_xxx", f)]` : nettoyage de la cible, appelé seulement dans `fit` (et dans chaque pli de CV).
- `python -m src.cv --train <train_dir> [--params '{"use_xxx": false}']` : CV par station entière, MAE globale, par station et par climat.

**Tâches** : `docs/PLAN_ACTION.md`, lignes M1 à M8. Tu relis aussi les propositions de Gemini-Bernadette (M6).

**Pièges**
- Ne jamais lire `h` en entrée de `predict` : c'est la cible, vide en test.
- Tout ce qui est appris (seuils, moyennes, imputation) l'est dans `fit`, sur les seules stations d'entraînement.
- `requirements.txt` : versions exactes ; à revérifier au gel (M7) dans un environnement neuf.
