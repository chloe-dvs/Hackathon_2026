"""Variables journalières AgERA5 (Copernicus CDS, indicateurs agro-météo tirés d'ERA5, v2.0).

Source déclarée dans `external_data.md`. Fichiers bruts tels que livrés par le CDS, téléchargés par
`scripts/telecharger_agera5.py` :
    <external_dir>/agera5/<nom>/<annee>.zip   (un NetCDF4 journalier par jour, grille 0,1°)

Chaque station reçoit la valeur de la maille la plus proche (coordonnées de stations.csv) ; maille
vide (mer) ou hors zone : NaN. Une colonne `ag_<nom>` par dossier présent. Aucune mesure
d'humectation (règle 3) ; rien n'est appris (lecture fixe) ; jours, années ou fichiers manquants
donnent des NaN ; en predict, 2024 et 2026 ne servent qu'à calculer les prédictions.
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

DOSSIER = "agera5"
DATE = re.compile(r"_(\d{8})_")


def _lire_zip(f: Path, ilat: np.ndarray, ilon: np.ndarray) -> dict:
    """{date: valeurs aux mailles (ilat, ilon)} pour un zip annuel."""
    import h5py
    out = {}
    with zipfile.ZipFile(f) as z:
        for n in z.namelist():
            m = DATE.search(n)
            if not m:
                continue
            with h5py.File(io.BytesIO(z.read(n)), "r") as h:
                nom = [k for k, v in h.items() if getattr(v, "ndim", 0) == 3][0]
                v = h[nom]
                x = v[0].astype("float64")
                fill = v.attrs.get("_FillValue")
                if fill is not None:
                    x[x == np.asarray(fill).ravel()[0]] = np.nan
                out[pd.Timestamp(m.group(1))] = x[ilat, ilon]
    return out


def _grille(dossier: Path):
    """lat, lon de la grille (lus dans le premier fichier trouvé)."""
    import h5py
    for f in sorted(dossier.glob("*/*.zip")):
        with zipfile.ZipFile(f) as z:
            n = z.namelist()[0]
            with h5py.File(io.BytesIO(z.read(n)), "r") as h:
                return h["lat"][:], h["lon"][:]
    return None


def variables_agera5(daily: pd.DataFrame, external_dir: str | None) -> pd.DataFrame:
    """Colonnes ag_<nom> indexées comme daily (vide si la source manque)."""
    if external_dir is None or not (Path(external_dir) / DOSSIER).is_dir():
        return pd.DataFrame(index=daily.index)
    dossier = Path(external_dir) / DOSSIER
    grille = _grille(dossier)
    if grille is None:
        return pd.DataFrame(index=daily.index)
    lat, lon = grille
    st = daily[["station_id", "latitude", "longitude"]].drop_duplicates("station_id").dropna()
    ilat = np.abs(lat[None, :] - st["latitude"].to_numpy()[:, None]).argmin(axis=1)
    ilon = np.abs(lon[None, :] - st["longitude"].to_numpy()[:, None]).argmin(axis=1)
    hors = (np.abs(lat[ilat] - st["latitude"].to_numpy()) > 0.1) | (np.abs(lon[ilon] - st["longitude"].to_numpy()) > 0.1)
    dates = pd.to_datetime(daily["date"]).dt.normalize()
    annees = set(dates.dt.year.unique())
    colonnes = {}
    for var in sorted(p for p in dossier.iterdir() if p.is_dir()):
        lignes = []
        for f in sorted(var.glob("*.zip")):
            if not f.stem.isdigit() or int(f.stem) not in annees:
                continue
            for d, vals in _lire_zip(f, ilat, ilon).items():
                vals = np.where(hors, np.nan, vals)
                lignes.append(pd.DataFrame({"station_id": st["station_id"].to_numpy(), "date": d, "v": vals}))
        if not lignes:
            continue
        t = pd.concat(lignes).drop_duplicates(["station_id", "date"]).set_index(["station_id", "date"])["v"]
        cle = pd.MultiIndex.from_arrays([daily["station_id"].to_numpy(), dates.to_numpy()])
        colonnes[f"ag_{var.name}"] = t.reindex(cle).to_numpy()
    return pd.DataFrame(colonnes, index=daily.index)
