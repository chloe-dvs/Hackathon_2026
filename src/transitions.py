"""Modèle à deux états mouillé / sec (booléen `use_transitions` de Model), issu du script AS1.

Les modèles horaires prédisent chaque heure séparément puis font la somme. Ici, un XGBoost horaire
(objectif reg:logistic, cible h dans [0, 1]) apprend la probabilité d'être mouillé à l'heure t sachant
l'état de l'heure t-1 (variable `etat_prec`, vrai état de h à t-1 pendant l'apprentissage) :
    a_t = P(mouillé à t | mouillé à t-1, météo)   (persistance, séchage)
    b_t = P(mouillé à t | sec à t-1, météo)       (apparition : rosée, pluie, brouillard)
Les 24 heures du jour J sont enchaînées par programmation dynamique sur (état, nombre d'heures mouillées),
après 24 heures de chauffe sur la veille : on obtient la loi P(K = k), k = 0..24, du nombre d'heures
mouillées. Variables journalières `tr_*` : espérance, médiane (optimale pour la MAE), P(K = 0),
P(K >= 22), quartiles. Dans Model, elles entrent dans le modèle journalier (hors pli pour les jours
d'entraînement, comme src/horaire_v2.py) et la prédiction finale mélange le modèle journalier et la
médiane `tr_med` (poids `poids_transitions`).

Mesures (PC d'Antoine, 17/12, experiments/as1/as1.py, 1 graine, MAE moyenne par climat) : CV fixe
2,861 contre 2,893 pour D3 (7 climats sur 7), pli 2025 2,805 contre 2,880 pour D1.

Règles (docs/REGLES_DONNEES.md) : tout est appris dans fit sur les lignes autorisées ; h n'est jamais
lue en prédiction ; l'état précédent d'apprentissage n'est lu que si l'heure précédente appartient à
un jour d'entraînement.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from . import horaire_v2
from .data import HOURLY_TARGET

CLES = ["station_id", "date"]
COLONNES_JOUR = ["tr_moy", "tr_med", "tr_p0", "tr_psat", "tr_q25", "tr_q75"]
SEUIL_MOUILLE = 0.5          # état « mouillé » de l'heure précédente : h >= 0,5
SEUIL_SATURE = 22            # jour saturé : au moins 22 heures mouillées
TAILLE_LOT = 500_000         # prédiction par lots (mémoire)
# Hyperparamètres XGBoost : ceux de l'horaire v2 (src/horaire_v2.HP_XGB, lus à l'appel), sauf surcharge.
HP_AS1: dict = {}



def _creneau(x: pd.DataFrame) -> np.ndarray:
    """Créneau horaire 1..24 (colonne `heure` du kit) retrouvé depuis h_sin / h_cos de table_v2.

    table_v2 calcule l'heure de `datetime` = date_j + heure : l'heure 24 tombe à 0 h le lendemain.
    """
    angle = np.arctan2(x["h_sin"].to_numpy(float), x["h_cos"].to_numpy(float))
    heure = np.rint(angle * 24 / (2 * np.pi)).astype(int) % 24
    return np.where(heure == 0, 24, heure)


def _avec_veilles(jours: pd.DataFrame) -> pd.DataFrame:
    """Jours demandés plus leurs veilles (pour la chauffe de la chaîne), métadonnées de station comprises."""
    meta = [c for c in horaire_v2.META if c in jours.columns]
    base = jours[CLES + meta].drop_duplicates(CLES)
    veilles = base.assign(date=base["date"] - pd.Timedelta(days=1))
    return pd.concat([base, veilles]).drop_duplicates(CLES).reset_index(drop=True)


def _stationnaire(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Probabilité d'être mouillé à l'équilibre d'une chaîne à deux états de transitions (a, b)."""
    return np.clip(b / np.clip(1.0 - a + b, 1e-6, None), 0.0, 1.0)


def loi_du_jour(A: np.ndarray, B: np.ndarray, Av: np.ndarray, Bv: np.ndarray) -> np.ndarray:
    """Loi du nombre d'heures mouillées du jour J, tableau (n, 25).

    A, B : (n, 24) transitions a_t et b_t des 24 heures de J ; Av, Bv : idem pour la veille (NaN si absente).
    Une heure manquante de la veille laisse l'état inchangé ; une heure manquante de J prend la moyenne
    des transitions de J. Un jour sans aucune heure renvoie une ligne de NaN.
    """
    n = len(A)
    # Heures manquantes du jour J : moyenne du jour.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        a_moy, b_moy = np.nanmean(A, axis=1), np.nanmean(B, axis=1)
        av_moy, bv_moy = np.nanmean(Av, axis=1), np.nanmean(Bv, axis=1)
    vide = np.isnan(a_moy)
    A = np.where(np.isnan(A), a_moy[:, None], A)
    B = np.where(np.isnan(B), b_moy[:, None], B)
    # Départ : loi stationnaire des transitions moyennes de la veille (sinon de J), puis 24 h de chauffe.
    p = np.where(np.isnan(av_moy), _stationnaire(a_moy, b_moy), _stationnaire(av_moy, bv_moy))
    p = np.nan_to_num(p, nan=0.3)
    for t in range(24):
        ok = ~np.isnan(Av[:, t])
        p = np.where(ok, p * np.nan_to_num(Av[:, t]) + (1 - p) * np.nan_to_num(Bv[:, t]), p)
    # Programmation dynamique sur (état, nombre d'heures mouillées).
    P = np.zeros((n, 2, 25))
    P[:, 1, 0], P[:, 0, 0] = p, 1 - p
    for t in range(24):
        a, b = A[:, t:t + 1], B[:, t:t + 1]
        vers_mouille = P[:, 1, :] * a + P[:, 0, :] * b
        vers_sec = P[:, 1, :] * (1 - a) + P[:, 0, :] * (1 - b)
        P = np.zeros_like(P)
        P[:, 1, 1:] = vers_mouille[:, :-1]
        P[:, 0, :] = vers_sec
    loi = P.sum(axis=1)
    loi[vide] = np.nan
    return loi


