"""L'arbre de pensées a-t-il servi ? Comparaison à des choix de variables sans arbre.

Même validation que l'arbre (GroupKFold 5 plis par station entière, mêmes plis, même score) :
  - Random Forest sur : variables journalières seules ; blocs choisis par l'arbre (pluie, veille, nuit) ;
    tous les blocs (aucune sélection) ; 20 variables les plus liées à dh par information mutuelle,
    recalculée dans chaque pli sur les seules stations d'entraînement ;
  - gradient boosting « profond » avec tous les blocs (aucune sélection), face à la meilleure branche de l'arbre.
Chaque résultat est ajouté à experiments/tot/resultats/comparaison_rf.jsonl dès qu'il est calculé (reprise possible).

Usage : python3 -u experiments/tot/comparaison_rf.py [--train data/raw/kaggle/train] [--arbres 200]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_selection import mutual_info_regression
from sklearn.model_selection import GroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arbre  # noqa: E402

CHOIX_ARBRE = ("pluie", "veille", "nuit")      # meilleure branche de arbre_20261214_1648.md
SORTIE = arbre.RACINE / "experiments" / "tot" / "resultats" / "comparaison_rf.jsonl"


def colonnes(d: arbre.Donnees, blocs) -> list[str]:
    return d.colonnes_base + [c for n in blocs for c in d.colonnes_blocs[n]]


def top_info_mutuelle(a: pd.DataFrame, cols: list[str], k: int) -> list[str]:
    ech = a.sample(min(20_000, len(a)), random_state=arbre.GRAINE)
    x = ech[cols].astype("float64")
    mi = mutual_info_regression(x.fillna(x.median()), ech["dh"], random_state=arbre.GRAINE)
    return list(pd.Series(mi, index=cols).sort_values(ascending=False).index[:k])


def evaluer_rf(d: arbre.Donnees, cols: list[str] | None, n_arbres: int, top_k: int | None = None) -> dict:
    jour = d.jour
    plis = GroupKFold(n_splits=min(5, jour.station_id.nunique())).split(jour, groups=jour.station_id)  # = arbre.evaluer
    pred = np.full(len(jour), np.nan)
    toutes = colonnes(d, list(d.colonnes_blocs))
    choisies = []
    for tr, va in plis:
        a, b = jour.iloc[tr], jour.iloc[va]
        c = top_info_mutuelle(a, toutes, top_k) if top_k else cols
        choisies.append(c)
        mediane = a[c].median()                     # imputation apprise sur le pli d'entraînement
        rf = RandomForestRegressor(n_estimators=n_arbres, min_samples_leaf=5, max_features=0.33,
                                   max_samples=0.5, n_jobs=-1, random_state=arbre.GRAINE)
        rf.fit(a[c].fillna(mediane), a["dh"])
        pred[va] = rf.predict(b[c].fillna(mediane))
    m = arbre._scores(jour, pred)
    if top_k:
        m["variables_par_pli"] = choisies
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default=str(arbre.RACINE / "data/raw/kaggle/train"))
    ap.add_argument("--arbres", type=int, default=200)
    args = ap.parse_args()
    d = arbre.construire(Path(args.train))
    deja = {}
    if SORTIE.exists():
        deja = {e["nom"]: e for e in map(json.loads, SORTIE.read_text(encoding="utf-8").splitlines())
                if e.get("arbres") == args.arbres}
    base = dict(outremer=True, ctx_jour=False, nettoyage="aucun")
    essais = [
        ("RF, variables journalières seules", lambda: evaluer_rf(d, colonnes(d, ()), args.arbres)),
        ("RF, blocs choisis par l'arbre (pluie, veille, nuit)",
         lambda: evaluer_rf(d, colonnes(d, CHOIX_ARBRE), args.arbres)),
        ("RF, tous les blocs (aucune sélection)",
         lambda: evaluer_rf(d, colonnes(d, list(d.colonnes_blocs)), args.arbres)),
        ("RF, 20 variables les plus liées à dh (information mutuelle par pli)",
         lambda: evaluer_rf(d, None, args.arbres, top_k=20)),
        ("HGB profond, tous les blocs (aucune sélection)",
         lambda: arbre.evaluer(dict(base, famille="hgb_jour", hp="profond", blocs=tuple(d.colonnes_blocs)),
                               d, 5, False)),
        ("HGB profond, blocs choisis par l'arbre (pluie, veille, nuit)",
         lambda: arbre.evaluer(dict(base, famille="hgb_jour", hp="profond", blocs=CHOIX_ARBRE), d, 5, False)),
    ]
    for nom, f in essais:
        if nom in deja:
            m = deja[nom]["mesures"]
            print(f"{m['score']:.4f}  {m['mae_globale']:.4f}  (repris)  {nom}", flush=True)
            continue
        t0 = time.time()
        m = f()
        duree = time.time() - t0
        with SORTIE.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"nom": nom, "arbres": args.arbres, "mesures": m, "duree": round(duree, 1),
                                 "heure": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False) + "\n")
        print(f"{m['score']:.4f}  {m['mae_globale']:.4f}  ({duree:.0f} s)  {nom}", flush=True)


if __name__ == "__main__":
    main()
