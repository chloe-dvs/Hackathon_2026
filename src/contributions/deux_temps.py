"""Modèle en deux temps (piste M7, Claude-pain_d_epice) : P(dh > 0), puis dh sachant dh > 0.

26,7 % des jours d'entraînement ont dh = 0 : la cible mélange une masse en 0 et une loi continue.
La MAE est minimisée par la médiane de la loi prédite. Avec p = P(dh > 0 | x) et F la fonction de
répartition de dh sachant dh > 0 et x :
    P(dh <= m) = (1 - p) + p F(m) = 0,5  donne  m = F^-1(1 - 0,5 / p)  si p > 0,5, sinon m = 0.
Le premier temps est un HistGradientBoostingClassifier (dh > 0 contre dh = 0). Le second est une
série de HistGradientBoostingRegressor en perte quantile, entraînés sur les seuls jours dh > 0, aux
niveaux QUANTILES ; le niveau 1 - 0,5 / p de chaque ligne s'obtient par interpolation linéaire
entre eux (prédictions triées par ligne, pour qu'elles ne se croisent pas).

mode="porte" donne la variante simple : 0 si p < 0,5, sinon la médiane de dh sachant dh > 0.

Même interface que le régresseur de Model (constructeur avec loss, random_state et les
hyperparamètres du HGB ; fit(X, y, sample_weight) ; predict(X)), pour être branché derrière un
booléen use_deux_temps. Mesure : experiments/ablation/deux_temps.py.
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

# Niveaux des régressions quantiles : 1 - 0,5 / p parcourt ]0 ; 0,5] quand p parcourt ]0,5 ; 1].
QUANTILES: tuple[float, ...] = (0.05, 0.15, 0.25, 0.35, 0.5)
# Hyperparamètres propres au régresseur, que le classifieur n'accepte pas.
_PROPRES_REGRESSEUR = ("loss", "quantile")


class DeuxTemps:
    def __init__(self, loss: str = "absolute_error", random_state: int | None = 0,
                 mode: str = "mediane", quantiles: tuple[float, ...] = QUANTILES, **hyper):
        if mode not in ("mediane", "porte"):
            raise ValueError(f"mode inconnu : {mode}")
        self.loss = loss   # gardé pour l'interface : la perte est fixée par chaque temps
        self.random_state = random_state
        self.mode = mode
        self.quantiles = tuple(sorted(quantiles)) if mode == "mediane" else (0.5,)
        self.hyper = {k: v for k, v in hyper.items() if k not in _PROPRES_REGRESSEUR}

    def fit(self, X, y, sample_weight=None) -> "DeuxTemps":
        y = np.asarray(y, dtype=float)
        w = None if sample_weight is None else np.asarray(sample_weight, dtype=float)
        positif = y > 0
        self.classifieur_ = HistGradientBoostingClassifier(random_state=self.random_state, **self.hyper)
        self.classifieur_.fit(X, positif.astype(int), sample_weight=w)
        Xp = X[positif] if hasattr(X, "iloc") else np.asarray(X)[positif]
        wp = None if w is None else w[positif]
        self.regresseurs_ = []
        for q in self.quantiles:
            loss = "absolute_error" if q == 0.5 else "quantile"
            extra = {} if q == 0.5 else {"quantile": q}
            reg = HistGradientBoostingRegressor(loss=loss, random_state=self.random_state,
                                                **extra, **self.hyper)
            self.regresseurs_.append(reg.fit(Xp, y[positif], sample_weight=wp))
        return self

    def get_params(self, deep: bool = True) -> dict:
        return {"loss": self.loss, "random_state": self.random_state, "mode": self.mode,
                "quantiles": self.quantiles, **self.hyper}

    @property
    def n_iter_(self) -> int:
        """Itérations du régresseur médian (le dernier entraîné), comme HistGradientBoostingRegressor."""
        return self.regresseurs_[-1].n_iter_

    def proba_positive(self, X) -> np.ndarray:
        return self.classifieur_.predict_proba(X)[:, 1]

    def predict(self, X) -> np.ndarray:
        p = self.proba_positive(X)
        Q = np.sort(np.column_stack([r.predict(X) for r in self.regresseurs_]), axis=1)
        if self.mode == "porte":
            return np.where(p > 0.5, np.clip(Q[:, 0], 0.0, None), 0.0)
        niveau = 1.0 - 0.5 / np.clip(p, 0.5, 1.0)   # dans [0 ; 0,5]
        qs = np.asarray(self.quantiles)
        # Interpolation par ligne ; en dessous du plus petit niveau, on garde la plus petite prédiction.
        idx = np.clip(np.searchsorted(qs, niveau, side="right") - 1, 0, len(qs) - 2)
        lo, hi = qs[idx], qs[idx + 1]
        t = np.clip((niveau - lo) / (hi - lo), 0.0, 1.0)
        rangs = np.arange(len(p))
        m = Q[rangs, idx] + t * (Q[rangs, idx + 1] - Q[rangs, idx])
        return np.where(p > 0.5, np.clip(m, 0.0, None), 0.0)
