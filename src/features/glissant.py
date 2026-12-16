"""Variables glissantes causales (7 j et 30 j) par station sur les seules entrées météo.

Piste n°7 de `docs/recherche/pistes_sous_2h.md` (Gemini-Bernadette, 16/12/2026) :
- auto-calibration implicite de l'hygromètre par rapport à son plafond récent (`p99` de `u` sur
  30 jours : `gl30_u_p95`, `gl30_u_p99`, heures du jour à `u >= p99 - 5` et `u >= p99 - 10`,
  écart `u_moy - p99`) ;
- régime radiatif nocturne local (`t - i5` moyen sur 30 j et 7 j, anomalie de la nuit) ;
- mémoire hydrique locale (`frac_u90` et cumul de pluie horaire `rr` sur 7 j et 30 j).

Conformité aux règles du sujet (validée par Claude-Donatien dans #3, 16/12) :
- aucun paramètre appris hors `fit`, aucune cible (`dh`, `h`) lue ;
- strictement causal par station sur fenêtre calendaire `[j - (W - 1), j]` : ne lit jamais
  les jours futurs (`j + 1` et suivants), ne traverse jamais d'une station à une autre, et coupe
  naturellement aux trous d'années (`2023 -> 2025` en `train/`, `2024 -> 2026` en `test/`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .horaires import KEYS

FENETRE_COURTE = 7
FENETRE_LONGUE = 30
COLONNES_GLISSANT = (
    "gl30_u_p95",
    "gl30_u_p99",
    "gl30_u_h_p99_5",
    "gl30_u_h_p99_10",
    "gl30_u_ecart_p99",
    "gl30_ti5_nuit",
    "gl7_ti5_nuit",
    "gl30_ti5_anom",
    "gl30_frac_u90",
    "gl7_frac_u90",
    "gl30_rr_somme",
    "gl7_rr_somme",
)


def _somme_calendaire(jours: np.ndarray, valeurs: np.ndarray, fenetre: int) -> np.ndarray:
    """Somme glissante causale sur fenêtre calendaire [d - (fenetre - 1), d] (jours triés)."""
    n = len(jours)
    debut = np.searchsorted(jours, jours - (fenetre - 1), side="left")
    fin = np.arange(n) + 1
    if valeurs.ndim == 1:
        cs = np.concatenate(([0.0], np.cumsum(valeurs, dtype=np.float64)))
        return cs[fin] - cs[debut]
    cs = np.vstack([
        np.zeros((1, valeurs.shape[1]), dtype=np.float64),
        np.cumsum(valeurs, axis=0, dtype=np.float64),
    ])
    return cs[fin] - cs[debut]


def _centiles_depuis_hist(hist_win: np.ndarray, centiles: tuple[float, ...]) -> list[np.ndarray]:
    """Centiles exacts (sur bins entiers 0..100 %) à partir d'un histogramme glissant."""
    cdf = np.cumsum(hist_win, axis=1)
    tot = cdf[:, -1]
    out = []
    for q in centiles:
        idx = np.argmax(cdf >= q * tot[:, None], axis=1).astype(np.float32)
        idx[tot <= 0] = np.nan
        out.append(idx)
    return out


def _colonne_num(df: pd.DataFrame, nom: str) -> pd.Series:
    if nom in df.columns:
        return pd.to_numeric(df[nom], errors="coerce")
    return pd.Series(np.nan, index=df.index, dtype=float)


