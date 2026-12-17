"""Variables tirées des données horaires, agrégées par station et par jour.

Chaque bloc suit le contrat `bloc(daily, hourly) -> DataFrame` (index de `daily`).
PENSEES donne, pour chaque bloc, l'hypothèse physique qui le motive : c'est le texte des
« pensées » de l'arbre de recherche (experiments/tot/arbre.py).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

KEYS = ["station_id", "date"]
SEUILS_HR = (80, 85, 88, 90, 92, 95, 98)


def point_de_rosee(t: pd.Series, u: pd.Series) -> pd.Series:
    """Point de rosée (°C), formule de Magnus (a = 17,62 ; b = 243,12 °C)."""
    u = u.clip(1, 100)
    g = np.log(u / 100.0) + 17.62 * t / (243.12 + t)
    return 243.12 * g / (17.62 - g)


def _heure(hourly: pd.DataFrame) -> pd.Series:
    if "heure" in hourly:
        return hourly["heure"]
    h = hourly["datetime"].dt.hour
    return h.where(h > 0, 24)


def _vers_jour(daily: pd.DataFrame, agg: pd.DataFrame) -> pd.DataFrame:
    """Aligne un agrégat indexé (station_id, date) sur l'index de daily."""
    out = daily[KEYS].merge(agg.reset_index(), on=KEYS, how="left")
    out.index = daily.index
    return out.drop(columns=KEYS)


def bloc_humidite(daily, hourly):
    """Heures au-dessus de seuils d'HR et plus longue série d'heures à HR >= 90 %."""
    hourly = hourly.assign(_h=_heure(hourly)).sort_values(KEYS + ["_h"])   # la série suppose l'ordre horaire
    h = hourly[KEYS].copy()
    for s in SEUILS_HR:
        h[f"hu_ge{s}"] = (hourly["u"] >= s).astype("float32")
    h["hu_n"] = hourly["u"].notna().astype("float32")
    agg = h.groupby(KEYS).sum()
    # plus longue série consécutive à HR >= 90 % dans la journée
    f = (hourly["u"] >= 90).to_numpy()
    rupture = np.r_[True, (f[1:] != f[:-1]) | (hourly["station_id"].to_numpy()[1:] != hourly["station_id"].to_numpy()[:-1])
                    | (hourly["date"].to_numpy()[1:] != hourly["date"].to_numpy()[:-1])]
    serie = pd.Series(f.astype("float32")).groupby(np.cumsum(rupture)).transform("sum").to_numpy()
    agg["hu_serie90"] = pd.Series(np.where(f, serie, 0.0), index=hourly.index).groupby(
        [hourly["station_id"], hourly["date"]]).max()
    return _vers_jour(daily, agg)


def bloc_rosee(daily, hourly):
    """Écart au point de rosée T - Td : la rosée se forme quand il devient faible."""
    dep = hourly["t"] - point_de_rosee(hourly["t"], hourly["u"])
    nuit = hourly["rg"] <= 0
    h = hourly[KEYS].copy()
    for s in (1, 2, 3):
        h[f"dep_lt{s}"] = (dep < s).astype("float32")
    agg = h.groupby(KEYS).sum()
    g = dep.groupby([hourly["station_id"], hourly["date"]])
    agg["dep_moy"], agg["dep_min"] = g.mean(), g.min()
    agg["dep_nuit"] = dep.where(nuit).groupby([hourly["station_id"], hourly["date"]]).mean()
    return _vers_jour(daily, agg)


def bloc_pluie(daily, hourly):
    """Heures de pluie et heure de la dernière pluie : la feuille reste mouillée après l'averse."""
    h = hourly[KEYS].copy()
    h["pl_h"] = (hourly["rr"] > 0).astype("float32")
    h["pl_h05"] = (hourly["rr"] >= 0.5).astype("float32")
    h["pl_derniere"] = _heure(hourly).where(hourly["rr"] > 0).astype("float32")
    h["pl_premiere"] = h["pl_derniere"]
    agg = h.groupby(KEYS).agg({"pl_h": "sum", "pl_h05": "sum", "pl_derniere": "max", "pl_premiere": "min"})
    agg["pl_depuis"] = 24 - agg["pl_derniere"]
    return _vers_jour(daily, agg)


