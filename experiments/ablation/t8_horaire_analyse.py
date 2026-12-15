"""Analyse du recul de use_horaire sur T8 à partir de experiments/ablation/t8_horaire/oof.parquet."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

racine = Path(__file__).resolve().parents[2]
f = racine / "experiments/ablation/t8_horaire" / (sys.argv[1] if len(sys.argv) > 1 else "oof.parquet")
d = pd.read_parquet(f)
lignes = (racine / "docs/recherche/types_climat_joly2010.csv").read_text(encoding="utf-8").splitlines()[1:]
typ = {l.split(",")[0].strip(): l.split(",")[1].strip() for l in lignes if l.strip()}
d["type"] = d["station_id"].astype(str).map(typ).map(lambda c: f"T{int(float(c))}" if str(c).replace(".", "").isdigit() else "sans")
d["e_avec"] = (d.pred_avec - d.dh).abs(); d["e_sans"] = (d.pred_sans - d.dh).abs()
d["delta"] = d.e_avec - d.e_sans
d["mois"] = pd.to_datetime(d["date"]).dt.month
d["an"] = pd.to_datetime(d["date"]).dt.year
d["regime"] = pd.cut(d.dh, [-0.1, 0, 6, 18, 24], labels=["sec (0)", "court (0-6]", "moyen (6-18]", "long (18-24]"])
print("Δ MAE (avec − sans horaire) par type :")
print(d.groupby("type").agg(n=("delta", "size"), mae_sans=("e_sans", "mean"), mae_avec=("e_avec", "mean"), delta=("delta", "mean")).round(3).to_string())
t8 = d[d.type == "T8"]
print("\nT8 par station :")
print(t8.groupby("station_name").agg(n=("delta", "size"), mae_sans=("e_sans", "mean"), delta=("delta", "mean"),
      biais_avec=("pred_avec", lambda s: (s - t8.loc[s.index, "dh"]).mean()),
      biais_sans=("pred_sans", lambda s: (s - t8.loc[s.index, "dh"]).mean())).round(3).sort_values("delta").to_string())
for col in ["regime", "mois", "an"]:
    g = t8.groupby(col, observed=True).agg(n=("delta", "size"), delta=("delta", "mean"),
        biais_avec=("pred_avec", lambda s: (s - t8.loc[s.index, "dh"]).mean()),
        biais_sans=("pred_sans", lambda s: (s - t8.loc[s.index, "dh"]).mean()))
    g["part_du_recul"] = (g.n * g.delta / (t8.delta.sum())).round(2)
    print(f"\nT8 par {col} :"); print(g.round(3).to_string())
print("\nT8 hors T8 : écart moyen pred_avec − pred_sans :", round((t8.pred_avec - t8.pred_sans).mean(), 3),
      "| autres types :", round((d[d.type != "T8"].pred_avec - d[d.type != "T8"].pred_sans).mean(), 3))
