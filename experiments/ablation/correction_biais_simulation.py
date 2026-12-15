"""Correction du biais par groupe (piste M7) : simulation sur les OOF de M6 (experiments/ablation/t8_horaire/oof.parquet).

La correction est apprise sur les OOF des stations des autres plis, puis appliquée aux stations tenues à part.
Usage : python experiments/ablation/correction_biais_simulation.py ; sortie dans correction_biais_simulation.txt.
"""
import sys; sys.path.insert(0, ".")
import numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
from experiments.pistes_rejetees.correction_biais import CorrectionBiais
d = pd.read_parquet("experiments/ablation/t8_horaire/oof.parquet").reset_index(drop=True)
lignes = open("docs/recherche/types_climat_joly2010.csv", encoding="utf-8").read().splitlines()[1:]
typ = {l.split(",")[0].strip(): l.split(",")[1].strip() for l in lignes}
d["type"] = d.station_id.astype(str).map(typ)
d["an"] = pd.to_datetime(d.date).dt.year
def clim(e, m): 
    t = d.assign(e=e)[m & d.type.isin([str(i) for i in range(1, 9)])]
    return t.groupby("type").e.mean().mean()
for seuil in (0.0, 2.0):
  for k in (1, 3, 4, 6):
    for shrink in (0.0, 3.0):
        corr = d.pred_avec.to_numpy().copy()
        for tr, va in GroupKFold(5).split(d, groups=d.station_id):
            c = CorrectionBiais(n_groupes=k, retrecissement=shrink, seuil_h=seuil, variables=("u9", "tm", "rr")).fit(d.iloc[tr], d.pred_avec.iloc[tr], d.dh.iloc[tr])
            corr[va] = c.appliquer(d.iloc[va], d.pred_avec.iloc[va])
        corr = np.clip(corr, 0, 24)
        base, new = (d.pred_avec - d.dh).abs(), pd.Series(np.abs(corr - d.dh))
        print(f"seuil {seuil} k {k} retr {shrink} : Δ climat toutes années {clim(new,True)-clim(base,True):+.3f} | 2019-25 {clim(new,d.an>=2019)-clim(base,d.an>=2019):+.3f} | 2025 {clim(new,d.an==2025)-clim(base,d.an==2025):+.3f}")

print("--- oracle : groupes = types de Joly (impossible en test, borne haute)")
for seuil in (0.0, 2.0):
    for shrink in (0.0, 3.0):
        corr = d.pred_avec.to_numpy().copy()
        for tr, va in GroupKFold(5).split(d, groups=d.station_id):
            t = d.iloc[tr]; r = (t.dh - t.pred_avec).where(t.pred_avec > seuil)
            nst = t.groupby("type").station_id.nunique()
            dec = (r.groupby(t.type).median() * nst / (nst + shrink)).to_dict()
            v = d.iloc[va]; dd = v.type.map(dec).fillna(0).to_numpy()
            corr[va] = np.where(v.pred_avec > seuil, v.pred_avec + dd, v.pred_avec)
        corr = np.clip(corr, 0, 24)
        base, new = (d.pred_avec - d.dh).abs(), pd.Series(np.abs(corr - d.dh))
        print(f"seuil {seuil} retr {shrink} : Δ climat {clim(new,True)-clim(base,True):+.3f} | 2019-25 {clim(new,d.an>=2019)-clim(base,d.an>=2019):+.3f} | 2025 {clim(new,d.an==2025)-clim(base,d.an==2025):+.3f}")
