"""Validation par station sur un train_dir du kit, et fichier de soumission Kaggle.

    python -m src.cv --train <train_dir> [--params '{"x": false}'] [--sans-outremer]
                     [--test <test_dir> --sample-submission <sample_submission.csv> --out <soumission.csv>]

- CV : GroupKFold par station (docs/WORKFLOW.md), MAE globale, par pli et par station.
- Temps : durée d'un fit complet sur train_dir (budget de 6 h).
- Soumission : fit sur tout train_dir, predict sur test_dir, puis colonnes du sample_submission
  (id = <station_id>_<date>, dh). Toutes les lignes du sample_submission doivent être couvertes.
"""

from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd

from .data import TARGET, add_blocks, read_dir
from .model import Model
from .validation import station_cv

OUTREMER_MAX_LONGITUDE = -30.0  # Guyane et Guadeloupe : longitude < -30


def run_cv(train_dir: str, params: dict, n_splits: int, sans_outremer: bool) -> dict:
    model = Model(**params)
    raw = read_dir(train_dir, for_training=True)
    df = add_blocks(raw, model._blocks()).dropna(subset=[TARGET]).reset_index(drop=True)
    if sans_outremer and "longitude" in df.columns:
        df = df[df["longitude"] > OUTREMER_MAX_LONGITUDE].reset_index(drop=True)
    res = station_cv(df, lambda: Model(**params), target_col="dh", date_col="date",
                     station_col="station_id", station_name_col="station_name", n_splits=n_splits,
                     hourly=raw.hourly)
    err = pd.Series(np.abs(res["oof"] - df["dh"].to_numpy()))
    res["mae_by_station"] = err.groupby(df["station_name"].to_numpy()).mean().round(3).to_dict()
    res["n_rows"], res["n_stations"] = len(df), int(df["station_id"].nunique())
    del res["oof"]
    return res


def make_submission(train_dir: str, test_dir: str, sample_path: str, out: str, params: dict) -> float:
    t0 = time.time()
    model = Model(**params).fit(train_dir)
    fit_seconds = time.time() - t0
    pred = model.predict(test_dir)
    pred["id"] = pred["station_id"].astype(str) + "_" + pred["date"].astype(str)
    sample = pd.read_csv(sample_path, dtype={"id": str})
    sub = sample[["id"]].merge(pred[["id", "dh"]], on="id", how="left")
    missing = int(sub["dh"].isna().sum())
    if missing:
        raise ValueError(f"{missing} lignes du sample_submission sans prédiction, ex. {sub[sub.dh.isna()].id.head(3).tolist()}")
    sub.to_csv(out, index=False)
    return fit_seconds


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True)
    ap.add_argument("--params", default="{}")
    ap.add_argument("--n-splits", type=int, default=5)
    ap.add_argument("--sans-outremer", action="store_true")
    ap.add_argument("--test")
    ap.add_argument("--sample-submission")
    ap.add_argument("--out", default="soumission.csv")
    a = ap.parse_args()
    params = json.loads(a.params)

    res = run_cv(a.train, params, a.n_splits, a.sans_outremer)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    if a.test:
        fit_s = make_submission(a.train, a.test, a.sample_submission, a.out, params)
        print(f"fit complet : {fit_s:.0f} s ; soumission écrite dans {a.out}")


if __name__ == "__main__":
    main()
