"""Famille horaire (booléen `use_horaire` de Model) : humectation prédite heure par heure.

Idée : la cible horaire `h` (présente seulement à l'entraînement) permet d'apprendre, à chaque heure,
l'humectation attendue à partir de la météo de l'heure et de son voisinage. La somme des prédictions
sur les 24 heures d'un jour devient une variable du modèle journalier (empilement).

Fuites évitées :
- seules les heures des jours d'entraînement passés à fit sont lues (stations et années autorisées,
  déjà filtrées par read_dir) ;
- pour les lignes d'entraînement du modèle journalier, la variable vient de prédictions hors pli
  (GroupKFold interne par station), comme pour une station jamais vue ; le modèle horaire final,
  appris sur toutes les heures d'entraînement, ne sert qu'aux jours à prédire ;
- en prédiction, `h` n'est jamais lue (elle est vide dans test_dir).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

from .data import HOURLY_TARGET
from .features.regime import regime_part_reseau, regime_post2018

VARIABLES = ["t", "u", "rr", "rg", "vt", "vx", "i5", "par_h", "u8", "u9"]
META = ["altitude", "longitude", "latitude"]
CLES = ["station_id", "date"]
# hor_n05 et hor_max (suggestion de Gemini-Bernadette, 15/12, contre le recul du type T8) :
# nombre d'heures prédites mouillées à plus de 50 % et maximum horaire prédit.
COLONNES_JOUR = ["hor_somme", "hor_moy24", "hor_n", "hor_n05", "hor_max"]
HP = dict(max_iter=200, learning_rate=0.1, max_leaf_nodes=63, min_samples_leaf=100,
          early_stopping=False)


def _point_de_rosee(t: pd.Series, u: pd.Series) -> pd.Series:
    g = np.log(u.clip(1, 100) / 100) + 17.62 * t / (243.12 + t)
    return 243.12 * g / (17.62 - g)


def table(hourly: pd.DataFrame, jours: pd.DataFrame, regime: bool = False,
          rupture_continue: bool = False) -> pd.DataFrame:
    """Variables horaires des jours de `jours` (colonnes station_id, date et META).

    Les décalages et cumuls ne traversent pas un trou de plus d'une heure (fin 2023 -> 2025,
    pannes de capteur) : ils sont calculés par segment continu.
    """
    cles = jours[CLES + [c for c in META if c in jours.columns]].drop_duplicates(CLES)
    h = hourly.merge(cles, on=CLES, how="inner")
    h = h.sort_values(["station_id", "datetime"]).reset_index(drop=True)
    x = h[CLES + [c for c in META if c in h.columns]].copy()
    for v in VARIABLES:
        x[v] = pd.to_numeric(h[v], errors="coerce").astype("float32") if v in h else np.float32("nan")
    x["dep"] = (x["t"] - _point_de_rosee(x["t"], x["u"])).astype("float32")
    x["i5_t"] = x["i5"] - x["t"]
    heure = h["datetime"].dt.hour
    x["h_sin"], x["h_cos"] = np.sin(2 * np.pi * heure / 24), np.cos(2 * np.pi * heure / 24)
    doy = h["date"].dt.day_of_year
    x["doy_sin"], x["doy_cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    if regime:   # régime des capteurs (année >= 2018), voir src/features/regime.py
        x["regime_post2018"] = regime_post2018(h["date"]).to_numpy()
    if rupture_continue:   # courbe continue globale de bascule du réseau (2017-2019 -> 1 en 2020+)
        x["regime_part_reseau"] = regime_part_reseau(h["date"]).to_numpy()

    pas = h.groupby("station_id")["datetime"].diff()
    segment = (pas != pd.Timedelta(hours=1)).cumsum()
    par_seg = x.groupby(segment)
    for k in (1, 2, 3, 6):
        x[f"u_m{k}"] = par_seg["u"].shift(k)
    x["u_p1"] = par_seg["u"].shift(-1)
    x["dep_m1"] = par_seg["dep"].shift(1)
    x["dep_p1"] = par_seg["dep"].shift(-1)
    for nom, serie in (("rr", x["rr"].fillna(0)), ("hu90", (x["u"] >= 90).astype("float32")),
                       ("dep1", (x["dep"] <= 1).astype("float32"))):
        cumul = serie.groupby(segment).cumsum()
        for k in (3, 6, 12):
            x[f"{nom}_{k}h"] = (cumul - cumul.groupby(segment).shift(k).fillna(0)).astype("float32")
    x[HOURLY_TARGET] = pd.to_numeric(h[HOURLY_TARGET], errors="coerce") if HOURLY_TARGET in h else np.nan
    return x


def _colonnes(x: pd.DataFrame) -> list[str]:
    return [c for c in x.columns if c not in CLES + [HOURLY_TARGET]]


def _somme_par_jour(x: pd.DataFrame, pred: np.ndarray, borne: float) -> pd.DataFrame:
    p = pd.Series(np.clip(pred, 0.0, borne), index=x.index)
    g = p.groupby([x["station_id"], x["date"]])
    out = pd.DataFrame({"hor_somme": g.sum(), "hor_n": g.size()})
    out["hor_moy24"] = g.mean() * 24
    out["hor_n05"] = (p > 0.5).groupby([x["station_id"], x["date"]]).sum()
    out["hor_max"] = g.max()
    return out[COLONNES_JOUR]


class ModeleHoraire:
    """Régression de `h` heure par heure (perte L2 : la somme des espérances estime dh)."""

    def __init__(self, random_state: int = 0, n_plis: int = 4, max_lignes: int = 800_000,
                 regime: bool = False, rupture_continue: bool = False):
        self.random_state = random_state
        self.regime = regime
        self.rupture_continue = rupture_continue
        self.n_plis = n_plis
        self.max_lignes = max_lignes

    def _ajuster(self, x: pd.DataFrame) -> HistGradientBoostingRegressor:
        if len(x) > self.max_lignes:
            x = x.sample(self.max_lignes, random_state=self.random_state)
        m = HistGradientBoostingRegressor(loss="squared_error", random_state=self.random_state, **HP)
        return m.fit(x[self.colonnes_], x[HOURLY_TARGET].to_numpy(float))

    def fit_hors_pli(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
        """Apprend le modèle final et renvoie les variables journalières hors pli des jours d'entraînement."""
        x = table(hourly, jours, self.regime, self.rupture_continue)
        # h = fraction mouillée de l'heure (0 à 1, somme sur 24 h = dh) ; les rares valeurs > 1
        # (14 sur 3,4 millions, mesurées le 15/12) sont des erreurs de mesure, écartées.
        appris = x[x[HOURLY_TARGET].between(0, 1)]
        if appris.empty:
            raise ValueError("use_horaire : aucune valeur de h dans les heures d'entraînement")
        self.colonnes_ = _colonnes(x)
        self.borne_ = 1.0
        pred = np.full(len(x), np.nan)
        stations = x["station_id"].to_numpy()
        n_plis = min(self.n_plis, appris["station_id"].nunique())
        if n_plis >= 2:
            for tr, va in GroupKFold(n_splits=n_plis).split(appris, groups=appris["station_id"]):
                m = self._ajuster(appris.iloc[tr])
                st_va = set(appris["station_id"].iloc[va])
                masque = np.isin(stations, list(st_va))
                pred[masque] = m.predict(x.loc[masque, self.colonnes_])
        self.modele_ = self._ajuster(appris)
        if n_plis < 2:   # trop peu de stations : prédiction en échantillon (tests seulement)
            pred = self.modele_.predict(x[self.colonnes_])
        return _somme_par_jour(x, pred, self.borne_)

    def variables(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
        """Variables journalières des jours à prédire, avec le modèle final (h n'est pas lue)."""
        x = table(hourly.drop(columns=[HOURLY_TARGET], errors="ignore"), jours,
                  self.regime, self.rupture_continue)
        if x.empty:
            return pd.DataFrame(columns=COLONNES_JOUR)
        return _somme_par_jour(x, self.modele_.predict(x[self.colonnes_]), self.borne_)


def joindre(X: pd.DataFrame, var: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les variables journalières à X (NaN pour un jour sans heures)."""
    cle = pd.MultiIndex.from_frame(X[CLES])
    return X.assign(**{c: var[c].reindex(cle).to_numpy() if c in var else np.nan for c in COLONNES_JOUR})
