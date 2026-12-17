"""Tests de src/data.py sur des dossiers synthétiques au format du kit.

En-têtes calqués sur code_kit/sample (station_id, date_j, heure...), valeurs synthétiques.
"""

import numpy as np
import pandas as pd
import pytest

from src.data import load_test, load_train, read_dir
from src.model import Model


def write_kit_dir(root, stations, days, with_target=True, sep=";"):
    (root / "daily").mkdir(parents=True)
    (root / "hourly").mkdir()
    rng = np.random.default_rng(0)
    rows = [{"station_id": sid, "name": name, "altitude": 100 + sid, "longitude": 2.0, "latitude": 45.0}
            for sid, name in stations]
    pd.DataFrame(rows).to_csv(root / "stations.csv", index=False)
    for sid, _ in stations:
        n = len(days)
        rh = rng.uniform(40, 100, n)
        daily = pd.DataFrame({"station_id": sid, "date_j": days.strftime("%Y-%m-%d"),
                              "um": rh, "un": rh - 20, "ux": np.minimum(rh + 10, 100),
                              "rr": rng.exponential(1, n)})
        daily["dh"] = np.clip((rh - 70) / 30 * 24, 0, 24) if with_target else np.nan
        daily.to_csv(root / "daily" / f"{sid}.csv", index=False, sep=sep)
        hourly = pd.DataFrame({"station_id": sid, "date_j": np.repeat(days.strftime("%Y-%m-%d"), 24),
                               "heure": np.tile(np.arange(1, 25), n),
                               "h": np.nan, "i5": rng.normal(10, 5, 24 * n),
                               "par_h": rng.uniform(0, 500, 24 * n), "rg": rng.uniform(0, 300, 24 * n),
                               "rr": rng.exponential(0.2, 24 * n), "t": rng.normal(10, 5, 24 * n),
                               "u": rng.uniform(40, 100, 24 * n), "u8": 0.0, "u9": 0.0,
                               "vt": rng.uniform(0, 5, 24 * n), "vx": rng.uniform(0, 10, 24 * n)})
        if with_target:   # fraction mouillée de l'heure, 0 à 1 (format réel)
            hourly["h"] = np.clip((hourly["u"] - 80) / 20, 0, 1).round(1)
        hourly.to_csv(root / "hourly" / f"{sid}.csv", index=False, sep=sep)


@pytest.fixture
def kit(tmp_path):
    train = tmp_path / "train"
    test = tmp_path / "test"
    write_kit_dir(train, [(1, "StationA"), (2, "StationB"), (3, "Gruissan")],
                  pd.date_range("2023-12-25", "2024-01-05"))
    write_kit_dir(test, [(4, "StationD"), (5, "StationE")],
                  pd.date_range("2023-01-01", "2023-01-10"), with_target=False, sep=",")
    return train, test


def test_read_dir_columns(kit):
    raw = read_dir(kit[1], for_training=False)
    assert {"station_id", "station_name", "date", "altitude", "um", "rr", "dh"} <= set(raw.daily.columns)
    assert len(raw.daily) == 2 * 10
    assert {"station_id", "datetime", "date", "t"} <= set(raw.hourly.columns)
    assert len(raw.hourly) == 2 * 10 * 24


def test_training_drops_test_stations_and_years(kit):
    raw = read_dir(kit[0], for_training=True)
    for df in (raw.daily, raw.hourly):
        assert set(df["station_name"]) == {"StationA", "StationB"}
        assert set(df["date"].dt.year) == {2023}
    X, y = load_train(kit[0])
    assert len(X) == len(y) == 2 * 7 and "dh" not in X.columns


def test_blocks_interface(kit):
    def daily_mean_t(daily, hourly):
        m = hourly.groupby(["station_id", "date"])["t"].mean().rename("t_mean")
        return daily[["station_id", "date"]].join(m, on=["station_id", "date"])[["t_mean"]]

    X = load_test(kit[1], blocks=[daily_mean_t])
    assert X["t_mean"].notna().all()

    def bad(daily, hourly):
        return pd.DataFrame({"um": daily["um"]})

    with pytest.raises(ValueError):
        load_test(kit[1], blocks=[bad])


def test_end_to_end_predict_format(kit):
    out = Model().fit(str(kit[0])).predict(str(kit[1]))
    assert list(out.columns) == ["station_id", "date", "dh"]
    assert len(out) == 2 * 10
    assert out["dh"].between(0, 24).all()
    assert not out.duplicated(["station_id", "date"]).any()
    assert out["date"].iloc[0] == "2023-01-01"


