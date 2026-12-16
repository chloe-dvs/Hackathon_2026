"""Mesure locale (Mac, sans GPU) des pistes de la PR #60 sur D1 allégé : référence, use_penman_cale, use_synop.

    python mesure.py <racine du code> <config> <mode>   (config : ref|penman|synop ; mode : fixe|2025|2023)
D1 allégé = sans horaire, ensemble ni réseau (trop lents sans GPU), use_rupture_continue=False comme D1.
Sortie JSON : MAE moyenne par climat, par climat, sous-score 2019-2025, MAE par année (2022 à part).
"""
import json, sys, time
from pathlib import Path
racine, config, mode = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, racine)
import numpy as np, pandas as pd
from src import cv
from src.model import Model
from src.validation import station_cv

DEPOT = Path(__file__).resolve().parents[3]  # racine du dépôt (données Kaggle dans data/raw)
BASE = {"use_horaire": False, "use_ensemble": False, "use_reseau_horaire": False, "use_rupture_continue": False,
        "use_penman_cale": False, "use_synop": False}
params = dict(BASE, **({"use_penman_cale": True} if config == "penman" else {"use_synop": True} if config == "synop" else {}))
externe = str(DEPOT / "data/external") if config == "synop" else None
annees_val = None if mode == "fixe" else [int(mode)]
t0 = time.time()
df, hourly = cv.preparer(str(DEPOT / "data/raw/kaggle/train"), params, True, externe)
res = station_cv(df, lambda: Model(**params), target_col="dh", date_col="date", station_col="station_id",
                 station_name_col="station_name", n_splits=5, hourly=hourly, annees_val=annees_val)
err = pd.Series(np.abs(res.pop("oof") - df["dh"].to_numpy()))
ok = err.notna().to_numpy()
d, e = df[ok].reset_index(drop=True), err[ok].reset_index(drop=True)
out = {"config": config, "mode": mode, "params": params, "mae": round(float(e.mean()), 4)}
out.update(cv.mae_par_climat(d["station_id"], e))
an = pd.to_datetime(d["date"]).dt.year.to_numpy()
rec = an >= 2019
out["sous_score_2019_2025"] = cv.mae_par_climat(d.loc[rec, "station_id"].reset_index(drop=True), e[rec].reset_index(drop=True))["mae_climate_mean"]
out["mae_climate_mean_par_annee"] = {int(a): cv.mae_par_climat(d.loc[an == a, "station_id"].reset_index(drop=True), e[an == a].reset_index(drop=True))["mae_climate_mean"] for a in sorted(set(an))}
out["secondes"] = round(time.time() - t0, 1)
print(json.dumps(out, indent=1, ensure_ascii=False))
