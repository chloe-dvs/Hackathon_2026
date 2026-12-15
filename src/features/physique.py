"""Variables physiques d'humectation calculées heure par heure, puis agrégées par station-jour.

Formules de docs/recherche/modeles_physiques_formules.md (Gemini-Bernadette, PR #31), sans
aucun paramètre appris : tous les coefficients viennent de la littérature citée. Contrat des blocs :
`bloc(daily, hourly) -> DataFrame` indexé comme `daily` (src/data.py).

Unités INRAE (vérifiées sur train/hourly/ par Bernadette) : vt en km/h, rg en J/cm²/h, t et i5 en
°C, u en %, rr en mm/h. Les heures sont en UTC en métropole, en heure locale outre-mer
(experiments/exploration/resultats/fuseaux_horaires.md) : proches de l'heure solaire partout.

Seul bloc_penman est branché dans Model (use_penman) : mesuré le 15/12 avec src.cv, M4 + Penman
gagne 0,083 h en MAE moyenne par climat (7 types sur 7, graines et pli 2025 confirmés). bloc_surface,
bloc_cart et bloc_hysteresis n'apportent rien de plus en sa présence (sous le bruit de 0,02 h) :
gardés ici pour l'étude, non branchés (experiments/RESULTS.md, section « Blocs physiques »).

Les blocs à mémoire (réservoir, hystérésis) enchaînent les heures d'une même station et repartent
de l'état sec après un trou de plus de 2 h. Les données de fit sont déjà filtrées (sans 2024, 2026
ni stations de test) : aucune heure interdite ne peut entrer dans l'état.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .horaires import KEYS, _vers_jour, point_de_rosee

TROU_MAX_H = 2.0          # au-delà, l'état (réservoir, hystérésis) repart de zéro
W_MAX, W_SEUIL = 0.30, 0.01   # mm : capacité du réservoir foliaire et seuil « mouillé »
LAMBDA_MM = 680.6         # W/m² -> mm/h : 2,45e6 J/kg / 3600 s


def _ordonne(hourly: pd.DataFrame) -> pd.DataFrame:
    """Heures triées par station et par datetime, index d'origine conservé."""
    return hourly.sort_values(["station_id", "datetime"], kind="stable")


def _debuts_de_segment(h: pd.DataFrame) -> np.ndarray:
    """True à la première heure d'une station ou après un trou de plus de TROU_MAX_H heures."""
    sid = h["station_id"].to_numpy()
    dt = h["datetime"].diff().dt.total_seconds().to_numpy() / 3600.0
    debut = np.ones(len(h), dtype=bool)
    debut[1:] = (sid[1:] != sid[:-1]) | ~(dt[1:] <= TROU_MAX_H)
    return debut


def _grandeurs(h: pd.DataFrame) -> dict:
    """Grandeurs thermodynamiques horaires communes (FAO-56, Magnus)."""
    t = h["t"].astype(float)
    rh = h["u"].astype(float).clip(1, 100)
    td = point_de_rosee(t, rh)
    i5 = h["i5"].astype(float) if "i5" in h else pd.Series(np.nan, index=h.index)
    es = 0.6108 * np.exp(17.27 * t / (t + 237.3))
    return {
        "t": t, "rh": rh, "td": td, "dpd": t - td,
        "i5": i5, "i5_td": i5.fillna(t) - td,
        "vent": h["vt"].astype(float) / 3.6,                 # km/h -> m/s
        "rg_w": h["rg"].astype(float) * 100.0 / 36.0,        # J/cm²/h -> W/m²
        "rr": h["rr"].astype(float),
        "es": es, "vpd": (es * (1 - rh / 100.0)).clip(lower=0),
    }


def _plus_longue_serie(flag: pd.Series, h: pd.DataFrame) -> pd.Series:
    """Plus longue suite d'heures consécutives où flag est vrai, par station-jour."""
    f = flag.fillna(False).to_numpy(dtype=bool)
    sid, jour = h["station_id"].to_numpy(), h["date"].to_numpy()
    rupture = np.r_[True, (f[1:] != f[:-1]) | (sid[1:] != sid[:-1]) | (jour[1:] != jour[:-1])]
    longueur = pd.Series(f.astype("float32")).groupby(np.cumsum(rupture)).transform("sum").to_numpy()
    return pd.Series(np.where(f, longueur, 0.0), index=h.index).groupby(
        [h["station_id"], h["date"]]).max()


