"""Validation par station sur un train_dir du kit, et fichier de soumission Kaggle.

    python -m src.cv --train <train_dir> [--params '{"x": false}'] [--sans-outremer]
                     [--annees-val 2025] [--graines 0,1,2]
                     [--test <test_dir> --sample-submission <sample_submission.csv> --out <soumission.csv>]

- CV : GroupKFold par station (docs/WORKFLOW.md), MAE globale, par pli, par station et par climat.
- --annees-val : pli « années » ; ces années sont retirées de l'entraînement et seules elles sont
  évaluées, sur les stations exclues (imite 2026). Critère J6 : ne pas reculer sur ce pli.
- --graines : une CV par partition aléatoire des stations, pour mesurer le bruit de la MAE par
  climat (écart-type entre partitions) ; sans cette option, partition fixe de GroupKFold.
- Temps : durée d'un fit complet sur train_dir (budget de 6 h).
- Soumission : fit sur tout train_dir, predict sur test_dir, puis colonnes du sample_submission
  (id = <station_id>_<date>, dh). Toutes les lignes du sample_submission doivent être couvertes.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .data import TARGET, add_blocks, read_dir
from .model import OUTREMER_MAX_LONGITUDE, Model  # Guyane et Guadeloupe : longitude < -30
from .validation import station_cv

# Typologie climatique (Joly et al. 2010) des stations d'entraînement, par Gemini-Bernadette
# (PR #15). Validation seulement : jamais utilisée comme variable du modèle.
CLIMATS_CSV = Path(__file__).resolve().parents[1] / "docs" / "recherche" / "types_climat_joly2010.csv"


def mae_par_climat(station_id: pd.Series, err: pd.Series, climats_csv: Path = CLIMATS_CSV) -> dict:
    """MAE par type climatique, puis moyenne des types (chaque climat pèse autant, comme sur Kaggle).

    Les stations sans type (incertaines, Corse, outre-mer) sont comptées à part, hors moyenne.
    """
    if not Path(climats_csv).exists():
        return {}
    # Lecture des deux premières colonnes seulement : la colonne « note » peut contenir des virgules.
    lignes = Path(climats_csv).read_text(encoding="utf-8").splitlines()[1:]
    typ = pd.Series({l.split(",")[0].strip(): pd.to_numeric(l.split(",")[1], errors="coerce")
                     for l in lignes if l.strip()})
    climat = station_id.astype(str).map(typ)
    climat = climat.map(lambda c: f"T{int(c)}" if pd.notna(c) else "sans_type")
    par_climat = err.groupby(climat.to_numpy()).mean()
    classes = par_climat.drop("sans_type", errors="ignore")
    return {
        "mae_by_climate": par_climat.round(3).to_dict(),
        "mae_climate_mean": round(float(classes.mean()), 3) if len(classes) else None,
        "stations_by_climate": station_id.groupby(climat.to_numpy()).nunique().to_dict(),
    }


def preparer(train_dir: str, params: dict, sans_outremer: bool = False,
             external_dir: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lit train_dir et calcule les blocs une seule fois (ils ne dépendent que des booléens use_*)."""
    modele = Model(**params)
    raw = modele.ecreter_hr(read_dir(train_dir, for_training=True))   # hr_plafond (D3), sans effet par défaut
    df = modele.ajouter_externes(add_blocks(raw, modele._blocks()), external_dir)
    df = df.dropna(subset=[TARGET]).reset_index(drop=True)
    if sans_outremer and "longitude" in df.columns:
        df = df[df["longitude"] > OUTREMER_MAX_LONGITUDE].reset_index(drop=True)
    return df, raw.hourly


def evaluer(df: pd.DataFrame, hourly: pd.DataFrame, params: dict, n_splits: int = 5,
            annees_val: list[int] | None = None, graine: int | None = None) -> dict:
    """CV par station de Model(**params) sur un df déjà préparé (MAE globale, par station, par climat)."""
    t0 = time.time()
    res = station_cv(df, lambda: Model(**params), target_col="dh", date_col="date",
                     station_col="station_id", station_name_col="station_name", n_splits=n_splits,
                     hourly=hourly, annees_val=annees_val, graine=graine)
    err = pd.Series(np.abs(res["oof"] - df["dh"].to_numpy()))
    evalue = err.notna().to_numpy()   # avec annees_val, seules ces années sont évaluées
    df, err = df[evalue].reset_index(drop=True), err[evalue].reset_index(drop=True)
    res["mae_by_station"] = err.groupby(df["station_name"].to_numpy()).mean().round(3).to_dict()
    res.update(mae_par_climat(df["station_id"], err))
    res["n_rows"], res["n_stations"] = len(df), int(df["station_id"].nunique())
    res["annees_val"], res["graine"] = annees_val, graine
    res["secondes_cv"] = round(time.time() - t0, 1)   # fit + predict des n_splits plis
    del res["oof"]
    return res


def run_cv(train_dir: str, params: dict, n_splits: int, sans_outremer: bool,
           annees_val: list[int] | None = None, graine: int | None = None,
           external_dir: str | None = None) -> dict:
    df, hourly = preparer(train_dir, params, sans_outremer, external_dir)
    return evaluer(df, hourly, params, n_splits, annees_val, graine)


def make_submission(train_dir: str, test_dir: str, sample_path: str, out: str, params: dict,
                    external_dir: str | None = None) -> float:
    t0 = time.time()
    model = Model(**params).fit(train_dir, external_dir)
    fit_seconds = time.time() - t0
    pred = model.predict(test_dir, external_dir)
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
    ap.add_argument("--annees-val", default="", help="ex. 2025 ou 2023,2025")
    ap.add_argument("--graines", default="", help="ex. 0,1,2 : une CV par partition aléatoire")
    ap.add_argument("--test")
    ap.add_argument("--sample-submission")
    ap.add_argument("--out", default="soumission.csv")
    ap.add_argument("--external", default=None, help="external_dir (sources de external_data.md)")
    a = ap.parse_args()
    params = json.loads(a.params)

    annees_val = [int(x) for x in a.annees_val.split(",") if x.strip()] or None
    graines = [int(x) for x in a.graines.split(",") if x.strip()]
    if graines:
        df, hourly = preparer(a.train, params, a.sans_outremer, a.external)   # blocs calculés une fois
        runs = [evaluer(df, hourly, params, a.n_splits, annees_val, g) for g in graines]
        clim = np.array([r["mae_climate_mean"] for r in runs], dtype=float)
        glob = np.array([r["mae"] for r in runs])
        res = {"graines": graines, "mae": glob.round(4).tolist(),
               "mae_climate_mean": clim.round(4).tolist(),
               "ecart_type_mae": round(float(glob.std(ddof=1)), 4) if len(runs) > 1 else None,
               "ecart_type_climate_mean": round(float(clim.std(ddof=1)), 4) if len(runs) > 1 else None,
               "par_graine": runs}
    else:
        res = run_cv(a.train, params, a.n_splits, a.sans_outremer, annees_val, external_dir=a.external)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    if a.test:
        fit_s = make_submission(a.train, a.test, a.sample_submission, a.out, params, a.external)
        print(f"fit complet : {fit_s:.0f} s ; soumission écrite dans {a.out}")
    # Sous Windows, Python peut planter en se fermant après un entraînement du réseau horaire sur GPU
    # (constaté sur le PC d'Antoine, 16/12) : on sort directement, les résultats étant déjà écrits.
    sys.stdout.flush()
    sys.stderr.flush()
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(-1), 0)
    os._exit(0)


if __name__ == "__main__":
    main()
