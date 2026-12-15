"""Recul de use_horaire sur T8 (piste M7, plan #42) : prédictions hors pli de M6 avec et sans horaire.

Usage : python experiments/ablation/t8_horaire.py <dossier train> [--annees-val 2025]
Écrit experiments/ablation/t8_horaire/oof[_2025].parquet : station_id, station_name, date, dh,
pred_avec, pred_sans (même partition des stations, même graine), plus les colonnes utiles à
l'analyse (u9, rr, tm, mois). use_regime_capteur est coupé, comme M6 en attendant sa mesure.
Analyse : experiments/ablation/t8_horaire_analyse.py.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402

from src.cv import preparer  # noqa: E402
from src.model import Model  # noqa: E402
from src.validation import station_cv  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("train")
ap.add_argument("--annees-val", default="")
a = ap.parse_args()
annees = [int(x) for x in a.annees_val.split(",") if x.strip()] or None

base = {"use_regime_capteur": False}
# Les blocs ne dépendent pas de use_horaire (modèle appris dans fit) : un seul préparer.
df, hourly = preparer(a.train, base, sans_outremer=True)
sortie = df[["station_id", "station_name", "date", "dh", "u9", "rr", "tm"]].copy()
for nom, params in (("avec", {**base, "use_horaire": True}), ("sans", {**base, "use_horaire": False})):
    res = station_cv(df, lambda p=params: Model(**p), target_col="dh", date_col="date",
                     station_col="station_id", station_name_col="station_name", n_splits=5,
                     hourly=hourly, annees_val=annees)
    sortie[f"pred_{nom}"] = res["oof"]
    print(nom, "fait", flush=True)
dossier = Path(__file__).parent / "t8_horaire"
dossier.mkdir(exist_ok=True)
sortie.to_parquet(dossier / f"oof{'_' + a.annees_val if annees else ''}.parquet")
print("écrit", dossier)