def test_hourly_hour_24_stays_on_its_day(kit):
    raw = read_dir(kit[1], for_training=False)
    last = raw.hourly[raw.hourly["heure"] == 24].iloc[0]
    assert last["date"] == pd.Timestamp("2023-01-01")
    assert last["datetime"] == pd.Timestamp("2023-01-02 00:00")


def test_target_weights_only_in_fit(kit, monkeypatch):
    calls = []

    def nettoyage(daily, hourly):
        calls.append((len(daily), "dh" in daily.columns, "h" in hourly.columns))
        poids = pd.Series(1.0, index=daily.index)
        poids.iloc[:5] = 0.0                      # 5 jours retirés
        corrige = pd.Series(np.nan, index=daily.index)
        corrige.iloc[5:8] = 12.0                  # 3 jours corrigés
        return poids, corrige

    monkeypatch.setattr(Model, "TARGET_WEIGHTS", [("use_nettoyage", nettoyage)])
    model = Model(use_melange_as1=False, n_graines=1).fit(str(kit[0]))
    assert calls == [(2 * 7, True, True)]         # stations et années de test déjà retirées
    model.predict(str(kit[1]))
    assert len(calls) == 1                        # jamais appelé dans predict

    model_off = Model(n_graines=1)
    model_off.use_nettoyage = False
    model_off.fit(str(kit[0]))
    assert len(calls) == 1                        # booléen à False : désactivé


def test_target_weights_in_each_cv_fold(tmp_path, monkeypatch):
    from src.cv import run_cv
    train = tmp_path / "train"
    write_kit_dir(train, [(i, f"S{i}") for i in range(1, 5)], pd.date_range("2022-01-01", "2022-01-31"))
    seen = []

    def nettoyage(daily, hourly):
        seen.append(set(daily["station_id"]))
        return pd.Series(1.0, index=daily.index), None

    monkeypatch.setattr(Model, "TARGET_WEIGHTS", [("use_nettoyage", nettoyage)])
    run_cv(str(train), {"n_graines": 1, "use_melange_as1": False}, n_splits=2, sans_outremer=False)
    assert len(seen) == 2 and all(len(s) == 2 for s in seen)   # seulement les stations du pli


def test_mae_par_climat(tmp_path):
    from src.cv import mae_par_climat
    csv = tmp_path / "climats.csv"
    pd.DataFrame({"station_id": ["1", "2", "3", "4"], "type_climat": [8, 8, 3, None]}).to_csv(csv, index=False)
    sid = pd.Series([1, 1, 2, 3, 4])
    err = pd.Series([1.0, 3.0, 4.0, 6.0, 100.0])
    res = mae_par_climat(sid, err, csv)
    assert res["mae_by_climate"] == {"T3": 6.0, "T8": 8 / 3, "sans_type": 100.0} or \
        res["mae_by_climate"] == {"T3": 6.0, "T8": round(8 / 3, 3), "sans_type": 100.0}
    assert res["mae_climate_mean"] == round((6.0 + 8 / 3) / 2, 3)   # sans_type hors moyenne
    assert res["stations_by_climate"] == {"T3": 1, "T8": 2, "sans_type": 1}


def test_run_cv_annees_val_et_graines(tmp_path):
    from src.cv import run_cv
    train = tmp_path / "train"
    write_kit_dir(train, [(i, f"S{i}") for i in range(1, 5)], pd.date_range("2022-12-20", "2023-01-10"))
    res = run_cv(str(train), {}, n_splits=2, sans_outremer=False, annees_val=[2023], graine=0)
    assert res["n_rows"] == 4 * 10                       # seuls les jours de 2023 sont évalués
    assert res["annees_val"] == [2023] and res["graine"] == 0
    assert np.isfinite(res["mae"])


def test_hyperparametres_transmis_au_regresseur(kit):
    train, _ = kit
    m = Model(learning_rate=0.05, max_iter=7, max_leaf_nodes=15, min_samples_leaf=5,
              l2_regularization=1.0, max_features=0.5, early_stopping=False, n_graines=1).fit(str(train))
    p = m.regressor_.get_params()
    assert (p["learning_rate"], p["max_iter"], p["max_leaf_nodes"], p["min_samples_leaf"],
            p["l2_regularization"], p["max_features"], p["early_stopping"]) == (0.05, 7, 15, 5, 1.0, 0.5, False)
    assert m.regressor_.n_iter_ == 7
    assert Model().hyperparametres() == dict(          # défauts = réglage 1 de M5
        learning_rate=0.05, max_iter=400, max_leaf_nodes=127, min_samples_leaf=200,
        l2_regularization=1.0, max_features=0.7, early_stopping=False)


