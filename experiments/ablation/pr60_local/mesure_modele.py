"""Modèles non deep mélangés au régresseur de Model (D1 allégée) : python3 mesure_modele.py <racine> <variante> <mode>

variante : gpboost | ebm | extratrees ; mode : fixe | 2025 | 2023.
Rien n'est modifié dans src/ : la classe DeuxTemps de src.model est remplacée, dans ce seul script, par
Melange, qui entraîne le modèle à deux étages (inchangé) ET le modèle alternatif sur les mêmes variables.
Poids du mélange appris dans fit, sans données de validation : les stations d'entraînement du pli sont
coupées en 75 % / 25 % (stations entières, comme une station de test jamais vue), les deux modèles sont
entraînés sur 75 %, le poids w (grille 0 ; 0,1 ; ... ; 1) minimise la MAE sur les 25 %, puis les deux
modèles sont réentraînés sur toutes les stations du pli. Prédiction = (1 - w) base + w alternatif.
- gpboost : boosting (GPBoost 1.8.0) + effet aléatoire par station ; une station nouvelle reçoit l'effet 0.
- ebm : Explainable Boosting Machine (interpret-core 0.7.8), modèle additif lisse.
- extratrees : ExtraTreesRegressor (scikit-learn), feuilles de 20 jours au moins.
"""
import json, sys, time
from pathlib import Path

racine, variante, mode = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, racine)
import numpy as np, pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from src import cv
import src.model as M
from src.validation import station_cv

DEPOT = Path(__file__).resolve().parents[3]
PARAMS = {"use_horaire": False, "use_ensemble": False, "use_reseau_horaire": False, "use_rupture_continue": False,
          "use_penman_cale": False, "use_synop": False}
STATIONS = None   # station_id par ligne (index de station_cv), rempli plus bas
Base = M.DeuxTemps


def alternatif(seed):
    if variante == "extratrees":
        from sklearn.ensemble import ExtraTreesRegressor
        return ExtraTreesRegressor(n_estimators=300, min_samples_leaf=20, max_features=0.5, n_jobs=3, random_state=seed)
    if variante == "ebm":
        from interpret.glassbox import ExplainableBoostingRegressor
        return ExplainableBoostingRegressor(interactions=10, outer_bags=4, n_jobs=3, random_state=seed)
    raise ValueError(variante)


class GPB:
    """Boosting + effet aléatoire par station (vraisemblance gaussienne)."""
    def __init__(self, seed):
        self.seed = seed

    def fit(self, X, y, groupes):
        import gpboost as gpb
        self.gp_ = gpb.GPModel(group_data=np.asarray(groupes).astype(str), likelihood="gaussian")
        d = gpb.Dataset(X, np.asarray(y))
        self.b_ = gpb.train(params={"learning_rate": 0.05, "num_leaves": 63, "min_data_in_leaf": 50, "verbose": -1,
                                    "seed": self.seed, "num_threads": 3},
                            train_set=d, gp_model=self.gp_, num_boost_round=400)
        return self

    def predict(self, X):
        # groupe inconnu : effet aléatoire nul (prédiction de la seule partie commune)
        p = self.b_.predict(data=X, group_data_pred=np.full(len(X), "__nouvelle__"), predict_var=False, pred_latent=True)
        return np.asarray(p["fixed_effect"]) if isinstance(p, dict) else np.asarray(p)


class Melange:
    def __init__(self, **kw):
        self.kw = kw

    def _fit_alt(self, X, y, groupes):
        seed = self.kw.get("random_state", 0)
        if variante == "gpboost":
            return GPB(seed).fit(X, y, groupes)
        return alternatif(seed).fit(X, y)

    def fit(self, X, y, sample_weight=None):
        y = np.asarray(y, dtype=float)
        groupes = STATIONS.loc[X.index].to_numpy()
        a, b = next(GroupShuffleSplit(1, test_size=0.25, random_state=0).split(X, groups=groupes))
        w_a = None if sample_weight is None else np.asarray(sample_weight)[a]
        base = Base(**self.kw).fit(X.iloc[a], y[a], sample_weight=w_a)
        alt = self._fit_alt(X.iloc[a], y[a], groupes[a])
        pb, pa = base.predict(X.iloc[b]), np.clip(alt.predict(X.iloc[b]), 0, 24)
        grille = np.round(np.arange(0, 1.01, 0.1), 1)
        maes = [np.mean(np.abs((1 - w) * pb + w * pa - y[b])) for w in grille]
        self.w_ = float(grille[int(np.argmin(maes))])
        self.mae_alt_seul_, self.mae_base_seule_ = float(maes[-1]), float(maes[0])
        POIDS.append({"w": self.w_, "mae_base_25": round(self.mae_base_seule_, 3), "mae_alt_25": round(self.mae_alt_seul_, 3)})
        self.base_ = Base(**self.kw).fit(X, y, sample_weight=sample_weight)
        self.alt_ = self._fit_alt(X, y, groupes) if self.w_ > 0 else None
        return self

    def predict(self, X):
        p = self.base_.predict(X)
        if self.alt_ is not None:
            p = (1 - self.w_) * p + self.w_ * np.clip(self.alt_.predict(X), 0, 24)
        return p


POIDS = []
M.DeuxTemps = Melange
t0 = time.time()
annees_val = None if mode == "fixe" else [int(mode)]
df, hourly = cv.preparer(str(DEPOT / "data/raw/kaggle/train"), PARAMS, True, None)
STATIONS = df.dropna(subset=["dh"]).reset_index(drop=True)["station_id"]
res = station_cv(df, lambda: M.Model(**PARAMS), target_col="dh", date_col="date", station_col="station_id",
                 station_name_col="station_name", n_splits=5, hourly=hourly, annees_val=annees_val)
d = df.dropna(subset=["dh"]).reset_index(drop=True)
oof = res.pop("oof")
err = pd.Series(np.abs(oof - d["dh"].to_numpy()))
ok = err.notna().to_numpy()
dd, e = d[ok].reset_index(drop=True), err[ok].reset_index(drop=True)
out = {"config": variante, "mode": mode, "params": PARAMS, "mae": round(float(e.mean()), 4)}
out.update(cv.mae_par_climat(dd["station_id"], e))
out["poids_par_pli"] = POIDS
out["versions"] = {}
for nom in ("gpboost", "interpret", "sklearn"):
    try:
        out["versions"][nom] = __import__(nom).__version__
    except ImportError:
        pass
out["secondes"] = round(time.time() - t0, 1)
print(json.dumps(out, indent=1, ensure_ascii=False))
