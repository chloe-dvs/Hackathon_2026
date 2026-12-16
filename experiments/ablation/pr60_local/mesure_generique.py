"""Mesure locale générique (Mac, sans GPU) : python mesure_generique.py <racine> <nom> <mode> '<params json>'.
Variante de mesure.py ; pistes de la file T4 sur D1 allégé : référence, use_penman_cale, use_synop.

    python mesure.py <racine du code> <config> <mode>   (config : ref|penman|synop ; mode : fixe|2025|2023)
D1 allégé = sans horaire, ensemble ni réseau (trop lents sans GPU), use_rupture_continue=False comme D1.
Sortie JSON : MAE moyenne par climat, par climat, sous-score 2019-2025, MAE par année (2022 à part).
"""
import json, sys, time
from pathlib import Path
racine, config, mode, params_json = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, racine)
import numpy as np, pandas as pd
from src import cv
from src.model import Model
from src.validation import station_cv

DEPOT = Path(__file__).resolve().parents[3]  # racine du dépôt (données Kaggle dans data/raw)
params = json.loads(params_json)
retirer = params.pop("_retirer", [])  # colonnes retirées après préparation (ablation lat/lon)
externe = None
annees_val = None if mode == "fixe" else [int(mode)]
t0 = time.time()
import inspect
_args = [str(DEPOT / "data/raw/kaggle/train"), params, True, externe]
df, hourly = cv.preparer(*_args[:len(inspect.signature(cv.preparer).parameters)])  # anciennes versions : pas d'external_dir
if retirer:
    df = df.drop(columns=retirer, errors="ignore")
    hourly = hourly.drop(columns=retirer, errors="ignore") if hourly is not None else None
res = station_cv(df, lambda: Model(**params), target_col="dh", date_col="date", station_col="station_id",
                 station_name_col="station_name", n_splits=5, hourly=hourly, annees_val=annees_val)
oof = res.pop("oof")
pd.DataFrame({"station_id": df["station_id"], "date": df["date"], "dh": df["dh"], "pred": oof}).dropna(subset=["pred"]) \
    .to_csv(Path(__file__).parent / f"{config}-{mode}-oof.csv.gz", index=False)
err = pd.Series(np.abs(oof - df["dh"].to_numpy()))
ok = err.notna().to_numpy()
d, e = df[ok].reset_index(drop=True), err[ok].reset_index(drop=True)
out = {"config": config, "mode": mode, "params": params, "mae": round(float(e.mean()), 4)}
out.update(cv.mae_par_climat(d["station_id"], e))
an = pd.to_datetime(d["date"]).dt.year.to_numpy()
rec = an >= 2019
out["sous_score_2019_2025"] = cv.mae_par_climat(d.loc[rec, "station_id"].reset_index(drop=True), e[rec].reset_index(drop=True))["mae_climate_mean"]
out["mae_climate_mean_par_annee"] = {int(a): cv.mae_par_climat(d.loc[an == a, "station_id"].reset_index(drop=True), e[an == a].reset_index(drop=True))["mae_climate_mean"] for a in sorted(set(an))}
sig = pd.Series(oof - df["dh"].to_numpy())[ok].reset_index(drop=True)
out["biais_par_annee"] = {int(a): round(float(sig[an == a].mean()), 3) for a in sorted(set(an))}  # préd. - vérité
out["dh_moyen_par_annee"] = {int(a): round(float(d.loc[an == a, "dh"].mean()), 2) for a in sorted(set(an))}
out["retirer"] = retirer
out["secondes"] = round(time.time() - t0, 1)
print(json.dumps(out, indent=1, ensure_ascii=False))
