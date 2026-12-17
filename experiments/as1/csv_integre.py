"""CSV de soumission de la version intégrée d'AS1 : Model(D3 + use_transitions), sans CV.

    python -m experiments.as1.csv_integre --train <train_dir> --test <test_dir>
           --sample-submission <sample_submission.csv> [--graines 3] [--poids 0.5]
           [--params '{"cle": valeur}'] [--out soumissions_locales/AS1_integre_3g.csv]

Écrit aussi <out sans .csv>_composantes.csv (id, journalier, tr_med : moyennes des graines du modèle
journalier seul et de la médiane d'AS1), pour changer le poids du mélange sans réentraîner :
dh = (1 - w) x journalier + w x tr_med (journalier seul si tr_med manque), borné à [0, 24].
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

from src import transitions
from src.data import TARGET, add_blocks, read_dir
from src.model import MAX_HOURS, Model

D3 = {"use_rupture_continue": False, "use_glissant": False, "n_graines": 3, "reseau_canaux_d1": True}


def composantes(m: Model, X: pd.DataFrame, hourly: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Modèle journalier seul (poids 0) et tr_med, moyennés sur les graines."""
    journalier, med = [], []
    for g in m.graines_ or [m]:
        w = g.poids_transitions
        g.poids_transitions = 0.0
        try:
            journalier.append(g.predict_frame(X, hourly=hourly))
        finally:
            g.poids_transitions = w
        med.append(transitions.joindre(X, g.transitions_.variables(hourly, X))["tr_med"].to_numpy(float))
    return np.mean(journalier, axis=0), np.mean(med, axis=0)


def melanger(journalier: np.ndarray, med: np.ndarray, w: float) -> np.ndarray:
    return np.clip(np.where(np.isnan(med), journalier, (1 - w) * journalier + w * med), 0.0, MAX_HOURS)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True)
    ap.add_argument("--test", required=True)
    ap.add_argument("--sample-submission", required=True)
    ap.add_argument("--graines", type=int, default=3)
    ap.add_argument("--poids", type=float, default=0.5)
    ap.add_argument("--params", default="{}")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    params = {**D3, "n_graines": a.graines, "use_transitions": True, "poids_transitions": a.poids,
              **json.loads(a.params)}
    out = Path(a.out or f"soumissions_locales/AS1_integre_{a.graines}g.csv")
    t0 = time.time()
    m = Model(**params).fit(a.train)
    fit_s = time.time() - t0
    raw = m.ecreter_hr(read_dir(a.test, for_training=False))
    X = add_blocks(raw, m._blocks()).drop(columns=[TARGET], errors="ignore").reset_index(drop=True)
    dh = m.predict_frame(X, hourly=raw.hourly)
    journalier, med = composantes(m, X, raw.hourly)
    ecart = float(np.max(np.abs(dh - melanger(journalier, med, a.poids))))
    ids = X["station_id"].astype(str) + "_" + pd.to_datetime(X[m.date_col]).dt.strftime("%Y-%m-%d")
    pred = pd.DataFrame({"id": ids, "dh": dh, "journalier": journalier, "tr_med": med})
    sample = pd.read_csv(a.sample_submission, dtype={"id": str})
    sub = sample[["id"]].merge(pred, on="id", how="left")
    manque = int(sub["dh"].isna().sum())
    if manque:
        raise ValueError(f"{manque} lignes du sample_submission sans prédiction")
    out.parent.mkdir(parents=True, exist_ok=True)
    sub[["id", "dh"]].to_csv(out, index=False)
    sub[["id", "journalier", "tr_med"]].to_csv(out.with_name(out.stem + "_composantes.csv"), index=False)
    print(json.dumps({"out": str(out), "lignes": len(sub), "fit_s": round(fit_s), "params": params,
                      "dh_moyen": round(float(sub["dh"].mean()), 3),
                      "part_dh_0": round(float((sub["dh"] == 0).mean()), 4),
                      "tr_med_manquants": int(sub["tr_med"].isna().sum()),
                      "ecart_controle_melange": ecart}, ensure_ascii=False))
    sys.stdout.flush()
    sys.stderr.flush()
    if os.name == "nt":   # sortie directe après le GPU (plantage de Python à la fermeture, PC d'Antoine)
        import ctypes
        ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(-1), 0)
    os._exit(0)


if __name__ == "__main__":
    main()
