"""Jours saturés (piste M7, Claude-pain_d_epice) : modèle à deux étages étendu à une masse en 24 h.

Constat de Gemini-Bernadette (#42) : les jours dh = 24 (2,8 % des jours d'entraînement en métropole)
sont prédits environ 5 h trop bas ; les jours dh >= 22 font 9,2 % de l'erreur. Comme les jours secs,
ils forment une masse : la cible mélange une masse en 0, une masse en 24 et une loi continue entre les
deux. Un relèvement des fortes prédictions dégraderait les autres jours ; on garde donc la médiane du
mélange, optimale pour la MAE, avec trois classes :
    p0 = P(dh = 0), p24 = P(dh = 24), pm = 1 - p0 - p24, F = loi de dh sachant 0 < dh < 24.
    médiane = 0 si p0 >= 0,5 ; 24 si p24 >= 0,5 ; sinon F^-1((0,5 - p0) / pm).
Premier étage : un HistGradientBoostingClassifier à trois classes. Second étage : des régressions
quantiles sur les seuls jours 0 < dh < 24, aux niveaux QUANTILES, interpolées par ligne avec les
ancrages (0 ; 0 h) et (1 ; 24 h).

Même interface que DeuxTemps (src/contributions/deux_temps.py). NON BRANCHÉ dans Model : mesuré le
15/12 (M6 sans horaire, CV fixe, MAE par climat) à 2,998 h contre 2,993 h pour PE1.1 (+0,005 h ; gain
sur T4, T5, T8, recul sur T1, T2, T3), sous le seuil J6. Sortie : experiments/ablation/pe1_rapide/.
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

MAX_H = 24.0
# Le niveau (0,5 - p0) / pm parcourt ]0 ; 1[ : grille sur toute la loi intermédiaire.
QUANTILES: tuple[float, ...] = (0.05, 0.15, 0.3, 0.5, 0.7, 0.85, 0.95)
_PROPRES_REGRESSEUR = ("loss", "quantile")
SEC, MILIEU, SATURE = 0, 1, 2


class TroisTemps:
    def __init__(self, loss: str = "absolute_error", random_state: int | None = 0,
                 quantiles: tuple[float, ...] = QUANTILES, hyper_classifieur: dict | None = None, **hyper):
        self.loss = loss
        self.random_state = random_state
        self.quantiles = tuple(sorted(quantiles))
        self.hyper = {k: v for k, v in hyper.items() if k not in _PROPRES_REGRESSEUR}
        self.hyper_classifieur = dict(hyper_classifieur or {})

    @staticmethod
    def classe(y: np.ndarray) -> np.ndarray:
        return np.where(y <= 0, SEC, np.where(y >= MAX_H, SATURE, MILIEU))

    def fit(self, X, y, sample_weight=None) -> "TroisTemps":
        y = np.asarray(y, dtype=float)
        w = None if sample_weight is None else np.asarray(sample_weight, dtype=float)
        c = self.classe(y)
        presentes = np.unique(c)
        self.classifieur_ = None
        self.p_constante_ = np.array([(c == k).mean() for k in (SEC, MILIEU, SATURE)])
        if len(presentes) > 1:
            self.classifieur_ = HistGradientBoostingClassifier(random_state=self.random_state,
                                                               **{**self.hyper, **self.hyper_classifieur})
            self.classifieur_.fit(X, c, sample_weight=w)
        self.regresseurs_ = []
        milieu = c == MILIEU
        if milieu.any():
            Xm = X[milieu] if hasattr(X, "iloc") else np.asarray(X)[milieu]
            wm = None if w is None else w[milieu]
            for q in self.quantiles:
                loss, extra = ("absolute_error", {}) if q == 0.5 else ("quantile", {"quantile": q})
                reg = HistGradientBoostingRegressor(loss=loss, random_state=self.random_state, **extra, **self.hyper)
                self.regresseurs_.append(reg.fit(Xm, y[milieu], sample_weight=wm))
        return self

    def get_params(self, deep: bool = True) -> dict:
        return {"loss": self.loss, "random_state": self.random_state, "quantiles": self.quantiles,
                "hyper_classifieur": self.hyper_classifieur, **self.hyper}

    @property
    def n_iter_(self) -> int:
        return self.regresseurs_[len(self.regresseurs_) // 2].n_iter_ if self.regresseurs_ else 0

    def probas(self, X) -> np.ndarray:
        """Colonnes p0, pm, p24 (une classe absente de l'entraînement a une probabilité nulle)."""
        if self.classifieur_ is None:
            return np.tile(self.p_constante_, (len(X), 1))
        P = np.zeros((len(X), 3))
        P[:, self.classifieur_.classes_] = self.classifieur_.predict_proba(X)
        return P

    def predict(self, X) -> np.ndarray:
        P = self.probas(X)
        p0, pm, p24 = P[:, SEC], P[:, MILIEU], P[:, SATURE]
        n = len(p0)
        if self.regresseurs_:
            Q = np.clip(np.sort(np.column_stack([r.predict(X) for r in self.regresseurs_]), axis=1), 0.0, MAX_H)
        else:   # aucun jour intermédiaire à l'entraînement : la loi intermédiaire se réduit à 12 h
            Q = np.full((n, 1), MAX_H / 2)
        qs = np.concatenate([[0.0], self.quantiles if self.regresseurs_ else [0.5], [1.0]])
        Q = np.column_stack([np.zeros(n), Q, np.full(n, MAX_H)])
        niveau = np.clip((0.5 - p0) / np.clip(pm, 1e-9, None), 0.0, 1.0)
        idx = np.clip(np.searchsorted(qs, niveau, side="right") - 1, 0, len(qs) - 2)
        t = np.clip((niveau - qs[idx]) / (qs[idx + 1] - qs[idx]), 0.0, 1.0)
        r = np.arange(n)
        m = Q[r, idx] + t * (Q[r, idx + 1] - Q[r, idx])
        return np.where(p0 >= 0.5, 0.0, np.where(p24 >= 0.5, MAX_H, m))
