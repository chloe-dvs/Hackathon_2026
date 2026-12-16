"""Variables de nuit tirées des messages SYNOP OMM de Météo-France (nébulosité, brouillard).

Source déclarée dans `external_data.md` (Archive Synop OMM, data.gouv.fr). Fichiers bruts lus tels
quels dans `external_dir` :
    <external_dir>/synop/synop_<AAAA>.csv.gz   (un fichier par année, séparateur `;`)
    <external_dir>/synop/postes_synop.geojson  (coordonnées des postes)

Chaque station AgroClim reçoit les observations du poste SYNOP métropolitain le plus proche
(distance du grand cercle, coordonnées de stations.csv). L'ensemble des postes candidats est figé :
ceux de métropole et de Corse (indicatif OMM 07xxx) présents dans synop_2015.csv.gz, observés
toutes les 3 heures sur toute la période ; il est donc le même dans fit et dans predict. Au-delà de
MAX_KM, aucun poste n'est attribué (outre-mer) : variables NaN. Ni la distance ni l'identifiant du
poste ne sont des variables du modèle.

Quatre variables par station et par jour, sur les observations de nuit du jour (00, 03, 06, 18 et
21 h UTC) :
- sy_n_nuit : nébulosité totale moyenne (%) ;
- sy_nbas_nuit : nébulosité des nuages bas moyenne (octas) ;
- sy_brouillard_nuit : part des observations avec brouillard ou brume dense (ww 40 à 49, ou
  visibilité < 1 000 m) ;
- sy_vv_min_log : log10 de la visibilité minimale du jour (m), toutes heures.

Règles : aucune mesure d'humectation (règle 3) ; rien n'est appris (lecture et agrégation fixes) ;
jours, postes ou fichiers manquants donnent des NaN ; en predict, les années 2024 et 2026 ne
servent qu'à calculer les prédictions.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

COLONNES = ["sy_n_nuit", "sy_nbas_nuit", "sy_brouillard_nuit", "sy_vv_min_log"]
HEURES_NUIT = (0, 3, 6, 18, 21)
MAX_KM = 150.0
ANNEE_REFERENCE = 2015   # fixe l'ensemble des postes candidats
DOSSIER = "synop"


def _postes(dossier: Path) -> pd.DataFrame:
    geo = json.loads((dossier / "postes_synop.geojson").read_text(encoding="utf-8"))
    lignes = [{"poste": f["properties"]["Id"], "lon": f["geometry"]["coordinates"][0],
               "lat": f["geometry"]["coordinates"][1]} for f in geo["features"]]
    return pd.DataFrame(lignes)


def _lire_annee(dossier: Path, annee: int) -> pd.DataFrame | None:
    f = dossier / f"synop_{annee}.csv.gz"
    if not f.exists():
        return None
    d = pd.read_csv(f, sep=";", usecols=["geo_id_wmo", "validity_time", "n", "nbas", "ww", "vv"],
                    dtype={"geo_id_wmo": str}, low_memory=False)
    d = d[d["geo_id_wmo"].str.startswith("07")]
    t = pd.to_datetime(d["validity_time"], utc=True, errors="coerce").dt.tz_localize(None)
    d = d.assign(t=t).dropna(subset=["t"])
    # Grille de 3 h commune à toutes les années (2025-2026 ont aussi des observations horaires).
    return d[(d["t"].dt.minute == 0) & (d["t"].dt.hour % 3 == 0)].rename(columns={"geo_id_wmo": "poste"})


def _plus_proche(stations: pd.DataFrame, postes: pd.DataFrame) -> pd.Series:
    """Poste le plus proche de chaque station (NaN au-delà de MAX_KM)."""
    la1, lo1 = np.radians(stations["latitude"].to_numpy())[:, None], np.radians(stations["longitude"].to_numpy())[:, None]
    la2, lo2 = np.radians(postes["lat"].to_numpy())[None, :], np.radians(postes["lon"].to_numpy())[None, :]
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    km = 2 * 6371.0 * np.arcsin(np.sqrt(a))
    i = km.argmin(axis=1)
    choix = postes["poste"].to_numpy()[i].astype(object)
    choix[km[np.arange(len(i)), i] > MAX_KM] = None
    return pd.Series(choix, index=stations["station_id"].to_numpy())


def _agreger(obs: pd.DataFrame) -> pd.DataFrame:
    """Variables journalières par (poste, date)."""
    o = obs.assign(date=obs["t"].dt.normalize(), heure=obs["t"].dt.hour)
    for c in ("n", "nbas", "ww", "vv"):
        o[c] = pd.to_numeric(o[c], errors="coerce")
    nuit = o["heure"].isin(HEURES_NUIT)
    brouillard = ((o["ww"].between(40, 49)) | (o["vv"] < 1000)).astype(float)
    brouillard = brouillard.where(o["ww"].notna() | o["vv"].notna())
    cles = [o["poste"], o["date"]]
    return pd.DataFrame({
        "sy_n_nuit": o["n"].where(nuit).groupby(cles).mean(),
        "sy_nbas_nuit": o["nbas"].where(nuit).groupby(cles).mean(),
        "sy_brouillard_nuit": brouillard.where(nuit).groupby(cles).mean(),
        "sy_vv_min_log": np.log10(o["vv"].clip(lower=10)).groupby(cles).min(),
    })


def variables_synop(daily: pd.DataFrame, external_dir: str | None) -> pd.DataFrame:
    """Colonnes COLONNES indexées comme daily (NaN si la source manque)."""
    vide = pd.DataFrame(np.nan, index=daily.index, columns=COLONNES)
    if external_dir is None or not (Path(external_dir) / DOSSIER / "postes_synop.geojson").exists():
        return vide
    dossier = Path(external_dir) / DOSSIER
    ref = _lire_annee(dossier, ANNEE_REFERENCE)
    if ref is None:
        return vide
    postes = _postes(dossier)
    postes = postes[postes["poste"].isin(set(ref["poste"]))]
    stations = daily[["station_id", "latitude", "longitude"]].drop_duplicates("station_id")
    poste = _plus_proche(stations.dropna(), postes)
    dates = pd.to_datetime(daily["date"])
    morceaux = []
    for annee in sorted(dates.dt.year.unique()):
        obs = ref if annee == ANNEE_REFERENCE else _lire_annee(dossier, int(annee))
        if obs is not None:
            morceaux.append(_agreger(obs[obs["poste"].isin(set(poste.dropna()))]))
    if not morceaux:
        return vide
    agg = pd.concat(morceaux)
    cle = pd.MultiIndex.from_arrays([daily["station_id"].map(poste), dates.dt.normalize()])
    return agg.reindex(cle)[COLONNES].set_axis(daily.index)
