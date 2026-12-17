"""Tests sur données synthétiques (aucune donnée réelle)."""

import numpy as np
import pandas as pd
import pytest

from src.model import Model
from src.rules import allowed_for_training, assert_training_allowed, is_test_station
from src.validation import station_cv


# Ces tests n'ont pas de données horaires : blocs horaires et nettoyage désactivés.
SANS_HORAIRE = {k: False for k in ("use_humidite", "use_rosee", "use_pluie", "use_nuit", "use_veille", "use_nettoyage", "use_horaire", "use_penman", "use_reseau_horaire", "use_transitions", "use_melange_as1")}


def make_data(stations=("StationA", "StationB", "StationC", "StationD", "StationE"), years=(2019, 2020)):
    rng = np.random.default_rng(0)
    rows = []
    for i, s in enumerate(stations):
        for d in pd.date_range(f"{years[0]}-01-01", f"{years[-1]}-12-31"):
            rh = rng.uniform(40, 100)
            rows.append({"station_id": i, "station_name": s, "date": d,
                         "climate": f"c{i % 2}", "rh": rh, "rain": rng.exponential(1)})
    df = pd.DataFrame(rows)
    df["lwd"] = np.clip((df["rh"] - 70) / 30 * 24 + df["rain"], 0, 24)
    return df


def test_is_test_station_variants():
    assert is_test_station("Avignon")
    assert is_test_station("CHAUX DES PRES")
    assert is_test_station("Saint-Laurent-de-la-Prée INRAE")
    assert not is_test_station("Avignonet")
    assert not is_test_station("StationA")


def test_filters_remove_forbidden_rows():
    df = make_data(stations=("StationA", "Gruissan"), years=(2023, 2024))
    ok = allowed_for_training(df, "date", "station_name")
    assert set(ok["station_name"]) == {"StationA"}
    assert set(pd.to_datetime(ok["date"]).dt.year) == {2023}
    with pytest.raises(ValueError):
        assert_training_allowed(df, "date", "station_name")
    assert_training_allowed(ok, "date", "station_name")


def test_model_refuses_forbidden_data():
    df = make_data(stations=("StationA", "Le Rheu"))
    with pytest.raises(ValueError):
        Model(**SANS_HORAIRE).fit_frame(df.drop(columns=["lwd"]), df["lwd"])


def test_model_predictions_in_range_and_cv_runs():
    df = make_data()
    res = station_cv(df,
                     lambda: Model(**SANS_HORAIRE), "lwd", "date", "station_id", "station_name", climate_col="climate")
    assert 0 <= res["mae"] < 24
    assert set(res["mae_by_climate"]) == {"c0", "c1"}
    preds = Model(**SANS_HORAIRE).fit_frame(df.drop(columns=["lwd"]), df["lwd"]).predict_frame(df.drop(columns=["lwd"]))
    assert preds.min() >= 0 and preds.max() <= 24


def test_kit_interface_signature():
    import inspect
    fit_params = inspect.signature(Model.fit).parameters
    pred_params = inspect.signature(Model.predict).parameters
    assert list(fit_params) == ["self", "train_dir", "external_dir"]
    assert list(pred_params) == ["self", "test_dir", "external_dir"]
    assert fit_params["external_dir"].default is None and pred_params["external_dir"].default is None


def test_predict_output_format(monkeypatch):
    import src.model as m
    df = make_data()
    from src.data import RawData
    raw = RawData(daily=df.rename(columns={"lwd": "dh"}), hourly=pd.DataFrame())
    monkeypatch.setattr(m, "read_dir", lambda d, for_training: raw)
    monkeypatch.setattr(m, "load_test", lambda d, e=None, b=(): df.drop(columns=["lwd"]))
    model = m.Model(**SANS_HORAIRE).fit("train")
    assert model.fit("train") is model
    out = model.predict("test")
    assert list(out.columns) == ["station_id", "date", "dh"]
    assert len(out) == len(df) and out["dh"].between(0, 24).all()


class _Espion:
    """Modèle factice qui note les lignes vues en fit et en predict."""
    vus: list = []

    def fit_frame(self, X, y, **kw):
        self.vus.append(("fit", X["date"].dt.year.unique().tolist(), set(X["station_id"])))
        return self

    def predict_frame(self, X, **kw):
        self.vus.append(("predict", X["date"].dt.year.unique().tolist(), set(X["station_id"])))
        return np.full(len(X), 5.0)


def test_cv_annees_val_retire_l_annee_du_fit_et_n_evalue_qu_elle():
    df = make_data(years=(2019, 2020))
    _Espion.vus = []
    res = station_cv(df, _Espion, "lwd", "date", "station_id", "station_name", n_splits=5, annees_val=[2020])
    fits = [v for v in _Espion.vus if v[0] == "fit"]
    preds = [v for v in _Espion.vus if v[0] == "predict"]
    assert len(fits) == 5 and all(v[1] == [2019] for v in fits)          # 2020 jamais vu en fit
    assert all(v[1] == [2020] for v in preds)                            # seul 2020 est évalué
    for f, p in zip(fits, preds):
        assert not f[2] & p[2]                                           # stations exclues du fit
    oof = res["oof"]
    en_2020 = (df["date"].dt.year == 2020).to_numpy()
    assert np.isnan(oof[~en_2020]).all() and not np.isnan(oof[en_2020]).any()
    attendu = np.abs(5.0 - df.loc[en_2020, "lwd"]).mean()
    assert res["mae"] == pytest.approx(attendu)


def test_cv_graine_change_la_partition_des_stations():
    df = make_data(stations=tuple(f"S{i}" for i in range(10)), years=(2019,))
    partitions = []
    for g in (None, 0, 1):
        _Espion.vus = []
        station_cv(df, _Espion, "lwd", "date", "station_id", "station_name", n_splits=5, graine=g)
        partitions.append(sorted(sorted(v[2]) for v in _Espion.vus if v[0] == "predict"))
    assert all(sum(len(s) for s in p) == 10 for p in partitions)         # chaque station validée une fois
    assert len({str(p) for p in partitions}) > 1                         # partitions différentes
