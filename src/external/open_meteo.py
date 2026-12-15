"""Lecture et agrégation des fichiers bruts Open-Meteo (ERA5 / ERA5-Land, models=era5_seamless).

Format attendu dans `external_dir` (déclaré dans `external_data.md`) :
    <external_dir>/open_meteo/<station_id>.csv

Chaque fichier est le CSV brut renvoyé par :
    https://archive-api.open-meteo.com/v1/archive?...&hourly=cloud_cover_low,boundary_layer_height,soil_moisture_0_to_7cm,surface_pressure&models=era5_seamless&timezone=GMT&format=csv

Règles respectées :
- aucune mesure d'humectation foliaire (règle 3) ;
- lecture limitée aux seuls `station_id` et `date` présents dans `daily` (donc en entraînement,
  aucune station de test ni année 2024/2026 n'est jamais lue ni utilisée) ;
- aucun paramètre appris ;
- tolérance complète aux jours manquants (ex. fin décembre 2026, latence ERA5 de ~5 jours),
  aux stations manquantes et à `external_dir=None` (renvoie des NaN).
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

OPEN_METEO_COLUMNS = [
    "om_cclow_nuit",
    "om_cclow_min",
    "om_h_ciel_clair_nuit",
    "om_cclow_jour",
    "om_blh_min",
    "om_blh_nuit",
    "om_blh_lt100_h",
    "om_sm_moy",
    "om_sp_moy",
    "om_sp_delta",
]

# Correspondance entre préfixes de noms de colonnes CSV Open-Meteo (avec unités) et noms courts.
_RAW_PREFIXES = {
    "cloud_cover_low (": "cclow",
    "boundary_layer_height (": "blh",
    "soil_moisture_0_to_7cm (": "sm",
    "surface_pressure (": "sp",
}


def _offset_utc_hours(station_id: str) -> int:
    """Décalage horaire fixe INRAE (vérifié sur le pic solaire rg, 2015-2023).

    - Métropole et Corse : UTC fixe (0 h)
    - Guadeloupe (971*)  : UTC-4 (+4 h pour passer en UTC)
    - Guyane (97015*, 973*) : UTC-3 (+3 h pour passer en UTC)
    """
    sid = str(station_id).strip()
    if sid.startswith("971"):
        return 4
    if sid.startswith("97015") or sid.startswith("973"):
        return 3
    return 0


def _read_raw_station_csv(path: Path, station_id: str) -> pd.DataFrame:
    """Lit un CSV brut Open-Meteo et aligne l'horodatage GMT sur (date, heure 1..24) INRAE."""
    with open(path, encoding="utf-8-sig") as f:
        skip = 0
        for idx in range(10):
            line = f.readline()
            if not line:
                break
            if line.lower().startswith("time,"):
                skip = idx
                break

    df = pd.read_csv(path, skiprows=skip, encoding="utf-8-sig")
    if "time" not in df.columns or df.empty:
        return pd.DataFrame()

    rename = {}
    for col in df.columns:
        for pref, short in _RAW_PREFIXES.items():
            if col.startswith(pref) or col == short:
                rename[col] = short
                break
    df = df.rename(columns=rename)
    keep = ["time"] + [c for c in _RAW_PREFIXES.values() if c in df.columns]
    df = df[keep].copy()

    # Alignement vérifié (corr(rg) = 0,975 à shift=0 en métropole, 0,965 en Guadeloupe, 0,898 en Guyane) :
    # dt_local = dt_utc - offset_utc ; heure INRAE in 1..24 correspond à dt_local = date + heure.
    dt_utc = pd.to_datetime(df.pop("time"), errors="coerce")
    offset = _offset_utc_hours(station_id)
    dt_shifted = dt_utc - pd.to_timedelta(offset + 1, unit="h")
    df["date"] = dt_shifted.dt.normalize()
    df["heure"] = (dt_shifted.dt.hour + 1).astype("int16")
    for c in _RAW_PREFIXES.values():
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("float32")
    return df.dropna(subset=["date"])