def test_reglage_tirages_et_jugement():
    from src.reglage import CANDIDATS, ESPACE, juger, tirages
    t = tirages(5, graine=0)
    n = 1 + len(CANDIDATS) + 5
    assert t[0] == {} and t[1:1 + len(CANDIDATS)] == CANDIDATS
    assert len(t) == n and len({str(sorted(x.items())) for x in t}) == n
    assert all(x[k] in ESPACE[k] for x in t[1 + len(CANDIDATS):] for k in ESPACE)
    assert t == tirages(5, graine=0)                   # reproductible

    def res(clim, types, an):
        return {"mae_climate_mean": clim, "mae_by_climate": {**types, "sans_type": 9.0}}, an
    types_ref = {f"T{i}": 3.0 for i in (1, 2, 3, 4, 5, 7, 8)}
    ref = {"fixe": res(3.30, types_ref, 0)[0], "graines": [{"mae_climate_mean": 3.30}] * 3,
           "annees": {"mae_climate_mean": 3.20}}
    mieux = {f"T{i}": 2.9 for i in (1, 2, 3, 4, 5, 7, 8)}
    cand = {"fixe": res(3.27, mieux, 0)[0], "graines": [{"mae_climate_mean": 3.27}] * 3,
            "annees": {"mae_climate_mean": 3.21}}
    assert juger(ref, cand)["retenu"] and juger(ref, cand)["types_en_gain"] == "7/7"
    cand["annees"] = {"mae_climate_mean": 3.25}        # recul de 0,05 h sur 2025 : rejeté
    assert not juger(ref, cand)["retenu"]
    cand["annees"] = {"mae_climate_mean": 3.20}
    cand["graines"] = [{"mae_climate_mean": 3.27}, {"mae_climate_mean": 3.29}, {"mae_climate_mean": 3.27}]
    assert not juger(ref, cand)["retenu"]              # gain < 0,05 non confirmé sur une graine


def test_reglage_bout_en_bout(tmp_path, monkeypatch):
    import json, sys
    from src import reglage
    train = tmp_path / "train"
    write_kit_dir(train, [(i, f"S{i}") for i in range(1, 7)], pd.date_range("2022-12-15", "2023-01-15"))
    out = tmp_path / "r.jsonl"
    monkeypatch.setattr(reglage, "ESPACE", {"max_iter": [5, 10], "max_leaf_nodes": [7, 15]})
    monkeypatch.setattr(reglage, "ANNEES_VAL", [2023])
    monkeypatch.setattr(reglage, "CANDIDATS", [])   # pas de 2025 dans ces données synthétiques
    argv = ["reglage", "--train", str(train), "--essais", "2", "--confirmer", "1",
            "--n-splits", "3", "--out", str(out), "--params", '{"use_horaire": false}']
    monkeypatch.setattr(sys, "argv", argv)
    reglage.main()
    lignes = out.read_text(encoding="utf-8").splitlines()
    assert len(lignes) == 3 and json.loads(lignes[0])["hp"] == {}
    reglage.main()                                     # reprise : rien n'est recalculé
    assert len(out.read_text(encoding="utf-8").splitlines()) == 3


def test_horaire_decalages_ne_traversent_pas_les_trous():
    from src.horaire import table
    t = pd.date_range("2023-12-31 01:00", periods=3, freq="h").append(
        pd.date_range("2025-01-01 01:00", periods=3, freq="h"))
    hourly = pd.DataFrame({"station_id": 1, "datetime": t, "date": t.normalize(),
                           "u": [91.0, 92, 93, 50, 60, 70], "t": 10.0, "rr": [1.0, 1, 1, 0, 0, 0], "h": 0.5})
    jours = pd.DataFrame({"station_id": 1, "date": t.normalize().unique(), "altitude": 10.0})
    x = table(hourly, jours)
    assert np.isnan(x["u_m1"].iloc[3])                 # 2025-01-01 01:00 ne lit pas 2023-12-31
    assert x["u_m1"].iloc[4] == 50 and x["rr_3h"].iloc[3] == 0 and x["rr_3h"].iloc[2] == 3


