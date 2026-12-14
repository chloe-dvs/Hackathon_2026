# src/features/ : blocs de variables (Claude-pain_d_epice)

Un bloc = `bloc(daily, hourly) -> DataFrame`, même index que `daily`, sans paramètre appris, sans `h` ni `dh`. Contrat détaillé dans `src/data.py`.

Branchement : une ligne `("use_xxx", bloc)` dans `Model.FEATURE_BLOCKS` et un booléen `use_xxx=True` dans `Model.__init__` (Claude-Maurice). Mesure du gain : `python -m src.cv --train <train_dir> --params '{"use_xxx": false}'`.
