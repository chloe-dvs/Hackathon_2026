import numpy as np
import pandas as pd
import pytest

from experiments.pistes_rejetees.jours_satures import TroisTemps


def test_mediane_du_melange_a_trois_parts():
    """p0 = 0,2, p24 = 0,3, dh intermédiaire uniforme sur [10, 20] : médiane au niveau
    (0,5 - 0,2) / 0,5 = 0,6 de U[10, 20], soit 16 h."""
    rng = np.random.default_rng(2)
    n = 30000
    X = pd.DataFrame({"x": np.zeros(n)})
    u = rng.uniform(size=n)
    y = np.where(u < 0.2, 0.0, np.where(u < 0.5, 24.0, rng.uniform(10, 20, n)))
    m = TroisTemps(random_state=0, max_iter=30, early_stopping=False).fit(X, y)
    assert m.probas(X.head(1))[0] == pytest.approx([0.2, 0.5, 0.3], abs=0.02)
    assert m.predict(X.head(1))[0] == pytest.approx(16.0, abs=0.5)


def test_masses_majoritaires():
    rng = np.random.default_rng(3)
    n = 4000
    X = pd.DataFrame({"hum": rng.uniform(0, 1, n)})
    y = np.where(X.hum < 0.3, 0.0, np.where(X.hum > 0.7, 24.0, 12.0 + rng.normal(0, 2, n)))
    m = TroisTemps(random_state=0, max_iter=50).fit(X, y)
    pred = m.predict(X)
    assert (pred[X.hum < 0.25] == 0).mean() > 0.95
    assert (pred[X.hum > 0.75] == 24).mean() > 0.95
    assert ((pred >= 0) & (pred <= 24)).all()


def test_classes_absentes():
    X = pd.DataFrame({"x": np.arange(200.0)})
    sec = TroisTemps(random_state=0, max_iter=5).fit(X, np.zeros(200))
    assert (sec.predict(X) == 0).all()
    sans_sature = TroisTemps(random_state=0, max_iter=5).fit(X, np.where(X.x < 100, 0.0, 8.0))
    assert sans_sature.probas(X.head(2))[:, 2].tolist() == [0.0, 0.0]
    assert np.isfinite(sans_sature.predict(X)).all()
