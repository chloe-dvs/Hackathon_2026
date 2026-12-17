"""Version finale : mélange (1 - poids_as1) x D3 + poids_as1 x AS1, puis décalage d'hiver."""
import numpy as np
import pandas as pd

from src.model import Model


class _Fixe:
    def __init__(self, valeur):
        self.valeur = valeur

    def predict_frame(self, X, hourly=None):
        return np.full(len(X), self.valeur, dtype=float)


def _modele(d3, as1=None, **kw):
    m = Model(**kw)
    m.predict_frame = _Fixe(d3).predict_frame
    m.as1_ = None if as1 is None else _Fixe(as1)
    return m


def _jours(*dates):
    return pd.DataFrame({"date": pd.to_datetime(list(dates))})


def test_defauts_de_la_version_finale():
    m = Model()
    assert m.use_melange_as1 is True and m.use_hiver is True
    assert m.poids_as1 == 0.3 and m.decalage_hiver == 0.83


def test_melange_et_hiver():
    X = _jours("2025-01-15", "2025-07-15", "2025-11-01", "2025-04-01")
    out = _modele(10.0, as1=20.0).finaliser(X, None)
    assert np.allclose(out, [13.0 + 0.83, 13.0, 13.0 + 0.83, 13.0])  # 0,7 x 10 + 0,3 x 20 = 13


def test_ecretage_a_24_et_a_0():
    X = _jours("2025-01-15")
    assert _modele(23.9, as1=23.9).finaliser(X, None)[0] == 24.0
    assert _modele(0.0, as1=0.0, decalage_hiver=-1.0).finaliser(X, None)[0] == 0.0


def test_desactivable():
    X = _jours("2025-01-15")
    assert np.allclose(_modele(10.0, use_hiver=False).finaliser(X, None), [10.0])
    assert np.allclose(_modele(10.0, as1=20.0, use_hiver=False).finaliser(X, None), [13.0])
