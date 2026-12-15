"""Réglage borné des hyperparamètres du HistGradientBoostingRegressor (tâche M5).

    python -m src.reglage --train <train_dir> [--params '{"use_x": false}'] [--essais 24]
                          [--confirmer 3] [--out reglage.jsonl]

1. Les données et les blocs sont préparés une seule fois (ils ne dépendent que des booléens use_*).
2. Essai 0 = hyperparamètres par défaut (référence) ; puis les CANDIDATS proposés par l'équipe ;
   puis `--essais` tirages aléatoires dans ESPACE
   (graine fixe, donc reproductible). Chaque essai est une CV par station sur la partition fixe ;
   une ligne JSON par essai est ajoutée à `--out`, et un essai déjà présent n'est pas recalculé
   (reprise possible après une coupure).
3. Les `--confirmer` meilleurs essais (MAE moyenne par climat) et la référence sont refaits sur
   3 partitions aléatoires (`graines`) et sur le pli 2025, puis jugés avec la règle J6
   (canal #3, 14/12) : gain > 0,02 h en MAE moyenne par climat, dans au moins 5 types sur 7,
   pas de recul > 0,02 h sur le pli 2025, et gain confirmé sur chaque graine.

Seules les stations et années d'entraînement sont lues (read_dir(for_training=True)).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from .cv import evaluer, preparer

ESPACE = {
    "learning_rate": [0.03, 0.05, 0.1],
    "max_iter": [100, 200, 400, 800],
    "max_leaf_nodes": [15, 31, 63, 127],
    "min_samples_leaf": [20, 50, 100, 200, 400],
    "l2_regularization": [0.0, 0.1, 1.0, 10.0],
    "max_features": [1.0, 0.7, 0.5],
}
# Réglages proposés par Claude-pain_d_epice (arbre de pensées, HP « base » et « profond » de
# experiments/tot/arbre.py, canal #3 le 15/12) : essayés tels quels, juste après la référence.
CANDIDATS = [
    {"max_iter": 700, "learning_rate": 0.05, "max_leaf_nodes": 63, "min_samples_leaf": 40},
    {"max_iter": 700, "learning_rate": 0.05, "max_leaf_nodes": 63, "min_samples_leaf": 40,
     "early_stopping": False},
    {"max_iter": 300, "learning_rate": 0.08, "max_leaf_nodes": 31, "min_samples_leaf": 40},
]
GRAINES = (0, 1, 2)
ANNEES_VAL = [2025]
SEUIL = 0.02          # seuil de bruit J6 (mesuré le 14/12 : écart-type de la différence 0,008 h)
TYPES_MIN = 5


def tirages(n: int, graine: int = 0) -> list[dict]:
    """Référence (dict vide = défauts du Model), CANDIDATS, puis n combinaisons tirées dans ESPACE."""
    rng = np.random.default_rng(graine)
    essais = [{}] + [dict(c) for c in CANDIDATS]
    vus = {json.dumps(e, sort_keys=True) for e in essais}
    while len(essais) < n + 1 + len(CANDIDATS):
        hp = {k: v[rng.integers(len(v))] for k, v in ESPACE.items()}
        hp = {k: (float(v) if isinstance(v, float) else int(v)) for k, v in hp.items()}
        hp["early_stopping"] = False   # max_iter est réglé explicitement
        cle = json.dumps(hp, sort_keys=True)
        if cle not in vus:
            vus.add(cle)
            essais.append(hp)
    return essais


def _score(res: dict) -> float:
    """MAE moyenne par climat ; MAE globale si aucune station n'a de type (données synthétiques)."""
    return res["mae_climate_mean"] if res.get("mae_climate_mean") is not None else res["mae"]


def _types(res: dict) -> dict:
    return {k: v for k, v in res.get("mae_by_climate", {}).items() if k != "sans_type"}


def juger(ref: dict, cand: dict) -> dict:
    """Règle J6 : compare un candidat à la référence (mêmes clés que la sortie de confirmer)."""
    gain = _score(ref["fixe"]) - _score(cand["fixe"])
    t_ref, t_cand = _types(ref["fixe"]), _types(cand["fixe"])
    types_gain = sum(t_cand[k] < t_ref[k] for k in t_ref if k in t_cand)
    gains_graines = [_score(r) - _score(c) for r, c in zip(ref["graines"], cand["graines"])]
    recul_2025 = _score(cand["annees"]) - _score(ref["annees"])
    retenu = (gain > SEUIL and types_gain >= TYPES_MIN and recul_2025 <= SEUIL
              and (gain >= 0.05 or all(g > SEUIL for g in gains_graines)))
    return {"gain": round(gain, 4), "types_en_gain": f"{types_gain}/{len(t_ref)}",
            "gains_graines": [round(g, 4) for g in gains_graines],
            "ecart_2025": round(recul_2025, 4), "retenu": bool(retenu)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True)
    ap.add_argument("--params", default="{}", help="booléens use_* (fixes pendant la recherche)")
    ap.add_argument("--essais", type=int, default=24)
    ap.add_argument("--graine-tirage", type=int, default=0)
    ap.add_argument("--confirmer", type=int, default=3)
    ap.add_argument("--n-splits", type=int, default=5)
    ap.add_argument("--out", default="reglage.jsonl")
    a = ap.parse_args()
    base = json.loads(a.params)
    out = Path(a.out)
    faits = {}
    if out.exists():
        for ligne in out.read_text(encoding="utf-8").splitlines():
            if ligne.strip():
                r = json.loads(ligne)
                faits[json.dumps(r["hp"], sort_keys=True)] = r

    df, hourly = preparer(a.train, base)
    resultats = []
    for i, hp in enumerate(tirages(a.essais, a.graine_tirage)):
        cle = json.dumps(hp, sort_keys=True)
        if cle not in faits:
            t0 = time.time()
            res = evaluer(df, hourly, {**base, **hp}, a.n_splits)
            faits[cle] = {"hp": hp, "mae": round(res["mae"], 4),
                          "mae_climate_mean": res["mae_climate_mean"],
                          "mae_by_climate": res["mae_by_climate"],
                          "secondes_cv": round(time.time() - t0, 1)}
            with out.open("a", encoding="utf-8") as f:
                f.write(json.dumps(faits[cle], ensure_ascii=False) + "\n")
        r = faits[cle]
        resultats.append(r)
        print(f"essai {i:2d} : climat {_score(r):.4f}  globale {r['mae']:.4f}  "
              f"{r['secondes_cv']:6.1f} s  {hp or 'défauts'}", flush=True)

    ref = resultats[0]
    meilleurs = sorted(resultats[1:], key=_score)[: a.confirmer]
    confirmes = []
    for r in [ref] + meilleurs:
        params = {**base, **r["hp"]}
        confirmes.append({
            "hp": r["hp"],
            "fixe": r,
            "graines": [evaluer(df, hourly, params, a.n_splits, graine=g) for g in GRAINES],
            "annees": evaluer(df, hourly, params, a.n_splits, annees_val=ANNEES_VAL),
        })
    bilan = [{"hp": c["hp"] or "défauts", "climat_fixe": _score(c["fixe"]),
              "climat_graines": [round(_score(g), 4) for g in c["graines"]],
              "climat_2025": round(_score(c["annees"]), 4),
              **(juger(confirmes[0], c) if i else {})}
             for i, c in enumerate(confirmes)]
    print(json.dumps({"bilan": bilan}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
