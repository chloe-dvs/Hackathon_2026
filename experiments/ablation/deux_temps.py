"""Mesure du modèle en deux temps (src/contributions/deux_temps.py) sans modifier src/model.py.

Usage : mêmes arguments que python -m src.cv, plus --deux-temps mediane|porte et --classifieur '<json>'
(hyperparamètres propres au classifieur, ex. '{"max_leaf_nodes": 31, "l2_regularization": 10}').
    python experiments/ablation/deux_temps.py --deux-temps mediane --train data/raw/kaggle/train --graines 0,1,2

Le script remplace, dans src.model seulement, HistGradientBoostingRegressor par DeuxTemps : le
régresseur final de Model devient le modèle en deux temps, avec les mêmes hyperparamètres ; le
modèle horaire (src/horaire.py) n'est pas touché. Sans --deux-temps : src.cv à l'identique.
"""

import functools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import src.model  # noqa: E402
from src import cv  # noqa: E402
from src.contributions.deux_temps import DeuxTemps  # noqa: E402

if __name__ == "__main__":
    if "--deux-temps" in sys.argv:
        i = sys.argv.index("--deux-temps")
        mode = sys.argv[i + 1]
        del sys.argv[i:i + 2]
        src.model.HistGradientBoostingRegressor = functools.partial(DeuxTemps, mode=mode)
    if "--classifieur" in sys.argv:
        i = sys.argv.index("--classifieur")
        hc = json.loads(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        src.model.DeuxTemps = functools.partial(DeuxTemps, hyper_classifieur=hc)
    cv.main()
