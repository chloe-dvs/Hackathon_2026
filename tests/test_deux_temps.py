import numpy as np
import pandas as pd
import pytest

from src.contributions.deux_temps import DeuxTemps
from tests.test_data import kit  # noqa: F401 (fixture du kit synthétique)


def _donnees(n=3000, graine=0):
    rng = np.random.default_rng(graine)
    X = pd.DataFrame({"hum": rng.uniform(0, 1, n), "bruit": rng.normal(size=n)})
    # Sec si hum < 0,4 ; sinon dh croît avec hum, avec une dispersion.
    y = np.where(X["hum"] < 0.4, 0.0, np.clip(24 * X["hum"] + rng.normal(0, 2, n), 0.1, 24))
    return X, y


@pytest.mark.parametrize("mode", ["mediane", "porte"])
def test_sortie_bornee_et_zeros(mode):
    X, y = _donnees()
    m = DeuxTemps(random_state=0, mode=mode, max_iter=50, learning_rate=0.1).fit(X, y)
    pred = m.predict(X)
    assert pred.shape == (len(X),) and np.isfinite(pred).all() and (pred >= 0).all()
    sec = X["hum"] < 0.3
    assert (pred[sec] == 0).mean() > 0.95   # la masse en 0 est bien prédite à 0
    assert np.abs(pred - y).mean() < np.abs(np.median(y) - y).mean()


def test_ignore_les_hyperparametres_du_regresseur_et_poids():
    X, y = _donnees(800)
    w = np.ones(len(y))
    m = DeuxTemps(loss="absolute_error", random_state=0, max_iter=20, quantile=0.3)
    m.fit(X, y, sample_weight=w)   # quantile= n'est pas passé au classifieur
    assert len(m.regresseurs_) == 5


def test_mediane_du_melange():
    """Une seule valeur de x : p = 0,8 et dh > 0 uniforme sur [10, 20] donnent une médiane
    au quantile 1 - 0,5 / 0,8 = 0,375 de U[10, 20], soit 13,75 h."""
    rng = np.random.default_rng(1)
    n = 20000
    X = pd.DataFrame({"x": np.zeros(n)})
    y = np.where(rng.uniform(size=n) < 0.2, 0.0, rng.uniform(10, 20, n))
    m = DeuxTemps(random_state=0, max_iter=30, early_stopping=False).fit(X, y)
    assert m.proba_positive(X.head(1))[0] == pytest.approx(0.8, abs=0.02)
    assert m.predict(X.head(1))[0] == pytest.approx(13.75, abs=0.4)


def test_une_seule_classe():
    X, _ = _donnees(300)
    sec = DeuxTemps(random_state=0, max_iter=10).fit(X, np.zeros(len(X)))
    assert (sec.predict(X) == 0).all() and sec.n_iter_ == 0
    humide = DeuxTemps(random_state=0, max_iter=10).fit(X, np.full(len(X), 6.0))
    assert humide.proba_positive(X.head(3)).tolist() == [1.0, 1.0, 1.0]
    assert np.allclose(humide.predict(X), 6.0, atol=0.5)


def test_continuite_en_p_un_demi():
    """Pour p juste au-dessus de 0,5, la prédiction part de 0 (ancrage) au lieu de sauter à Q[:, 0]."""
    X, y = _donnees()
    m = DeuxTemps(random_state=0, max_iter=50).fit(X, y)
    x = X.head(1)
    m.proba_positive = lambda X_: np.full(len(X_), 0.501)
    assert m.predict(x)[0] < 0.1 * m.regresseurs_[0].predict(x)[0]


def test_model_classifieur_regularise(kit):  # noqa: F811 (fixture importée)
    from src.contributions.deux_temps import CLASSIFIEUR_REGULARISE
    from src.model import Model
    train, _ = kit
    m = Model(use_horaire=False, max_iter=5, pe1_classifieur_regularise=True, n_graines=1).fit(str(train))
    p = m.regressor_.classifieur_.get_params()
    assert {k: p[k] for k in CLASSIFIEUR_REGULARISE} == CLASSIFIEUR_REGULARISE
    assert m.regressor_.regresseurs_[0].get_params()["max_leaf_nodes"] == 127   # étage 2 inchangé
    assert Model().pe1_classifieur_regularise is False
