"""Modèle horaire v2 (D1, booléen `use_horaire_v2` de Model) : version « pleine puissance » de src/horaire.py.

Différences avec la v1 (docs/recherche/pistes_sous_2h.md, piste 1) :
- toutes les heures d'entraînement (la v1 en tire 800 000 sur environ 3,4 millions) ;
- variables temporelles longues : décalages et avances jusqu'à 24 h, cumuls sur 24 h, temps depuis la
  dernière pluie, élévation du soleil et heures de nuit (calculées depuis latitude, longitude et date,
  sans source externe), surface exposée (`i5`) sous le point de rosée ;
- moteur XGBoost (objectif `reg:logistic`, cible h dans [0, 1], GPU s'il passe l'essai de
  src/gpu.py), repli sur HistGradientBoostingRegressor si xgboost n'est pas installé ;
- deuxième passe : les prédictions hors pli des heures voisines deviennent des variables d'un second
  modèle (persistance du mouillage) ;
- poids des lignes par année (poids réduit avant 2019, même règle que le modèle journalier).

Fuites évitées comme en v1 : seules les heures des jours passés à fit sont lues ; les variables des
lignes d'entraînement du modèle journalier viennent de prédictions hors pli (GroupKFold par station) ;
en prédiction, `h` n'est jamais lue. Les variables sont calculées par segment continu (pas de décalage
à travers un trou de plus d'une heure).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

from .data import HOURLY_TARGET
from .horaire import CLES, COLONNES_JOUR, META, VARIABLES, _point_de_rosee, _somme_par_jour
from .features.regime import regime_part_reseau, regime_post2018

# Hyperparamètres du moteur XGBoost (non réglés : réglage court prévu, piste 1).
HP_XGB = dict(n_estimators=400, learning_rate=0.08, max_depth=0, max_leaves=127, grow_policy="lossguide",
              min_child_weight=20.0, subsample=0.8, colsample_bytree=0.7, reg_lambda=1.0,
              max_bin=128, tree_method="hist")
HP_HGB = dict(max_iter=400, learning_rate=0.08, max_leaf_nodes=127, min_samples_leaf=200,
              early_stopping=False)
DECALAGES = (1, 2, 3, 6, 12, 24)
AVANCES = (1, 2, 3, 6)
DECALAGES_P = (1, 2, 3, 4, 6)   # deuxième passe : prédictions des heures voisines
AVANCES_P = (1, 2, 3)


def elevation_solaire(lat: np.ndarray, lon: np.ndarray, t_utc: pd.Series) -> np.ndarray:
    """Élévation du soleil (degrés) au milieu de l'heure UTC, formules usuelles (déclinaison de Cooper,
    équation du temps de Spencer). Aucune donnée externe."""
    t = pd.to_datetime(t_utc) - pd.Timedelta(minutes=30)   # heure = fin d'intervalle
    doy = t.dt.day_of_year.to_numpy(dtype=float)
    heure = (t.dt.hour + t.dt.minute / 60).to_numpy(dtype=float)
    g = 2 * np.pi / 365 * (doy - 1 + (heure - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g)
                    - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
            + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    temps_solaire = heure * 60 + eqt + 4 * lon
    angle = np.deg2rad(temps_solaire / 4 - 180)
    phi = np.deg2rad(lat)
    sin_el = np.sin(phi) * np.sin(decl) + np.cos(phi) * np.cos(decl) * np.cos(angle)
    return np.rad2deg(np.arcsin(np.clip(sin_el, -1, 1))).astype("float32")


def _compteur_depuis(evt: pd.Series, segment: pd.Series, plafond: float) -> pd.Series:
    """Heures écoulées depuis le dernier événement vrai dans le segment (plafond si aucun)."""
    pos = pd.Series(np.arange(len(evt), dtype=float), index=evt.index)
    dernier = pos.where(evt.to_numpy()).groupby(segment).ffill()
    return (pos - dernier).fillna(plafond).clip(upper=plafond).astype("float32")


def _cumul(serie: pd.Series, segment: pd.Series, k: int) -> pd.Series:
    c = serie.groupby(segment).cumsum()
    return (c - c.groupby(segment).shift(k).fillna(0)).astype("float32")


def _indicatrice(cond: pd.Series, *entrees: pd.Series) -> pd.Series:
    """1.0 si `cond`, 0.0 sinon, NaN si une des entrées manque (pas de « faux zéro »)."""
    manque = np.zeros(len(cond), dtype=bool)
    for e in entrees:
        manque |= e.isna().to_numpy()
    return pd.Series(np.where(manque, np.nan, cond.to_numpy(dtype=float)), index=cond.index, dtype="float32")


def table_v2(hourly: pd.DataFrame, jours: pd.DataFrame, regime: bool = False,
             rupture_continue: bool = False, gel: bool = False) -> pd.DataFrame:
    """Variables horaires v2 des jours de `jours` (colonnes station_id, date et META)."""
    cles = jours[CLES + [c for c in META if c in jours.columns]].drop_duplicates(CLES)
    h = hourly.merge(cles, on=CLES, how="inner")
    h = h.sort_values(["station_id", "datetime"]).reset_index(drop=True)
    x = h[CLES + [c for c in META if c in h.columns]].copy()
    for v in VARIABLES:
        x[v] = pd.to_numeric(h[v], errors="coerce").astype("float32") if v in h else np.float32("nan")
    td = _point_de_rosee(x["t"], x["u"]).astype("float32")
    x["dep"] = (x["t"] - td).astype("float32")
    x["i5_t"] = (x["i5"] - x["t"]).astype("float32")
    x["i5_td"] = (x["i5"] - td).astype("float32")       # surface exposée sous le point de rosée si < 0
    heure = h["datetime"].dt.hour
    x["h_sin"], x["h_cos"] = np.sin(2 * np.pi * heure / 24), np.cos(2 * np.pi * heure / 24)
    doy = h["date"].dt.day_of_year
    x["doy_sin"], x["doy_cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    if regime:
        x["regime_post2018"] = regime_post2018(h["date"]).to_numpy()
    if rupture_continue:
        x["regime_part_reseau"] = regime_part_reseau(h["date"]).to_numpy()
    lat = pd.to_numeric(x.get("latitude", pd.Series(np.nan, index=x.index)), errors="coerce").to_numpy()
    lon = pd.to_numeric(x.get("longitude", pd.Series(np.nan, index=x.index)), errors="coerce").to_numpy()
    x["soleil"] = elevation_solaire(lat, lon, h["datetime"])

    pas = h.groupby("station_id")["datetime"].diff()
    segment = (pas != pd.Timedelta(hours=1)).cumsum()
    par_seg = x.groupby(segment)
    nouv = {}
    for v in ("u", "dep", "i5_td", "rg", "vt", "t"):
        for k in DECALAGES:
            nouv[f"{v}_m{k}"] = par_seg[v].shift(k)
        for k in AVANCES:
            nouv[f"{v}_p{k}"] = par_seg[v].shift(-k)
    pluie = x["rr"].fillna(0)
    for nom, serie in (("rr", pluie), ("hu90", (x["u"] >= 90).astype("float32")),
                       ("hu95", (x["u"] >= 95).astype("float32")),
                       ("dep1", (x["dep"] <= 1).astype("float32")),
                       ("i5sat", (x["i5_td"] <= 0).astype("float32"))):
        for k in (3, 6, 12, 24):
            nouv[f"{nom}_{k}h"] = _cumul(serie, segment, k)
    # Cumuls vers l'avant (pluie et saturation des heures qui suivent) : série inversée par segment.
    inv = x.index[::-1]
    for nom, serie in (("rr", pluie), ("hu90", (x["u"] >= 90).astype("float32"))):
        s_inv = serie.loc[inv]
        seg_inv = segment.loc[inv]
        for k in (3, 6):
            nouv[f"{nom}_av{k}h"] = _cumul(s_inv, seg_inv, k).loc[x.index]
    nouv["depuis_pluie"] = _compteur_depuis(pluie > 0.2, segment, 96.0)
    nouv["depuis_jour"] = _compteur_depuis(x["soleil"] > 0, segment, 18.0)   # heures depuis le coucher
    nouv["depuis_nuit"] = _compteur_depuis(x["soleil"] <= 0, segment, 18.0)  # heures depuis le lever
    if gel:
        # Gel (proposition de pain_d_epice, 16/12) : le capteur d'humectation compte mal la glace
        # (P(h = 1 | u >= 95) : 0,70 au-dessus de 2 °C, 0,14 sous -2 °C, données d'entraînement).
        # Indicatrices fixes, rien d'appris : l'arbre coupe net à 0 °C au lieu de combiner t et u.
        gel_t = _indicatrice(x["t"] <= 0, x["t"])
        gel_i5 = _indicatrice(x["i5"] <= 0, x["i5"])
        givre = _indicatrice((x["t"] <= 0) & (x["u"] >= 95), x["t"], x["u"])
        givre_i5 = _indicatrice((x["i5"] <= 0) & (x["i5_td"] <= 0), x["i5"], x["i5_td"])
        nouv["gel_t"], nouv["gel_i5"], nouv["givre"], nouv["givre_i5"] = gel_t, gel_i5, givre, givre_i5
        for nom, serie in (("gel_t", gel_t), ("givre", givre)):
            for k in (6, 24):
                nouv[f"{nom}_{k}h"] = _cumul(serie.fillna(0), segment, k)
    rg_jour = x["rg"].fillna(0).where(x["soleil"] > 0, 0.0)
    nouv["rg_24h"] = _cumul(rg_jour, segment, 24)
    nouv["vt_moy6"] = (_cumul(x["vt"].fillna(0), segment, 6) / 6).astype("float32")
    x = pd.concat([x, pd.DataFrame(nouv, index=x.index).astype("float32")], axis=1)
    x["_segment"] = segment.to_numpy()
    x[HOURLY_TARGET] = pd.to_numeric(h[HOURLY_TARGET], errors="coerce") if HOURLY_TARGET in h else np.nan
    return x


def _colonnes(x: pd.DataFrame) -> list[str]:
    return [c for c in x.columns if c not in CLES + [HOURLY_TARGET, "_segment"]]


def _voisins(x: pd.DataFrame, p: np.ndarray) -> pd.DataFrame:
    """Variables de deuxième passe : prédictions des heures voisines, dans le même segment."""
    ps = pd.Series(p.astype("float32"), index=x.index)
    g = ps.groupby(x["_segment"].to_numpy())
    out = {"p0": ps}
    for k in DECALAGES_P:
        out[f"p_m{k}"] = g.shift(k)
    for k in AVANCES_P:
        out[f"p_p{k}"] = g.shift(-k)
    out["p_moy_m6"] = (_cumul(ps.fillna(0), x["_segment"], 6) / 6).astype("float32")
    return pd.DataFrame(out, index=x.index).astype("float32")


def _xgb_disponible() -> bool:
    try:
        import xgboost  # noqa: F401
        return True
    except ImportError:
        return False


def _device_xgb() -> str:
    """'cuda' si XGBoost s'entraîne sans erreur sur le GPU (essai isolé, src/gpu.py), sinon 'cpu'."""
    from .gpu import device_xgb
    return device_xgb()


