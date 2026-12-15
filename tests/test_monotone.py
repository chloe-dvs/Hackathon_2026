import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from experiments.pistes_rejetees.monotone import CROISSANTES, DECROISSANTES, contraintes_monotones


def test_listes_disjointes():
    assert not set(CROISSANTES) & set(DECROISSANTES)


def test_filtre_aux_colonnes_presentes():
    cst = contraintes_monotones(["u9", "dep_moy", "tm", "inconnue"])
    assert cst == {"u9": 1, "dep_moy": -1}


def test_accepte_par_scikit_learn_et_respecte():
    rng = np.random.default_rng(0)
    X = pd.DataFrame({"u9": rng.uniform(0, 24, 500), "dep_moy": rng.uniform(0, 10, 500),
                      "tm": rng.uniform(0, 30, 500)})
    # Bruit non monotone sur u9 : la contrainte doit l'empêcher de se voir dans la prédiction.
    y = X["u9"] - X["dep_moy"] + 3 * np.sin(X["u9"]) + rng.normal(0, 1, 500)
    reg = HistGradientBoostingRegressor(max_iter=50, monotonic_cst=contraintes_monotones(X.columns))
    reg.fit(X, y)
    grille = pd.DataFrame({"u9": np.linspace(0, 24, 50), "dep_moy": 5.0, "tm": 15.0})
    assert (np.diff(reg.predict(grille)) >= -1e-9).all()
    grille = pd.DataFrame({"u9": 12.0, "dep_moy": np.linspace(0, 10, 50), "tm": 15.0})
    assert (np.diff(reg.predict(grille)) <= 1e-9).all()
