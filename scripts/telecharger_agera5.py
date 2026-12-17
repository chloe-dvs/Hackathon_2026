"""Télécharge AgERA5 (Copernicus CDS, sis-agrometeorological-indicators v2.0) sur la France.

Fichiers bruts tels que livrés par le CDS (un zip de NetCDF journaliers par variable et par année),
rangés dans <external_dir>/agera5/<nom>/<annee>.zip, lus par src/external/agera5.py.

Prérequis (une fois) : compte CDS, licence du jeu acceptée sur
https://cds.climate.copernicus.eu/datasets/sis-agrometeorological-indicators?tab=download#manage-licences
et clé dans ~/.cdsapirc (jamais dans le dépôt) :
    url: https://cds.climate.copernicus.eu/api
    key: <clé personnelle>

Usage : python scripts/telecharger_agera5.py --out data/external [--annees 2015-2026] [--fils 8]
Les fichiers déjà présents sont sautés : on peut relancer après une coupure.
Requêtes reprises du code d'agera5tools (ajwdewit/agera5tools, build.py et util.py).
"""

from __future__ import annotations

import argparse
import calendar
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ZONE = [51.5, -5.5, 41.0, 10.0]   # N, O, S, E : métropole et Corse
VERSION = "2_0"

# nom du dossier -> paramètres de la requête (hors dates)
VARIABLES = {
    "nebulosite": {"variable": "cloud_cover", "statistic": "24_hour_mean"},
    "rosee": {"variable": "2m_dewpoint_temperature", "statistic": "24_hour_mean"},
    "hr_06": {"variable": "2m_relative_humidity", "time": "06_00"},
    "hr_09": {"variable": "2m_relative_humidity", "time": "09_00"},
    "hr_12": {"variable": "2m_relative_humidity", "time": "12_00"},
    "hr_15": {"variable": "2m_relative_humidity", "time": "15_00"},
    "hr_18": {"variable": "2m_relative_humidity", "time": "18_00"},
    "hr_max": {"variable": "2m_relative_humidity_derived", "statistic": "24_hour_maximum"},
    "hr_min": {"variable": "2m_relative_humidity_derived", "statistic": "24_hour_minimum"},
    "pluie": {"variable": "precipitation_flux"},
    "duree_pluie": {"variable": "precipitation_duration_fraction"},
    "rayonnement": {"variable": "solar_radiation_flux"},
    "tension_vapeur": {"variable": "vapour_pressure", "statistic": "24_hour_mean"},
    "dpv": {"variable": "vapour_pressure_deficit_at_maximum_temperature"},
    "et0": {"variable": "reference_evapotranspiration"},
    "vent": {"variable": "10m_wind_speed", "statistic": "24_hour_mean"},
    "tmin_nuit": {"variable": "2m_temperature", "statistic": "night_time_minimum"},
    "tmoy_nuit": {"variable": "2m_temperature", "statistic": "night_time_mean"},
}


def _requete(params: dict, annee: int, mois: list[int]) -> dict:
    jours = sorted({f"{j:02d}" for m in mois for j in range(1, calendar.monthrange(annee, m)[1] + 1)})
    return {"format": "zip", **params, "year": str(annee), "month": [f"{m:02d}" for m in mois],
            "day": jours, "area": ZONE, "version": VERSION}


def _valide(f: Path) -> bool:
    try:
        with zipfile.ZipFile(f) as z:
            return len(z.namelist()) > 0
    except (zipfile.BadZipFile, OSError):
        return False


def telecharger(nom: str, params: dict, annee: int, out: Path) -> str:
    import cdsapi
    f = out / "agera5" / nom / f"{annee}.zip"
    if f.exists() and _valide(f):
        return f"déjà là : {f}"
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".part")
    client = cdsapi.Client(quiet=True, progress=False)
    try:
        client.retrieve("sis-agrometeorological-indicators", _requete(params, annee, list(range(1, 13))), str(tmp))
    except Exception as e:   # année en cours incomplète ou requête trop grosse : mois par mois
        morceaux = []
        for m in range(1, 13):
            g = f.parent / f"{annee}_{m:02d}.part"
            try:
                client.retrieve("sis-agrometeorological-indicators", _requete(params, annee, [m]), str(g))
                morceaux.append(g)
            except Exception:
                break
        if not morceaux:
            return f"ÉCHEC {nom} {annee} : {e}"
        with zipfile.ZipFile(tmp, "w") as z:   # regroupe les membres bruts, sans les modifier
            for g in morceaux:
                with zipfile.ZipFile(g) as zg:
                    for n in zg.namelist():
                        z.writestr(n, zg.read(n))
                g.unlink()
    tmp.rename(f)
    return f"ok : {f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="external_dir (les fichiers vont dans <out>/agera5/)")
    ap.add_argument("--annees", default="2015-2026", help="plage 2015-2026 ou liste ordonnée 2025,2023,2022")
    ap.add_argument("--fils", type=int, default=8)
    a = ap.parse_args()
    if "-" in a.annees:
        debut, fin = (int(x) for x in a.annees.split("-"))
        annees = list(range(debut, fin + 1))
    else:
        annees = [int(x) for x in a.annees.split(",")]
    out = Path(a.out)
    taches = [(n, p, an) for an in annees for n, p in VARIABLES.items()]
    with ThreadPoolExecutor(a.fils) as ex:
        futurs = [ex.submit(telecharger, n, p, an, out) for n, p, an in taches]
        for k, fu in enumerate(as_completed(futurs), 1):
            print(f"[{k}/{len(taches)}] {fu.result()}", flush=True)


if __name__ == "__main__":
    main()
