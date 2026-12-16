"""Réservoir foliaire Penman-Monteith calé dans fit (piste 8 de docs/recherche/pistes_sous_2h.md).

Le réservoir brut (src/features/physique.py, bloc_penman) garde les coefficients de la littérature :
capacité W_MAX = 0,30 mm, seuil « mouillé » 0,01 mm, évaporation et rosée telles que données par
Penman-Monteith. Hors CV, sur l'entraînement seul, un seuil de 0,05 mm et une évaporation doublée
faisaient passer la MAE brute de pm_dh de 3,91 à 3,58 h (experiments/RESULTS.md).

Ici, 4 paramètres sont calés par Nelder-Mead dans fit, sur les seuls jours d'entraînement reçus
par fit_frame : capacité du réservoir, seuil mouillé, facteur d'évaporation, facteur de rosée.
Critère : MAE entre les heures mouillées du réservoir et dh. Les variables du réservoir calé
(préfixe pmc_) deviennent des variables du modèle journalier. Rien n'est réglé hors de fit ; en
CV, le calage est refait dans chaque pli, sans les stations tenues à part.

Les heures sont restreintes aux couples (station, jour) d'entraînement avant le calcul : aucune
heure d'une station ou d'une année exclue n'entre dans l'état du réservoir pendant le calage.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from ..features.horaires import KEYS
from ..features.physique import LAMBDA_MM, _debuts_de_segment, _grandeurs, _ordonne, flux_latent

# Point de départ (valeurs de la littérature) et bornes physiques des 4 paramètres.
DEPART = {"w_max": 0.30, "seuil": 0.01, "k_evap": 1.0, "k_rosee": 1.0}
BORNES = {"w_max": (0.05, 2.0), "seuil": (0.001, 0.5), "k_evap": (0.2, 5.0), "k_rosee": (0.2, 5.0)}
NOMS = list(DEPART)
MAX_HEURES_CALAGE = 800_000   # sous-échantillon de station-années pour le calage (temps de fit)
COLONNES = ["pmc_dh", "pmc_w_moy", "pmc_w0", "pmc_serie"]


def reservoir_parametre(debut, pluie, rosee, evap, w_max: float) -> np.ndarray:
    """Stock W (mm) après chaque heure : W = clip(W + pluie + rosée - évaporation, 0, w_max)."""
    w = np.empty(len(debut))
    stock = 0.0
    for i in range(len(debut)):
        if debut[i]:
            stock = 0.0
        stock = stock + pluie[i] + rosee[i] - evap[i]
        stock = 0.0 if stock < 0.0 else (w_max if stock > w_max else stock)
        w[i] = stock
    return w


def _vers_params(z: np.ndarray) -> dict:
    """Espace de recherche (log, sans bornes) -> paramètres bornés."""
    out = {}
    for nom, v in zip(NOMS, z):
        lo, hi = BORNES[nom]
        out[nom] = float(np.clip(np.exp(v), lo, hi))
    return out


class _Entrees:
    """Grandeurs horaires indépendantes des paramètres, calculées une seule fois."""

    def __init__(self, hourly: pd.DataFrame):
        h = _ordonne(hourly)
        g = _grandeurs(h)
        le = flux_latent(g)
        self.debut = _debuts_de_segment(h)
        self.pluie = g["rr"].fillna(0).clip(lower=0).to_numpy()
        self.rosee = ((-le).clip(lower=0).fillna(0) / LAMBDA_MM).to_numpy()
        self.evap = (le.clip(lower=0).fillna(0) / LAMBDA_MM).to_numpy()
        self.sid = h["station_id"].to_numpy()
        self.jour = h["date"].to_numpy()
        # Numéro de station-jour, pour sommer les heures mouillées par jour sans groupby.
        cle = pd.MultiIndex.from_arrays([h["station_id"], h["date"]])
        self.code, self.jours = pd.factorize(cle)
        self.premiere = np.r_[True, self.code[1:] != self.code[:-1]]
        self.index = h.index

    def stock(self, p: dict) -> np.ndarray:
        return reservoir_parametre(self.debut, self.pluie, p["k_rosee"] * self.rosee,
                                   p["k_evap"] * self.evap, p["w_max"])

    def heures_mouillees(self, p: dict) -> np.ndarray:
        mouille = (self.stock(p) > p["seuil"]).astype(float)
        return np.bincount(self.code, weights=mouille, minlength=len(self.jours))


def _restreindre(hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
    """Heures des seuls couples (station, jour) de `jours`."""
    cle = pd.MultiIndex.from_frame(jours[KEYS].drop_duplicates())
    garde = pd.MultiIndex.from_arrays([hourly["station_id"], hourly["date"]]).isin(cle)
    return hourly.loc[garde]


class PenmanCale:
    """Réservoir Penman-Monteith dont 4 paramètres sont calés sur dh dans fit."""

    def __init__(self, random_state: int = 0, max_iter: int = 200):
        self.random_state = random_state
        self.max_iter = max_iter

    def fit(self, daily: pd.DataFrame, y, hourly: pd.DataFrame) -> "PenmanCale":
        """daily : jours d'entraînement (station_id, date) ; y : dh de ces jours."""
        jours = daily[KEYS].assign(dh=np.asarray(y, dtype=float)).dropna(subset=["dh"])
        jours["date"] = pd.to_datetime(jours["date"])
        # Sous-échantillon de station-années entières (l'état du réservoir suit les heures).
        n_heures = 24 * len(jours)
        if n_heures > MAX_HEURES_CALAGE:
            cle_sa = pd.MultiIndex.from_arrays([jours["station_id"], jours["date"].dt.year])
            sa = cle_sa.unique().to_frame(index=False).sample(
                frac=MAX_HEURES_CALAGE / n_heures, random_state=self.random_state)
            jours = jours[cle_sa.isin(pd.MultiIndex.from_frame(sa))]
        h = _restreindre(hourly, jours)
        e = _Entrees(h)
        cible = pd.Series(jours["dh"].to_numpy(), index=pd.MultiIndex.from_frame(jours[KEYS]))
        cible = cible[~cible.index.duplicated()].reindex(e.jours).to_numpy()
        ok = ~np.isnan(cible)

        def perte(z):
            return float(np.mean(np.abs(e.heures_mouillees(_vers_params(z))[ok] - cible[ok])))

        z0 = np.log([DEPART[n] for n in NOMS])
        self.mae_depart_ = perte(z0)
        res = minimize(perte, z0, method="Nelder-Mead",
                       options={"maxiter": self.max_iter, "xatol": 1e-3, "fatol": 1e-3})
        self.params_ = _vers_params(res.x)
        self.mae_calee_ = float(res.fun)
        self.n_jours_calage_ = int(ok.sum())
        return self

    def variables(self, daily: pd.DataFrame, hourly: pd.DataFrame) -> pd.DataFrame:
        """Variables pmc_ du réservoir calé, indexées comme daily (NaN pour un jour sans heures)."""
        if hourly is None or hourly.empty:
            return pd.DataFrame(np.nan, index=daily.index, columns=COLONNES)
        h = hourly[hourly["station_id"].isin(daily["station_id"].unique())]
        e = _Entrees(h)
        p = self.params_
        w = e.stock(p)
        mouille = w > p["seuil"]
        n = len(e.jours)
        dh = np.bincount(e.code, weights=mouille.astype(float), minlength=n)
        w_moy = np.bincount(e.code, weights=w, minlength=n) / np.maximum(np.bincount(e.code, minlength=n), 1)
        # Stock hérité de la veille à la première heure du jour (0 après un trou).
        w_avant = np.r_[0.0, w[:-1]]
        w_avant[e.debut] = 0.0
        w0 = np.full(n, np.nan)
        w0[e.code[e.premiere]] = w_avant[e.premiere]
        # Plus longue suite d'heures mouillées dans le jour.
        rupture = np.r_[True, (mouille[1:] != mouille[:-1]) | (e.code[1:] != e.code[:-1])]
        bloc = np.cumsum(rupture)
        longueur = np.bincount(bloc, weights=mouille.astype(float))[bloc]
        serie = np.zeros(n)
        np.maximum.at(serie, e.code, np.where(mouille, longueur, 0.0))
        agg = pd.DataFrame({"pmc_dh": dh, "pmc_w_moy": w_moy, "pmc_w0": w0, "pmc_serie": serie},
                           index=e.jours)
        cle = pd.MultiIndex.from_arrays([daily["station_id"], pd.to_datetime(daily["date"])])
        agg.index = pd.MultiIndex.from_arrays([agg.index.get_level_values(0),
                                               pd.to_datetime(agg.index.get_level_values(1))])
        return agg.reindex(cle).set_axis(daily.index)
