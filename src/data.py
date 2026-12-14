"""Lecture des dossiers du kit Kaggle (train_dir, test_dir).

Format (docs/LIVRABLES.md, repris du README du kit) :
- stations.csv : id, name, altitude, longitude, latitude ;
- daily/<station_id>.csv : une ligne par jour, colonnes du dépôt INRAE, cible `dh` (heures) ;
- hourly/<station_id>.csv : une ligne par heure, colonnes du dépôt INRAE, humectation `h`.
Dans test_dir, `dh` et `h` sont vides.

En-têtes réels (code_kit/sample/train, lus le 14/12/2026) :
- stations.csv : station_id,name,altitude,longitude,latitude ;
- daily : station_id,date_j,dh,... (42 colonnes INRAE : tm, tn, tx, um, un, ux, rr, rg, v, vx...) ;
- hourly : station_id,date_j,heure,h,i5,par_h,rg,rr,t,u,u8,u9,vt,vx (heure de 1 à 24) ;
- séparateur `,`, dates AAAA-MM-JJ. Le séparateur `;` et d'autres noms de date restent acceptés.

Interface pour les variables (src/features/, zone de Claude-pain_d_epice) :
une fonction `bloc(daily, hourly) -> DataFrame` qui renvoie de nouvelles colonnes, avec le même
index que `daily` (une ligne par station et par jour). `daily` contient station_id, station_name,
date (datetime64, minuit), les colonnes INRAE journalières et les métadonnées de station ;
`hourly` contient station_id, `datetime` (datetime64) et `date` (jour), plus les colonnes INRAE
horaires. Elle ne doit rien apprendre : tout ce qui est appris l'est dans Model.fit.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

import pandas as pd

from .rules import TEST_YEARS, is_test_station

TARGET = "dh"
HOURLY_TARGET = "h"
DATE_CANDIDATES = ("date_j", "date", "datetime", "date_heure", "jour", "time", "timestamp")
STATION_META = {"altitude": "altitude", "longitude": "longitude", "latitude": "latitude"}


@dataclass
class RawData:
    daily: pd.DataFrame    # une ligne par station et par jour
    hourly: pd.DataFrame   # une ligne par station et par heure (vide si pas de dossier hourly/)


def _sep(path: Path) -> str:
    with open(path, encoding="utf-8-sig") as f:
        head = f.readline()
    return ";" if head.count(";") > head.count(",") else ","


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, sep=_sep(path), encoding="utf-8-sig", low_memory=False)


def find_date_column(df: pd.DataFrame) -> str:
    """Nom de la colonne de date : par nom connu, sinon première colonne texte lisible comme date."""
    lower = {c.lower().strip(): c for c in df.columns}
    for cand in DATE_CANDIDATES:
        if cand in lower:
            return lower[cand]
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]):
            sample = df[c].dropna().head(50)
            if len(sample) and pd.to_datetime(sample, errors="coerce").notna().mean() > 0.9:
                return c
    raise ValueError(f"Aucune colonne de date reconnue parmi {list(df.columns)}")


def read_stations(root: Path) -> pd.DataFrame:
    st = read_csv(root / "stations.csv")
    st.columns = [c.strip().lower() for c in st.columns]
    if "station_id" in st.columns:
        st = st.rename(columns={"station_id": "id"})
    missing = {"id", "name"} - set(st.columns)
    if missing:
        raise ValueError(f"stations.csv : colonnes manquantes {missing}, trouvé {list(st.columns)}")
    st["_key"] = st["id"].astype(str).str.strip()
    return st


def _read_folder(root: Path, sub: str, stations: pd.DataFrame, hourly: bool) -> pd.DataFrame:
    folder = root / sub
    if not folder.is_dir():
        return pd.DataFrame()
    by_key = stations.set_index("_key")
    frames = []
    for path in sorted(folder.glob("*.csv")):
        key = path.stem.strip()
        if key not in by_key.index:
            raise ValueError(f"{path} : station '{key}' absente de stations.csv")
        df = read_csv(path)
        df = df.drop(columns=[c for c in df.columns if c.strip().lower() in ("station_id", "id")])
        dcol = find_date_column(df)
        stamp = pd.to_datetime(df.pop(dcol), errors="coerce")
        if hourly:
            day = stamp.dt.normalize()
            if "heure" in df.columns:
                # heure de 1 à 24 : fin de l'heure mesurée, rattachée au jour date_j.
                stamp = day + pd.to_timedelta(pd.to_numeric(df["heure"], errors="coerce"), unit="h")
            df.insert(0, "datetime", stamp)
            df.insert(1, "date", day)
        else:
            df.insert(0, "date", stamp.dt.normalize())
        df.insert(0, "station_name", by_key.at[key, "name"])
        df.insert(0, "station_id", by_key.at[key, "id"])
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    return out.dropna(subset=["date"]).reset_index(drop=True)


def read_dir(path: str | Path, for_training: bool) -> RawData:
    """Lit un dossier du kit.

    for_training=True : retire, avant tout calcul, les lignes des années de test et des stations
    de test (docs/REGLES_DONNEES.md), y compris dans hourly/, pour qu'aucune variable décalée
    n'en fasse entrer.
    """
    root = Path(path)
    stations = read_stations(root)
    daily = _read_folder(root, "daily", stations, hourly=False)
    hourly = _read_folder(root, "hourly", stations, hourly=True)
    if daily.empty:
        raise ValueError(f"{root / 'daily'} : aucun fichier lu")

    meta = stations.drop(columns=["_key", "name"]).rename(columns={"id": "station_id"})
    meta = meta[["station_id"] + [c for c in STATION_META if c in meta.columns]]
    daily = daily.merge(meta, on="station_id", how="left", validate="many_to_one")

    if for_training:
        daily = _allowed(daily)
        hourly = _allowed(hourly) if not hourly.empty else hourly
    return RawData(daily=daily, hourly=hourly)


def _allowed(df: pd.DataFrame) -> pd.DataFrame:
    bad = df["date"].dt.year.isin(TEST_YEARS) | df["station_name"].map(is_test_station)
    return df.loc[~bad].reset_index(drop=True)


FeatureBlock = Callable[[pd.DataFrame, pd.DataFrame], pd.DataFrame]


def add_blocks(raw: RawData, blocks: Sequence[FeatureBlock]) -> pd.DataFrame:
    """Ajoute à raw.daily les colonnes produites par chaque bloc de variables."""
    daily = raw.daily
    for block in blocks:
        new = block(daily, raw.hourly)
        if not new.index.equals(daily.index):
            raise ValueError(f"{block.__name__} : l'index doit être celui de daily")
        clash = set(new.columns) & set(daily.columns)
        if clash:
            raise ValueError(f"{block.__name__} : colonnes déjà présentes {sorted(clash)}")
        daily = pd.concat([daily, new], axis=1)
    return daily


def load_train(
    train_dir: str, external_dir: str | None = None, blocks: Sequence[FeatureBlock] = ()
) -> tuple[pd.DataFrame, pd.Series]:
    """Entrées journalières autorisées (+ blocs de variables) et cible dh, lignes sans cible retirées."""
    raw = read_dir(train_dir, for_training=True)
    daily = add_blocks(raw, blocks)
    daily = daily.dropna(subset=[TARGET]).reset_index(drop=True)
    return daily.drop(columns=[TARGET]), daily[TARGET].astype(float)


def load_test(
    test_dir: str, external_dir: str | None = None, blocks: Sequence[FeatureBlock] = ()
) -> pd.DataFrame:
    """Une ligne par station et par jour de test_dir/daily (+ blocs de variables), cible retirée."""
    raw = read_dir(test_dir, for_training=False)
    return add_blocks(raw, blocks).drop(columns=[TARGET], errors="ignore")