def bloc_surface(daily, hourly):
    """Surface exposée sous le point de rosée : i5 - Td <= 0 signale une condensation radiative."""
    h = _ordonne(hourly)
    g = _grandeurs(h)
    cles = [h["station_id"], h["date"]]
    nuit = h["rg"] <= 0
    agg = pd.DataFrame({
        "sf_i5td_min": g["i5_td"].groupby(cles).min(),
        "sf_i5td_nuit": g["i5_td"].where(nuit).groupby(cles).mean(),
        "sf_i5_sous_td_h": (g["i5_td"] <= 0).astype("float32").groupby(cles).sum(),
        "sf_i5_td1_h": (g["i5_td"] < 1).astype("float32").groupby(cles).sum(),
        "sf_vpd_moy": g["vpd"].groupby(cles).mean(),
    })
    agg["sf_serie95"] = _plus_longue_serie(g["rh"] >= 95, h)
    agg["sf_serie_dpd2"] = _plus_longue_serie(g["dpd"] < 2, h)
    return _vers_jour(daily, agg)


def cart_horaire(g: dict) -> tuple[pd.Series, pd.Series]:
    """Modèle CART/SLD de Gleason et al. (1994), Kim et al. (2002) : (mouillé 0/1, marge continue)."""
    t, rh, u, dpd = g["t"], g["rh"], g["vent"], g["dpd"]
    tp = np.sqrt(t.clip(lower=0))
    s2 = 1.6064 * tp + 0.0036 * t ** 2 + 0.1531 * rh - 0.4599 * u * dpd - 0.0035 * t * rh
    s4 = 0.7921 * tp + 0.0046 * rh ** 2 - 2.3889 * u - 0.0390 * t * u + 1.0613 * u * dpd
    humide = dpd < 3.7
    calme = u < 2.5
    marge = pd.Series(np.select(
        [~humide, calme, rh < 87.8],
        [-(dpd - 3.7), s2 - 14.46, -(87.8 - rh)],
        default=s4 - 37.0), index=t.index)
    mouille = humide & ((calme & (s2 > 14.46)) | (~calme & (rh >= 87.8) & (s4 > 37.0)))
    valide = t.notna() & rh.notna() & u.notna()
    return mouille.where(valide).astype("float32"), marge.where(valide)


def bloc_cart(daily, hourly):
    """CART de Gleason et Kim : seuils publiés de T, HR, vent et écart au point de rosée."""
    h = _ordonne(hourly)
    g = _grandeurs(h)
    mouille, marge = cart_horaire(g)
    avec_pluie = mouille.where(~(g["rr"] > 0), 1.0)
    cles = [h["station_id"], h["date"]]
    agg = pd.DataFrame({
        "ca_dh": mouille.groupby(cles).sum(),
        "ca_dh_pluie": avec_pluie.groupby(cles).sum(),
        "ca_marge_moy": marge.groupby(cles).mean(),
        "ca_marge_max": marge.groupby(cles).max(),
    })
    agg["ca_serie"] = _plus_longue_serie(avec_pluie == 1, h)
    return _vers_jour(daily, agg)


def flux_latent(g: dict) -> pd.Series:
    """Penman-Monteith pour une feuille (Sentelhas et al., 2006) : lambda.E en W/m², < 0 = rosée."""
    t = g["t"]
    s = 4098.0 * g["es"] / (t + 237.3) ** 2
    rb = 180.0 * np.sqrt(0.07 / g["vent"].clip(lower=0.1))
    nuit = g["rg_w"].fillna(0) <= 0
    rl = -25.0 * (t - g["i5"]).clip(lower=0) - 10.0
    rl = rl.where(g["i5"].notna(), np.where(nuit, -40.0, -10.0))
    rn = 0.77 * g["rg_w"].fillna(0) + rl
    return (s * rn + 1200.0 * g["vpd"] / rb) / (s + 0.066)


def reservoir(debut: np.ndarray, pluie: np.ndarray, rosee: np.ndarray, evap: np.ndarray) -> np.ndarray:
    """Stock d'eau foliaire W (mm) après chaque heure : W = clip(W + pluie + rosée - évaporation, 0, W_MAX)."""
    w = np.empty(len(debut))
    stock = 0.0
    for i in range(len(debut)):
        if debut[i]:
            stock = 0.0
        stock = min(max(stock + pluie[i] + rosee[i] - evap[i], 0.0), W_MAX)
        w[i] = stock
    return w