def test_horaire_prediction_n_utilise_pas_h(kit):
    from src.data import add_blocks, read_dir
    train, _ = kit
    m = Model().fit(str(train))
    raw = read_dir(train, for_training=False)
    X = add_blocks(raw, m._blocks()).drop(columns=["dh"])
    p1 = m.predict_frame(X, hourly=raw.hourly)
    brouille = raw.hourly.assign(h=np.random.default_rng(1).uniform(0, 1, len(raw.hourly)))
    p2 = m.predict_frame(X, hourly=brouille)
    assert np.allclose(p1, p2)                         # h (vide en test) n'entre pas en prédiction


def test_horaire_hors_pli_et_valeurs_aberrantes(tmp_path):
    from src.data import read_dir
    from src.horaire import ModeleHoraire
    train = tmp_path / "train"
    write_kit_dir(train, [(i, f"S{i}") for i in range(1, 6)], pd.date_range("2022-01-01", "2022-01-20"))
    raw = read_dir(train, for_training=True)
    hourly = raw.hourly.copy()
    hourly.loc[hourly.index[:5], "h"] = 15.0           # valeurs aberrantes > 1 : écartées
    mh = ModeleHoraire(n_plis=5)
    var = mh.fit_hors_pli(hourly, raw.daily)
    assert set(var.columns) == {"hor_somme", "hor_moy24", "hor_n", "hor_n05", "hor_max"}
    assert len(var) == len(raw.daily) and var["hor_somme"].between(0, 24).all()
    assert (var["hor_n"] == 24).all()
    # hors pli : la variable d'un jour d'entraînement ne dépend pas des h de sa propre station
    h2 = hourly.copy()
    h2.loc[h2["station_id"] == 1, "h"] = 1.0
    var2 = ModeleHoraire(n_plis=5).fit_hors_pli(h2, raw.daily)
    st1 = var.index.get_level_values("station_id") == 1
    assert np.allclose(var.loc[st1, "hor_somme"], var2.loc[st1, "hor_somme"])


def test_horaire_extremes(tmp_path):
    from src.data import read_dir
    from src.horaire import ModeleHoraire, joindre
    train = tmp_path / "train"
    write_kit_dir(train, [(i, f"S{i}") for i in range(1, 6)], pd.date_range("2022-01-01", "2022-01-10"))
    raw = read_dir(train, for_training=True)
    mh = ModeleHoraire(n_plis=5)
    var = mh.fit_hors_pli(raw.hourly, raw.daily)
    assert set(var.columns) == {"hor_somme", "hor_moy24", "hor_n", "hor_n05", "hor_max"}
    assert var["hor_n05"].between(0, var["hor_n"]).all() and var["hor_max"].between(0, 1).all()
    pred = mh.variables(raw.hourly.drop(columns=["h"]), raw.daily)
    X = joindre(raw.daily, pred)
    assert X[["hor_n05", "hor_max"]].notna().all().all()


def test_outremer_exclu_du_fit_seulement(tmp_path, monkeypatch):
    from src.data import read_dir
    train = tmp_path / "train"
    write_kit_dir(train, [(i, f"S{i}") for i in range(1, 5)], pd.date_range("2022-01-01", "2022-01-10"))
    s = pd.read_csv(train / "stations.csv"); s.loc[s.station_id == 4, "longitude"] = -61.0
    s.to_csv(train / "stations.csv", index=False)
    vus = []
    from sklearn.ensemble import HistGradientBoostingRegressor
    fit_orig = HistGradientBoostingRegressor.fit
    monkeypatch.setattr(HistGradientBoostingRegressor, "fit",
                        lambda self, X, y, **kw: vus.append(len(X)) or fit_orig(self, X, y, **kw))
    Model(use_horaire=False, use_deux_etages=False, use_melange_as1=False, n_graines=1).fit(str(train))
    monkeypatch.setattr("src.model.OUTREMER_MAX_LONGITUDE", -1e9)   # seuil neutralisé
    Model(use_horaire=False, use_deux_etages=False, use_melange_as1=False, n_graines=1).fit(str(train))
    monkeypatch.setattr("src.model.OUTREMER_MAX_LONGITUDE", -30.0)
    assert vus == [30, 40]                             # 3 stations x 10 jours, puis 4 x 10
    raw = read_dir(train, for_training=False)
    m = Model(use_horaire=False).fit(str(train))
    pred = m.predict(str(train))
    assert len(pred) == 40 and pred["dh"].notna().all()   # l'outre-mer reste prédit
