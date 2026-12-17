"""Augmentation « capteurs décalés » (src/augmentation.py) : décalage constant par station-année, cible inchangée."""

import numpy as np
import pandas as pd

from src.augmentation import augmenter


def test_copies_decalees_par_station_annee():
    feats = pd.DataFrame({"um": [80.0, 82.0, 99.0], "um_m1": [70.0, 80.0, 98.0], "tn": [5.0, 6.0, 7.0],
                          "pluie": [0.0, 1.0, 2.0]})
    y = np.array([1.0, 2.0, 3.0])
    f2, y2, w2 = augmenter(feats, y, None, np.array([1, 1, 2]), np.array([2020, 2020, 2020]), random_state=0)
    assert len(f2) == 6 and np.array_equal(y2, np.r_[y, y])
    assert np.allclose(w2, [1, 1, 1, 0.5, 0.5, 0.5])
    d = f2.iloc[3:].reset_index(drop=True) - feats
    assert np.isclose(d.loc[0, "um"], d.loc[1, "um"]) and np.isclose(d.loc[0, "um"], d.loc[0, "um_m1"])
    assert (d["pluie"] == 0).all()
    assert f2["um"].max() <= 100