def _aggregate_station(df: pd.DataFrame) -> pd.DataFrame:
    """Agrège les 4 variables horaires clés Open-Meteo d'une station au pas journalier."""
    if df.empty:
        return pd.DataFrame(columns=OPEN_METEO_COLUMNS)

    nuit = (df["heure"] <= 7) | (df["heure"] >= 20)
    jour = ~nuit
    g_date = df["date"]

    out = pd.DataFrame(index=pd.Index(sorted(g_date.unique()), name="date"))

    if "cclow" in df.columns:
        ccl_nuit = df["cclow"].where(nuit)
        out["om_cclow_nuit"] = ccl_nuit.groupby(g_date).mean()
        out["om_cclow_min"] = ccl_nuit.groupby(g_date).min()
        clair = (df["cclow"] <= 20.0).where(nuit & df["cclow"].notna())
        out["om_h_ciel_clair_nuit"] = clair.astype("float32").groupby(g_date).sum(min_count=1)
        out["om_cclow_jour"] = df["cclow"].where(jour).groupby(g_date).mean()
    if "blh" in df.columns:
        blh_nuit = df["blh"].where(nuit)
        out["om_blh_min"] = df["blh"].groupby(g_date).min()
        out["om_blh_nuit"] = blh_nuit.groupby(g_date).mean()
        bas = (df["blh"] < 100.0).where(df["blh"].notna())
        out["om_blh_lt100_h"] = bas.astype("float32").groupby(g_date).sum(min_count=1)
    if "sm" in df.columns:
        out["om_sm_moy"] = df["sm"].groupby(g_date).mean()
    if "sp" in df.columns:
        sp_g = df["sp"].groupby(g_date)
        out["om_sp_moy"] = sp_g.mean()
        out["om_sp_delta"] = sp_g.last() - sp_g.first()

    return out.reindex(columns=OPEN_METEO_COLUMNS).astype("float32")


def bloc_open_meteo(
    daily: pd.DataFrame,
    hourly: pd.DataFrame,
    external_dir: str | Path | None,
) -> pd.DataFrame:
    """Produit les 10 colonnes `om_*` alignées sur l'index de `daily` (tolère tout manque)."""
    empty = pd.DataFrame(np.nan, index=daily.index, columns=OPEN_METEO_COLUMNS, dtype="float32")
    if external_dir is None or daily.empty:
        return empty
    folder = Path(external_dir) / "open_meteo"
    if not folder.is_dir():
        return empty

    daily_dates = pd.to_datetime(daily["date"]).dt.normalize()
    stations_needed = daily["station_id"].astype(str).str.strip().unique()

    frames = []
    for sid in stations_needed:
        path = folder / f"{sid}.csv"
        if not path.is_file():
            continue
        allowed_dates = set(daily_dates[daily["station_id"].astype(str).str.strip() == sid])
        raw = _read_raw_station_csv(path, sid)
        if raw.empty:
            continue
        # Filtrage strict aux seules dates de `daily` (jamais 2024/2026 pendant fit).
        raw = raw[raw["date"].isin(allowed_dates)]
        if raw.empty:
            continue
        agg = _aggregate_station(raw).reset_index()
        agg.insert(0, "_sid", sid)
        frames.append(agg)

    if not frames:
        return empty

    all_agg = pd.concat(frames, ignore_index=True)
    left = pd.DataFrame({
        "_sid": daily["station_id"].astype(str).str.strip().to_numpy(),
        "date": daily_dates.to_numpy(),
    })
    merged = left.merge(all_agg, on=["_sid", "date"], how="left")
    out = merged[OPEN_METEO_COLUMNS].astype("float32")
    out.index = daily.index
    return out


def make_open_meteo_block(
    external_dir: str | Path | None,
) -> Callable[[pd.DataFrame, pd.DataFrame], pd.DataFrame]:
    """Fabrique un bloc compatible `bloc(daily, hourly) -> DataFrame` (contrat `src/data.py`)."""
    def _block(daily: pd.DataFrame, hourly: pd.DataFrame) -> pd.DataFrame:
        return bloc_open_meteo(daily, hourly, external_dir)
    _block.__name__ = "bloc_open_meteo"
    return _block