def bloc_penman(daily, hourly):
    """Réservoir foliaire Penman-Monteith : pluie et rosée le remplissent, l'évaporation le vide."""
    h = _ordonne(hourly)
    g = _grandeurs(h)
    le = flux_latent(g)
    rosee = (-le).clip(lower=0).fillna(0) / LAMBDA_MM
    evap = le.clip(lower=0).fillna(0) / LAMBDA_MM
    debut = _debuts_de_segment(h)
    w = pd.Series(reservoir(debut, g["rr"].fillna(0).clip(lower=0).to_numpy(),
                            rosee.to_numpy(), evap.to_numpy()), index=h.index)
    w_avant = w.shift(1).where(~pd.Series(debut, index=h.index), 0.0)   # stock hérité de l'heure précédente
    mouille = (w > W_SEUIL).astype("float32")
    cles = [h["station_id"], h["date"]]
    premiere = h["datetime"].groupby(cles).transform("min") == h["datetime"]
    agg = pd.DataFrame({
        "pm_dh": mouille.groupby(cles).sum(),
        "pm_w_moy": w.groupby(cles).mean(),
        "pm_w0": w_avant.where(premiere).groupby(cles).max(),
        "pm_rosee_mm": rosee.groupby(cles).sum(),
        "pm_rosee_h": (le < 0).astype("float32").groupby(cles).sum(),
        "pm_evap_mm": evap.groupby(cles).sum(),
        "pm_sechage_h": (mouille.astype(bool) & (g["rr"].fillna(0) <= 0) & (le > 0)).astype("float32").groupby(cles).sum(),
        "pm_le_nuit": le.where(h["rg"] <= 0).groupby(cles).mean(),
    })
    agg["pm_serie"] = _plus_longue_serie(mouille == 1, h)
    return _vers_jour(daily, agg)


def hysteresis(debut: np.ndarray, entre: np.ndarray, sort: np.ndarray) -> np.ndarray:
    """État mouillé avec hystérésis : entre -> 1, sort -> 0, sinon l'état de l'heure précédente."""
    etat = np.empty(len(debut), dtype="float32")
    e = 0.0
    for i in range(len(debut)):
        if debut[i]:
            e = 0.0
        if entre[i]:
            e = 1.0
        elif sort[i]:
            e = 0.0
        etat[i] = e
    return etat


def bloc_hysteresis(daily, hourly):
    """DPD à hystérésis (Gillespie et al., 1993) : mouillé sous 1,8 °C, sec seulement au-dessus de 3,7 °C."""
    h = _ordonne(hourly)
    g = _grandeurs(h)
    pluie = g["rr"].fillna(0) > 0
    entre = (g["dpd"] < 1.8) | (g["i5_td"] <= 0) | pluie
    sort = (g["dpd"] >= 3.7) & ~pluie
    debut = _debuts_de_segment(h)
    etat = pd.Series(hysteresis(debut, entre.to_numpy(), sort.to_numpy()), index=h.index)
    etat_avant = etat.shift(1).where(~pd.Series(debut, index=h.index), 0.0)
    cles = [h["station_id"], h["date"]]
    premiere = h["datetime"].groupby(cles).transform("min") == h["datetime"]
    agg = pd.DataFrame({
        "hy_dh": etat.groupby(cles).sum(),
        "hy_e0": etat_avant.where(premiere).groupby(cles).max(),
    })
    agg["hy_serie"] = _plus_longue_serie(etat == 1, h)
    return _vers_jour(daily, agg)


def _si_horaire(bloc):
    """Sans données horaires (dossier hourly/ absent), le bloc n'ajoute aucune colonne."""
    def f(daily, hourly):
        if hourly is None or hourly.empty:
            return pd.DataFrame(index=daily.index)
        return bloc(daily, hourly)
    f.__name__, f.__doc__ = bloc.__name__, bloc.__doc__
    return f


BLOCS_PHYSIQUES = {
    "surface": _si_horaire(bloc_surface),
    "cart": _si_horaire(bloc_cart),
    "penman": _si_horaire(bloc_penman),
    "hysteresis": _si_horaire(bloc_hysteresis),
}


def bloc_station(daily, hourly):
    """Climatologie de la station (moyennes de ses seules entrées météo) : site et exposition du capteur.

    Non branché dans Model : mesuré le 15/12 en src.cv, +0,018 h en moyenne par climat (graines
    +0,005 à +0,019 h), pertes sur T1, T2, T5 ; avec 35 stations, le modèle mémorise le site.
    """
    if hourly is None or hourly.empty:
        return pd.DataFrame(index=daily.index)
    h = _ordonne(hourly)
    g = _grandeurs(h)
    nuit = h["rg"] <= 0
    sid = h["station_id"]
    par_station = pd.DataFrame({
        "st_hr_moy": g["rh"].groupby(sid).mean(),
        "st_hr95_frac": (g["rh"] >= 95).groupby(sid).mean(),
        "st_dpd_nuit": g["dpd"].where(nuit).groupby(sid).mean(),
        "st_rad_nuit": (g["i5"] - g["t"]).where(nuit).groupby(sid).mean(),
        "st_vent_nuit": g["vent"].where(nuit).groupby(sid).mean(),
        "st_pluie_frac": (g["rr"] > 0).groupby(sid).mean(),
    })
    out = daily[["station_id"]].join(par_station, on="station_id").drop(columns="station_id")
    # écart du jour à la climatologie de la station
    if "um" in daily:
        out["st_um_anom"] = daily["um"] - daily.groupby("station_id")["um"].transform("mean")
    return out

