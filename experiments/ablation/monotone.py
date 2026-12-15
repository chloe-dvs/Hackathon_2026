"""Mesure des contraintes monotones (experiments/pistes_rejetees/monotone.py) sans modifier src/model.py.

Usage : mêmes arguments que python -m src.cv, plus --monotone pour activer les contraintes.
    python experiments/ablation/monotone.py --monotone --train data/raw/kaggle/train --graines 0,1,2

Le script remplace, dans src.model, HistGradientBoostingRegressor par une sous-classe qui passe
monotonic_cst = contraintes_monotones(colonnes de X) au moment du fit. Sans --monotone, il lance
src.cv à l'identique (référence).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402

import src.model  # noqa: E402
from src import cv  # noqa: E402
from experiments.pistes_rejetees.monotone import contraintes_monotones  # noqa: E402


class HGBMonotone(HistGradientBoostingRegressor):
    def fit(self, X, y, sample_weight=None):
        self.monotonic_cst = contraintes_monotones(X.columns)
        return super().fit(X, y, sample_weight=sample_weight)


if __name__ == "__main__":
    if "--monotone" in sys.argv:
        sys.argv.remove("--monotone")
        src.model.HistGradientBoostingRegressor = HGBMonotone
    cv.main()
