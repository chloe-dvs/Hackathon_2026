"""Variante de mesure_generique.py : ajoute des variables de gel (heures t <= 0, givre probable) avant la CV.
Mesure locale générique (Mac, sans GPU) : python mesure_generique.py <racine> <nom> <mode> '<params json>'.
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
retirer = params.pop("_retirer", [])
gel = params.pop("_gel", False)
poids_station = params.pop("_poids_station", False)  # chaque station pèse autant dans fit
externe = None
annees_val = None if mode == "fixe" else [int(mode)]
t0 = time.time()
import inspect
_args = [str(DEPOT / "data/raw/kaggle/train"), params, True, externe]
df, hourly = cv.preparer(*_args[:len(inspect.signature(cv.preparer).parameters)])  # anciennes versions : pas d'external_dir
def variables_gel(df, hourly):
    """Par station et jour, depuis les mesures horaires standard (aucune donnée de test, rien d'appris) :
    heures avec t <= 0, heures de givre probable (t <= 0 et u >= 95), heures avec surface i5 <= 0 et u >= 95."""
    h = hourly.copy()
    jour = "date" if "date" in h.columns else "date_j"
    h["_gel"] = (h["t"] <= 0).astype(float)
    h["_givre"] = ((h["t"] <= 0) & (h["u"] >= 95)).astype(float)
    h["_givre_surf"] = ((h["i5"] <= 0) & (h["u"] >= 95)).astype(float)
    g = h.groupby(["station_id", jour])[["_gel", "_givre", "_givre_surf"]].sum().reset_index()
    g = g.rename(columns={jour: "date", "_gel": "gel_h", "_givre": "givre_h", "_givre_surf": "givre_surf_h"})
    g["date"] = pd.to_datetime(g["date"])
    d = df.assign(_date=pd.to_datetime(df["date"]))
    out = d.merge(g.rename(columns={"date": "_date"}), on=["station_id", "_date"], how="left").drop(columns="_date")
    out.index = df.index
    return out


if poids_station:
    import src.model as _M
    _stations = df.dropna(subset=["dh"]).reset_index(drop=True)["station_id"]   # index de station_cv
    _fit = _M.DeuxTemps.fit
    def _fit_pondere(self, X, y, sample_weight=None):
        st = _stations.loc[X.index].to_numpy()
        n = pd.Series(st).map(pd.Series(st).value_counts()).to_numpy(dtype=float)
        w = (1.0 / n) * len(st) / len(set(st))
        if sample_weight is not None:
            w = w * np.asarray(sample_weight, dtype=float)
        return _fit(self, X, y, sample_weight=w)
    _M.DeuxTemps.fit = _fit_pondere
if gel:
    df = variables_gel(df, hourly)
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
