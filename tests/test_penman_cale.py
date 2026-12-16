"""Réservoir Penman calé dans fit (src/contributions/penman_cale.py)."""

import numpy as np
import pandas as pd

from src.contributions.penman_cale import COLONNES, PenmanCale, reservoir_parametre


def _horaire(stations=(1, 2), n_jours=20, graine=0):
    rng = np.random.default_rng(graine)
    lignes = []
    for s in stations:
        jours = pd.date_range("2020-05-01", periods=n_jours)
        h = pd.DataFrame({"station_id": s, "date": np.repeat(jours, 24),
                          "heure": np.tile(np.arange(1, 25), n_jours)})
        h["datetime"] = h["date"] + pd.to_timedelta(h["heure"], unit="h")
        nuit = (h["heure"] < 7) | (h["heure"] > 20)
        h["t"] = np.where(nuit, 8.0, 20.0) + rng.normal(0, 1, len(h))
        h["i5"] = h["t"] - np.where(nuit, 2.0, 0.0)
        h["u"] = np.clip(np.where(nuit, 95.0, 60.0) + rng.normal(0, 5, len(h)), 20, 100)
        h["vt"] = 5.0
        h["rg"] = np.where(nuit, 0.0, 150.0)
        h["rr"] = np.where(rng.random(len(h)) < 0.03, 1.0, 0.0)
        lignes.append(h)
    return pd.concat(lignes, ignore_index=True)


def _journalier(h):
    d = h[["station_id", "date"]].drop_duplicates().reset_index(drop=True)
    return d


def test_reservoir_parametre_borne_et_remis_a_zero():
    debut = np.array([True, False, False, True])
    w = reservoir_parametre(debut, np.array([1.0, 0, 0, 0]), np.zeros(4), np.full(4, 0.1), w_max=0.5)
    assert w[0] == 0.5 and np.isclose(w[1], 0.4) and w[3] == 0.0


def test_calage_ne_degrade_pas_et_respecte_le_contrat():
    h = _horaire()
    d = _journalier(h)
    y = np.full(len(d), 9.0)
    m = PenmanCale(max_iter=60).fit(d, y, h)
    assert m.mae_calee_ <= m.mae_depart_ + 1e-9
    X = m.variables(d, h)
    assert X.index.equals(d.index) and list(X.columns) == COLONNES
    assert X["pmc_dh"].between(0, 24).all()


def test_calage_n_utilise_que_les_jours_d_entrainement():
    """Changer les heures d'une station absente de fit ne change pas les paramètres calés."""
    h = _horaire(stations=(1, 2, 3))
    d = _journalier(h)
    entr = d[d["station_id"] != 3]
    y = np.full(len(entr), 8.0)
    p1 = PenmanCale(max_iter=40).fit(entr, y, h).params_
    h2 = h.copy()
    h2.loc[h2["station_id"] == 3, "rr"] = 5.0
    p2 = PenmanCale(max_iter=40).fit(entr, y, h2).params_
    assert p1 == p2


def test_jour_sans_heures_donne_nan():
    h = _horaire(stations=(1,), n_jours=5)
    d = _journalier(h)
    m = PenmanCale(max_iter=20).fit(d, np.full(len(d), 6.0), h)
    autre = pd.DataFrame({"station_id": [1], "date": [pd.Timestamp("2021-01-01")]})
    assert m.variables(autre, h).isna().all().all()