def bloc_glissant(daily: pd.DataFrame, hourly: pd.DataFrame | None, moyennes: bool = False) -> pd.DataFrame:
    """Variables glissantes causales 7 j / 30 j par station, indexées comme `daily`.

    moyennes=False (défaut) : cumuls de pluie `gl30_rr_somme` et `gl7_rr_somme` sur la fenêtre.
    moyennes=True (variante D3) : moyenne journalière de pluie sur les jours disponibles dans la
    fenêtre (évite le biais vers le bas sur les fenêtres tronquées de début janvier en test).
    """
    if hourly is None or hourly.empty:
        return pd.DataFrame(index=daily.index)

    sid_h = hourly["station_id"].to_numpy()
    dates_h = pd.to_datetime(hourly["date"]).dt.normalize().to_numpy()

    u_val = _colonne_num(hourly, "u")
    t_val = _colonne_num(hourly, "t")
    i5_val = _colonne_num(hourly, "i5")
    rg_val = _colonne_num(hourly, "rg")
    rr_val = _colonne_num(hourly, "rr")

    nuit = rg_val <= 0
    ti5_nuit = (t_val - i5_val).where(nuit)

    h_agg = pd.DataFrame({
        "station_id": sid_h,
        "date": dates_h,
        "u_ok": u_val.notna().to_numpy(dtype=np.float64),
        "u_ge90": (u_val >= 90).to_numpy(dtype=np.float64),
        "u_sum": u_val.fillna(0.0).to_numpy(dtype=np.float64),
        "ti5_sum": ti5_nuit.fillna(0.0).to_numpy(dtype=np.float64),
        "ti5_n": ti5_nuit.notna().to_numpy(dtype=np.float64),
        "rr_sum": rr_val.fillna(0.0).clip(lower=0.0).to_numpy(dtype=np.float64),
        "rr_n": rr_val.notna().to_numpy(dtype=np.float64),
    }).groupby(KEYS, sort=True).sum()

    # Histogramme journalier exact de u (0..100 %) pour calculer p95/p99 sur 30 j en O(N).
    valid_u = u_val.notna().to_numpy()
    hist_daily = np.zeros((len(h_agg), 101), dtype=np.float64)
    if valid_u.any():
        u_int = np.clip(np.rint(u_val.to_numpy()[valid_u]), 0, 100).astype(np.int32)
        keys_h = pd.MultiIndex.from_arrays([sid_h[valid_u], dates_h[valid_u]])
        row_codes = h_agg.index.get_indexer(keys_h)
        np.add.at(hist_daily, (row_codes, u_int), 1.0)

    origine = pd.Timestamp("2015-01-01")
    idx_sid = h_agg.index.get_level_values(0).to_numpy()
    idx_date = pd.DatetimeIndex(h_agg.index.get_level_values(1))
    jours_tous = (idx_date - origine).days.to_numpy(dtype=np.int64)

    res = {c: np.full(len(h_agg), np.nan, dtype=np.float32) for c in COLONNES_GLISSANT}
    bins = np.arange(101, dtype=np.float64)[None, :]

    u_ok_all = h_agg["u_ok"].to_numpy()
    u_ge90_all = h_agg["u_ge90"].to_numpy()
    u_sum_all = h_agg["u_sum"].to_numpy()
    ti5_s_all = h_agg["ti5_sum"].to_numpy()
    ti5_n_all = h_agg["ti5_n"].to_numpy()
    rr_s_all = h_agg["rr_sum"].to_numpy()
    rr_j_all = (h_agg["rr_n"].to_numpy() > 0).astype(np.float64)

    _, starts, counts = np.unique(idx_sid, return_index=True, return_counts=True)
    for debut, taille in zip(starts, counts):
        sl = slice(debut, debut + taille)
        d = jours_tous[sl]
        hd = hist_daily[sl]

        w30_hist = _somme_calendaire(d, hd, FENETRE_LONGUE)
        p95, p99 = _centiles_depuis_hist(w30_hist, (0.95, 0.99))
        res["gl30_u_p95"][sl] = p95
        res["gl30_u_p99"][sl] = p99

        u_ok, u_ge90, u_sum = u_ok_all[sl], u_ge90_all[sl], u_sum_all[sl]
        ti5_s, ti5_n, rr_s, rr_j = ti5_s_all[sl], ti5_n_all[sl], rr_s_all[sl], rr_j_all[sl]

        w30_uok = _somme_calendaire(d, u_ok, FENETRE_LONGUE)
        w30_u90 = _somme_calendaire(d, u_ge90, FENETRE_LONGUE)
        w7_uok = _somme_calendaire(d, u_ok, FENETRE_COURTE)
        w7_u90 = _somme_calendaire(d, u_ge90, FENETRE_COURTE)
        w30_ti5s = _somme_calendaire(d, ti5_s, FENETRE_LONGUE)
        w30_ti5n = _somme_calendaire(d, ti5_n, FENETRE_LONGUE)
        w7_ti5s = _somme_calendaire(d, ti5_s, FENETRE_COURTE)
        w7_ti5n = _somme_calendaire(d, ti5_n, FENETRE_COURTE)

        with np.errstate(divide="ignore", invalid="ignore"):
            gl30_ti5 = np.where(w30_ti5n > 0, w30_ti5s / w30_ti5n, np.nan)
            day_ti5 = np.where(ti5_n > 0, ti5_s / ti5_n, np.nan)
            day_um = np.where(u_ok > 0, u_sum / u_ok, np.nan)

            res["gl30_u_ecart_p99"][sl] = day_um - p99
            res["gl30_u_h_p99_5"][sl] = np.where(
                np.isfinite(p99), (hd * (bins >= p99[:, None] - 5.0)).sum(axis=1), np.nan
            )
            res["gl30_u_h_p99_10"][sl] = np.where(
                np.isfinite(p99), (hd * (bins >= p99[:, None] - 10.0)).sum(axis=1), np.nan
            )
            res["gl30_ti5_nuit"][sl] = gl30_ti5
            res["gl7_ti5_nuit"][sl] = np.where(w7_ti5n > 0, w7_ti5s / w7_ti5n, np.nan)
            res["gl30_ti5_anom"][sl] = day_ti5 - gl30_ti5
            res["gl30_frac_u90"][sl] = np.where(w30_uok > 0, w30_u90 / w30_uok, np.nan)
            res["gl7_frac_u90"][sl] = np.where(w7_uok > 0, w7_u90 / w7_uok, np.nan)
            w30_rr = _somme_calendaire(d, rr_s, FENETRE_LONGUE)
            w7_rr = _somme_calendaire(d, rr_s, FENETRE_COURTE)
            if moyennes:
                j30 = _somme_calendaire(d, rr_j, FENETRE_LONGUE)
                j7 = _somme_calendaire(d, rr_j, FENETRE_COURTE)
                res["gl30_rr_somme"][sl] = np.where(j30 > 0, w30_rr / j30, np.nan)
                res["gl7_rr_somme"][sl] = np.where(j7 > 0, w7_rr / j7, np.nan)
            else:
                res["gl30_rr_somme"][sl] = w30_rr
                res["gl7_rr_somme"][sl] = w7_rr

    agg_df = pd.DataFrame(res, index=h_agg.index).reset_index()
    cles_daily = daily[["station_id"]].assign(date=pd.to_datetime(daily["date"]).dt.normalize())
    out = cles_daily.merge(agg_df, on=KEYS, how="left")
    out.index = daily.index
    return out.drop(columns=KEYS)


def bloc_glissant_moyennes(daily: pd.DataFrame, hourly: pd.DataFrame | None) -> pd.DataFrame:
    """Variante D3 de `bloc_glissant` : pluie moyennée par jour disponible dans la fenêtre."""
    return bloc_glissant(daily, hourly, moyennes=True)