class ModeleHoraireV2:
    """Régression de `h` heure par heure, deux passes, toutes les heures d'entraînement."""

    def __init__(self, random_state: int = 0, n_plis: int = 4, regime: bool = False,
                 rupture_continue: bool = False, passe2: bool = True, poids_annees=None,
                 moteur: str = "auto", hp: dict | None = None, gel: bool = False):
        self.random_state = random_state
        self.n_plis = n_plis
        self.regime = regime
        self.rupture_continue = rupture_continue
        self.passe2 = passe2
        self.poids_annees = poids_annees   # fonction (années np.ndarray) -> poids, ou None
        self.moteur = moteur
        self.hp = hp
        self.gel = gel

    def _moteur(self) -> str:
        if self.moteur != "auto":
            return self.moteur
        return "xgb" if _xgb_disponible() else "hgb"

    def _ajuster(self, X: pd.DataFrame, y: np.ndarray, w: np.ndarray | None):
        if self.moteur_ == "xgb":
            import xgboost as xgb
            hp = {**HP_XGB, **(self.hp or {})}
            m = xgb.XGBRegressor(objective="reg:logistic", random_state=self.random_state,
                                 device=self.device_, n_jobs=-1, verbosity=0, **hp)
            try:
                return m.fit(X, y, sample_weight=w)
            except Exception as e:   # erreur CUDA levée en cours de fit : reprise sur CPU
                if self.device_ == "cpu":
                    raise
                from .gpu import passer_au_cpu
                passer_au_cpu("xgboost", e)
                self.device_ = "cpu"
                return m.set_params(device="cpu").fit(X, y, sample_weight=w)
        # Repli scikit-learn : n_estimators (nom XGBoost) devient max_iter ; les autres clés propres à
        # XGBoost sont ignorées.
        surcharges = {("max_iter" if k == "n_estimators" else k): v for k, v in (self.hp or {}).items()
                      if k in ("n_estimators", "learning_rate") or k in HP_HGB}
        hp = {**HP_HGB, **surcharges}
        m = HistGradientBoostingRegressor(loss="squared_error", random_state=self.random_state, **hp)
        return m.fit(X, y, sample_weight=w)

    @staticmethod
    def _predire(m, X: pd.DataFrame) -> np.ndarray:
        return np.clip(m.predict(X), 0.0, 1.0)

    def _poids(self, x: pd.DataFrame) -> np.ndarray | None:
        if self.poids_annees is None:
            return None
        return np.asarray(self.poids_annees(pd.to_datetime(x["date"]).dt.year.to_numpy()), dtype=float)

    def _hors_pli(self, X: pd.DataFrame, y: np.ndarray, w, stations: np.ndarray, appris: np.ndarray):
        """Prédictions hors pli (GroupKFold par station) sur toutes les lignes, modèle final."""
        pred = np.full(len(X), np.nan)
        st_appris = stations[appris]
        n_plis = min(self.n_plis, len(np.unique(st_appris)))
        idx_appris = np.flatnonzero(appris)
        if n_plis >= 2:
            for tr, va in GroupKFold(n_splits=n_plis).split(idx_appris, groups=st_appris):
                i_tr = idx_appris[tr]
                m = self._ajuster(X.iloc[i_tr], y[i_tr], None if w is None else w[i_tr])
                masque = np.isin(stations, np.unique(st_appris[va]))
                pred[masque] = self._predire(m, X.loc[masque])
        final = self._ajuster(X.iloc[idx_appris], y[idx_appris], None if w is None else w[idx_appris])
        if n_plis < 2:
            pred = self._predire(final, X)
        return pred, final

    def fit_hors_pli(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
        self.moteur_ = self._moteur()
        self.device_ = _device_xgb() if self.moteur_ == "xgb" else "cpu"
        x = table_v2(hourly, jours, self.regime, self.rupture_continue, getattr(self, "gel", False))
        y = x[HOURLY_TARGET].to_numpy(float)
        appris = (y >= 0) & (y <= 1)   # NaN exclus ; valeurs > 1 = erreurs de mesure (v1)
        if not appris.any():
            raise ValueError("use_horaire_v2 : aucune valeur de h dans les heures d'entraînement")
        y = np.where(appris, y, 0.0)
        w = self._poids(x)
        stations = x["station_id"].to_numpy()
        self.colonnes_ = _colonnes(x)
        X1 = x[self.colonnes_]
        pred, self.modele_ = self._hors_pli(X1, y, w, stations, appris)
        self.modele2_ = None
        if self.passe2:
            X2 = pd.concat([X1, _voisins(x, pred)], axis=1)
            self.colonnes2_ = list(X2.columns)
            pred, self.modele2_ = self._hors_pli(X2, y, w, stations, appris)
        return _somme_par_jour(x, pred, 1.0)

    def variables(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
        x = table_v2(hourly.drop(columns=[HOURLY_TARGET], errors="ignore"), jours,
                     self.regime, self.rupture_continue, getattr(self, "gel", False))
        if x.empty:
            return pd.DataFrame(columns=COLONNES_JOUR)
        X1 = x[self.colonnes_]
        pred = self._predire(self.modele_, X1)
        if self.modele2_ is not None:
            X2 = pd.concat([X1, _voisins(x, pred)], axis=1)[self.colonnes2_]
            pred = self._predire(self.modele2_, X2)
        return _somme_par_jour(x, pred, 1.0)
