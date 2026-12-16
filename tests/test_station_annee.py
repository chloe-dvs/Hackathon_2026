"""Nettoyage par station-année (use_nettoyage_station_annee, src/contributions/station_annee.py)."""

import numpy as np
import pandas as pd

from src.contributions import station_annee as sa


def test_poids_station_annee_ecarte_seulement_les_grandes_medianes():
    stations = np.repeat([1, 1, 2, 2], 100)
    annees = np.tile(np.repeat([2019, 2020], 100), 2)
    r = np.concatenate([np.full(100, 0.5), np.full(100, -4.0), np.full(100, 3.5), np.full(100, 2.9)])
    p, t = sa.poids_station_annee(r, stations, annees, seuil=3.0, poids=0.0)
    assert t["ecartee"].tolist() == [False, True, True, False]
    assert p.tolist() == [1.0] * 100 + [0.0] * 200 + [1.0] * 100


def test_station_annee_trop_courte_non_jugee():
    stations, annees = np.ones(30, int), np.full(30, 2021)
    p, t = sa.poids_station_annee(np.full(30, 10.0), stations, annees)
    assert (p == 1.0).all() and not t["ecartee"].any()


def test_residus_hors_pli_station_jamais_vue():
    rng = np.random.default_rng(0)
    n = 400
    feats = pd.DataFrame({"x": rng.normal(size=n)})
    stations = np.repeat(np.arange(4), n // 4)
    y = 2 * feats["x"].to_numpy() + 5
    y[stations == 3] += 8            # station décalée : son résidu hors pli reste grand
    r = sa.residus_hors_pli(feats, y, stations)
    assert np.isfinite(r).all()
    assert np.median(r[stations == 3]) > 4 and abs(np.median(r[stations == 0])) < 3


def test_model_fit_avec_nettoyage_station_annee(tmp_path):
    from src.model import Model
    from tests.test_data import write_kit_dir
    train = tmp_path / "train"
    write_kit_dir(train, [(i, f"S{i}") for i in range(1, 5)], pd.date_range("2022-01-01", "2022-04-30"))
    m = Model(use_reseau_horaire=False, use_ensemble=False, use_horaire_v2=False, max_iter=5).fit(str(train))
    assert m.station_annee_ is not None and len(m.station_annee_) == 4
    m0 = Model(use_nettoyage_station_annee=False, use_reseau_horaire=False, use_ensemble=False,
               use_horaire_v2=False, max_iter=5).fit(str(train))
    assert m0.station_annee_ is None
