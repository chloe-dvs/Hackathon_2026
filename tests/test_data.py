"""Tests de src/data.py sur des dossiers synthétiques au format du kit.

Les noms de colonnes météo sont inventés (les en-têtes INRAE réels seront vérifiés sur sample/).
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
    rows = [{"id": sid, "name": name, "altitude": 100 + sid, "longitude": 2.0, "latitude": 45.0}
            for sid, name in stations]
    pd.DataFrame(rows).to_csv(root / "stations.csv", index=False)
    for sid, _ in stations:
        n = len(days)
        rh = rng.uniform(40, 100, n)
        daily = pd.DataFrame({"DATE": days.strftime("%Y-%m-%d"), "UM": rh, "RR": rng.exponential(1, n)})
        daily["dh"] = np.clip((rh - 70) / 30 * 24, 0, 24) if with_target else np.nan
        daily.to_csv(root / "daily" / f"{sid}.csv", index=False, sep=sep)
        hours = pd.date_range(days[0], days[-1] + pd.Timedelta(hours=23), freq="h")
        hourly = pd.DataFrame({"DATE": hours.strftime("%Y-%m-%d %H:%M"),
                               "T": rng.normal(10, 5, len(hours)), "h": np.nan})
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
    assert {"station_id", "station_name", "date", "altitude", "UM", "RR", "dh"} <= set(raw.daily.columns)
    assert len(raw.daily) == 2 * 10
    assert {"station_id", "datetime", "date", "T"} <= set(raw.hourly.columns)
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
        m = hourly.groupby(["station_id", "date"])["T"].mean().rename("t_mean")
        return daily[["station_id", "date"]].join(m, on=["station_id", "date"])[["t_mean"]]

    X = load_test(kit[1], blocks=[daily_mean_t])
    assert X["t_mean"].notna().all()

    def bad(daily, hourly):
        return pd.DataFrame({"UM": daily["UM"]})

    with pytest.raises(ValueError):
        load_test(kit[1], blocks=[bad])


def test_end_to_end_predict_format(kit):
    out = Model().fit(str(kit[0])).predict(str(kit[1]))
    assert list(out.columns) == ["station_id", "date", "dh"]
    assert len(out) == 2 * 10
    assert out["dh"].between(0, 24).all()
    assert not out.duplicated(["station_id", "date"]).any()