def bloc_nuit(daily, hourly):
    """Conditions nocturnes : vent faible, ciel clair et refroidissement favorisent la rosée."""
    nuit = hourly["rg"] <= 0
    cles = [hourly["station_id"], hourly["date"]]
    agg = pd.DataFrame({
        "nu_h": nuit.astype("float32").groupby(cles).sum(),
        "nu_vent": hourly["vt"].where(nuit).groupby(cles).mean(),
        "nu_hr": hourly["u"].where(nuit).groupby(cles).mean(),
        # i5 (50 cm, sans abri) plus froid que t (abri) : refroidissement radiatif
        "nu_rad": (hourly["i5"] - hourly["t"]).where(nuit).groupby(cles).min(),
        "nu_tmin": hourly["t"].where(nuit).groupby(cles).min(),
    })
    agg["nu_vent_humide"] = hourly["vt"].where(hourly["u"] >= 90).groupby(cles).mean()
    return _vers_jour(daily, agg)


def bloc_veille(daily, hourly):
    """Soirée de la veille (19 h à 24 h) : une feuille mouillée à minuit le reste au début du jour."""
    soir = _heure(hourly) >= 19
    cles = [hourly["station_id"], hourly["date"]]
    agg = pd.DataFrame({
        "ve_hu90": (hourly["u"] >= 90).where(soir).astype("float32").groupby(cles).sum(),
        "ve_pluie": hourly["rr"].where(soir).groupby(cles).sum(),
        "ve_u24": hourly["u"].where(_heure(hourly) == 24).groupby(cles).max(),
    }).reset_index()
    agg["date"] = agg["date"] + pd.Timedelta(days=1)   # la veille est rattachée au jour suivant
    return _vers_jour(daily, agg.set_index(KEYS))


def bloc_gel(daily, hourly):
    """Gel et givre : le capteur ne compte pas la glace (P(h = 1 | u >= 95) tombe de 0,70 à 0,14 sous -2 °C)."""
    colonnes = ["gel_h", "givre_h", "givre_surf_h"]
    if hourly is None or hourly.empty or not {"station_id", "date", "t", "u", "i5"} <= set(hourly.columns):
        return pd.DataFrame(np.nan, index=daily.index, columns=colonnes)   # sans horaire : variables vides
    cles = [hourly["station_id"], hourly["date"]]
    humide = hourly["u"] >= 95
    agg = pd.DataFrame({
        "gel_h": (hourly["t"] <= 0).astype("float32").where(hourly["t"].notna()).groupby(cles).sum(),
        "givre_h": ((hourly["t"] <= 0) & humide).astype("float32").groupby(cles).sum(),
        "givre_surf_h": ((hourly["i5"] <= 0) & humide).astype("float32").where(hourly["i5"].notna()).groupby(cles).sum(),
    }).reset_index()
    return _vers_jour(daily, agg.set_index(KEYS))


def bloc_calendrier(daily, hourly):
    """Saison : la rosée et les pluies suivent un cycle annuel."""
    doy = daily["date"].dt.dayofyear
    return pd.DataFrame({"doy_sin": np.sin(2 * np.pi * doy / 365.25),
                         "doy_cos": np.cos(2 * np.pi * doy / 365.25)}, index=daily.index)


BLOCS = {
    "humidite": bloc_humidite,
    "rosee": bloc_rosee,
    "pluie": bloc_pluie,
    "nuit": bloc_nuit,
    "veille": bloc_veille,
    "gel": bloc_gel,
    "calendrier": bloc_calendrier,
}

PENSEES = {nom: f.__doc__.strip() for nom, f in BLOCS.items()}