def resumer(loi: np.ndarray) -> np.ndarray:
    """Variables tr_* (ordre de COLONNES_JOUR) d'une loi (n, 25)."""
    k = np.arange(25, dtype=float)
    cdf = np.cumsum(loi, axis=1)

    def quantile(q: float) -> np.ndarray:
        r = (cdf >= q - 1e-9).argmax(axis=1).astype(float)
        r[np.isnan(cdf[:, -1])] = np.nan
        return r

    return np.column_stack([
        loi @ k, quantile(0.5), loi[:, 0], loi[:, SEUIL_SATURE:].sum(axis=1), quantile(0.25), quantile(0.75),
    ])


class ModeleTransitions:
    """Transitions horaires mouillé / sec apprises par XGBoost, loi journalière par programmation dynamique."""

    def __init__(self, random_state: int = 0, n_plis: int = 4, regime: bool = True,
                 rupture_continue: bool = False, poids_annees=None, hp: dict | None = None):
        self.random_state = random_state
        self.n_plis = n_plis
        self.regime = regime
        self.rupture_continue = rupture_continue
        self.poids_annees = poids_annees   # fonction (années np.ndarray) -> poids, ou None
        self.hp = hp

    # Table horaire ---------------------------------------------------------------------------------

    def _table(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
        """Variables horaires de table_v2 sur les jours et leurs veilles, avec le créneau et l'appartenance."""
        x = horaire_v2.table_v2(hourly, _avec_veilles(jours), self.regime, self.rupture_continue)
        x["_creneau"] = _creneau(x)
        demandes = pd.MultiIndex.from_frame(jours[CLES].drop_duplicates())
        x["_dans_jours"] = pd.MultiIndex.from_frame(x[CLES]).isin(demandes)
        return x

    @staticmethod
    def _colonnes(x: pd.DataFrame) -> list[str]:
        exclues = set(CLES) | {HOURLY_TARGET, "_segment", "_creneau", "_dans_jours"}
        return [c for c in x.columns if c not in exclues]

    @staticmethod
    def _apprentissage(x: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Lignes d'apprentissage et état précédent (vrai état de h à t-1, même segment continu).

        Heure t et heure t-1 dans des jours d'entraînement, h valide (0 à 1) aux deux heures.
        """
        h = pd.to_numeric(x[HOURLY_TARGET], errors="coerce")
        seg = x["_segment"].to_numpy()
        h_prec = h.groupby(seg).shift(1)
        dans_prec = x["_dans_jours"].groupby(seg).shift(1).fillna(False).astype(bool)
        ok = (x["_dans_jours"] & h.between(0, 1) & h_prec.between(0, 1) & dans_prec).to_numpy()
        etat = (h_prec.to_numpy() >= SEUIL_MOUILLE).astype("float32")
        return ok, etat

    # Moteur ----------------------------------------------------------------------------------------

    def _ajuster(self, X: pd.DataFrame, y: np.ndarray, w: np.ndarray | None):
        import xgboost as xgb
        hp = {**horaire_v2.HP_XGB, **HP_AS1, **(self.hp or {})}
        m = xgb.XGBRegressor(objective="reg:logistic", random_state=self.random_state,
                             device=self.device_, n_jobs=-1, verbosity=0, **hp)
        try:
            return m.fit(X, y, sample_weight=w)
        except Exception as e:   # erreur CUDA en cours de fit : reprise sur CPU (comme src/horaire_v2.py)
            if self.device_ == "cpu":
                raise
            from .gpu import passer_au_cpu
            passer_au_cpu("xgboost", e)
            self.device_ = "cpu"
            return m.set_params(device="cpu").fit(X, y, sample_weight=w)

    def _transitions(self, modele, X: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """a_t (état précédent mouillé) et b_t (sec) pour chaque ligne de X, par lots."""
        a = np.empty(len(X), dtype="float32")
        b = np.empty(len(X), dtype="float32")
        for d in range(0, len(X), TAILLE_LOT):
            lot = X.iloc[d:d + TAILLE_LOT]
            a[d:d + len(lot)] = modele.predict(lot.assign(etat_prec=np.float32(1.0)))
            b[d:d + len(lot)] = modele.predict(lot.assign(etat_prec=np.float32(0.0)))
        return np.clip(a, 0.0, 1.0), np.clip(b, 0.0, 1.0)

    def _jours_depuis(self, x: pd.DataFrame, a: np.ndarray, b: np.ndarray, jours: pd.DataFrame,
                      lignes: np.ndarray | None = None) -> pd.DataFrame:
        """Variables tr_* des jours `jours`, depuis les transitions des lignes `lignes` de x (toutes si None)."""
        cles = jours[CLES].drop_duplicates().reset_index(drop=True)
        index = pd.MultiIndex.from_frame(cles)
        sel = slice(None) if lignes is None else lignes
        st = x["station_id"].to_numpy()[sel]
        dt = x["date"].to_numpy()[sel]
        cr = x["_creneau"].to_numpy()[sel] - 1
        a, b = a[sel], b[sel]
        n = len(cles)
        A, B, Av, Bv = (np.full((n, 24), np.nan) for _ in range(4))
        i_j = index.get_indexer(pd.MultiIndex.from_arrays([st, dt]))
        i_v = index.get_indexer(pd.MultiIndex.from_arrays([st, pd.DatetimeIndex(dt) + pd.Timedelta(days=1)]))
        for i, M, N in ((i_j, A, B), (i_v, Av, Bv)):
            ok = (i >= 0) & (cr >= 0) & (cr < 24)
            M[i[ok], cr[ok]] = a[ok]
            N[i[ok], cr[ok]] = b[ok]
        return pd.DataFrame(resumer(loi_du_jour(A, B, Av, Bv)), index=index, columns=COLONNES_JOUR)

    # Interface (comme ModeleHoraireV2) ---------------------------------------------------------------

    def _preparer(self, hourly: pd.DataFrame, jours: pd.DataFrame):
        from .gpu import device_xgb
        self.device_ = device_xgb()
        x = self._table(hourly, jours)
        ok, etat = self._apprentissage(x)
        if not ok.any():
            raise ValueError("AS1 : aucune heure d'entraînement avec h et l'état précédent connus")
        self.colonnes_ = self._colonnes(x)
        X = x[self.colonnes_].astype("float32")
        X["etat_prec"] = etat
        y = pd.to_numeric(x[HOURLY_TARGET], errors="coerce").to_numpy(float)
        w = None
        if self.poids_annees is not None:
            w = np.asarray(self.poids_annees(pd.to_datetime(x["date"]).dt.year.to_numpy()), dtype=float)
        return x, X, y, w, ok

    def fit(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> "ModeleTransitions":
        """Modèle final seulement (mode seul)."""
        x, X, y, w, ok = self._preparer(hourly, jours)
        self.modele_ = self._ajuster(X.loc[ok], y[ok], None if w is None else w[ok])
        return self

    def fit_hors_pli(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
        """Modèle final, et variables tr_* hors pli (GroupKFold interne par station) des jours `jours`."""
        x, X, y, w, ok = self._preparer(hourly, jours)
        st = x["station_id"].to_numpy()
        st_ok = np.unique(st[ok])
        sorties = []
        n_plis = min(self.n_plis, len(st_ok))
        if n_plis >= 2:
            for tr, va in GroupKFold(n_splits=n_plis).split(st_ok, groups=st_ok):
                app = ok & np.isin(st, st_ok[tr])
                m = self._ajuster(X.loc[app], y[app], None if w is None else w[app])
                lignes = np.flatnonzero(np.isin(st, st_ok[va]))
                a, b = self._transitions(m, X.iloc[lignes])
                aa, bb = np.full(len(X), np.nan), np.full(len(X), np.nan)
                aa[lignes], bb[lignes] = a, b
                jv = jours[jours["station_id"].isin(st_ok[va])]
                sorties.append(self._jours_depuis(x, aa, bb, jv, lignes))
        self.modele_ = self._ajuster(X.loc[ok], y[ok], None if w is None else w[ok])
        if n_plis < 2:   # trop peu de stations (tests seulement) : en échantillon
            a, b = self._transitions(self.modele_, X)
            sorties = [self._jours_depuis(x, a, b, jours)]
        return pd.concat(sorties)

    def variables(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
        """Variables tr_* des jours à prédire, avec le modèle final ; h n'est jamais lue."""
        x = self._table(hourly.drop(columns=[HOURLY_TARGET], errors="ignore"), jours)
        if x.empty:
            return pd.DataFrame(columns=COLONNES_JOUR)
        X = x[self.colonnes_].astype("float32")
        a, b = self._transitions(self.modele_, X)
        return self._jours_depuis(x, a, b, jours)


def joindre(X: pd.DataFrame, var: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les variables tr_* à X (NaN pour un jour sans heures)."""
    cle = pd.MultiIndex.from_frame(X[CLES])
    var = var[~var.index.duplicated()]
    return X.assign(**{c: var[c].reindex(cle).to_numpy() for c in COLONNES_JOUR})

