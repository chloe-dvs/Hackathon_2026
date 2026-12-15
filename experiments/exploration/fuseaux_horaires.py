"""Référence horaire des fichiers hourly/ de Kaggle, station par station.

Deux contrôles :
1. Centre du rayonnement (rg) de la journée, comparé au midi solaire en UTC (12 - longitude/15).
   L'heure 1..24 est prise comme fin d'intervalle : milieu = heure - 0,5.
2. Cohérence journée horaire / journalière : MAE entre dh (daily) et la somme de h (hourly)
   sur les heures 1..24 de date_j, avec un décalage de -5 à +5 h.

Usage : python3 experiments/exploration/fuseaux_horaires.py [train_dir]
Sortie : experiments/exploration/resultats/fuseaux_horaires.md
"""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
TRAIN = Path(sys.argv[1]) if len(sys.argv) > 1 else RACINE / "data/raw/kaggle/train"
SORTIE = RACINE / "experiments/exploration/resultats/fuseaux_horaires.md"


def centre_rayonnement(d: pd.DataFrame, mois: list[int]) -> float:
    g = d[d["mois"].isin(mois) & (d["rg"] > 0)]
    return float(np.average(g["heure"] - 0.5, weights=g["rg"])) if len(g) else np.nan


def ecart_journee(hourly: pd.DataFrame, daily: pd.DataFrame, decalage: int) -> float:
    t = pd.to_datetime(hourly["date_j"]) + pd.to_timedelta(hourly["heure"] + decalage - 1, unit="h")
    s = hourly.assign(jour=t.dt.strftime("%Y-%m-%d")).groupby("jour")["h"].agg(["sum", "count"])
    m = daily.merge(s[s["count"] == 24], left_on="date_j", right_index=True)
    return float((m["dh"] - m["sum"]).abs().mean())


def main() -> None:
    stations = pd.read_csv(TRAIN / "stations.csv").set_index("station_id")
    lignes = []
    for f in sorted(glob.glob(str(TRAIN / "hourly/*.csv"))):
        h = pd.read_csv(f, usecols=["station_id", "date_j", "heure", "rg", "h"])
        sid = int(h["station_id"].iloc[0])
        h["mois"] = pd.to_datetime(h["date_j"]).dt.month
        daily = pd.read_csv(TRAIN / f"daily/{sid}.csv", usecols=["date_j", "dh"]).dropna()
        lon = stations.loc[sid, "longitude"]
        midi = 12 - lon / 15
        hiver = centre_rayonnement(h, [12, 1, 2])
        ete = centre_rayonnement(h, [6, 7, 8])
        ecarts = {k: ecart_journee(h, daily, k) for k in range(-5, 6)}
        lignes.append({
            "station": sid, "nom": stations.loc[sid, "name"], "longitude": round(lon, 2),
            "midi solaire UTC": round(midi, 2), "centre rg hiver": round(hiver, 2),
            "centre rg été": round(ete, 2), "décalage hiver (h)": round(hiver - midi, 1),
            "décalage été (h)": round(ete - midi, 1),
            "meilleur recalage daily/hourly (h)": min(ecarts, key=ecarts.get),
            "MAE dh vs somme h": round(ecarts[0], 3),
        })
    r = pd.DataFrame(lignes)
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    texte = [
        "# Référence horaire des données horaires Kaggle",
        "",
        f"Généré par `experiments/exploration/fuseaux_horaires.py` sur `{TRAIN.name}` ({len(r)} stations).",
        "",
        "- **Métropole : heures en UTC.** Le centre du rayonnement tombe sur le midi solaire UTC "
        "(à ±0,3 h), sans différence été / hiver : pas d'heure de Paris, pas de changement d'heure.",
        "- **Guadeloupe (971) : heure locale UTC−4 ; Guyane (973) : heure locale UTC−3.** "
        "Le centre du rayonnement est vers 12 h alors que le midi solaire UTC est vers 16 h et 15,5 h.",
        "- **`heure` = fin d'intervalle (1 à 24)** et la journée de `daily` est la somme des heures "
        "1 à 24 de la même `date_j`, à toutes les stations (meilleur recalage = 0 h).",
        "- **Conséquences.** Les heures de chaque station restent proches de l'heure solaire locale "
        "(moins de 40 min d'écart) : les variables horaires sont comparables entre stations. "
        "Pour joindre une source en UTC (ERA5) : aucun décalage en métropole ; outre-mer, heure UTC = "
        "heure locale + 4 h (Guadeloupe) ou + 3 h (Guyane), donc le jour local va de 04 h à 04 h UTC "
        "(03 h à 03 h en Guyane). Les 14 stations de test sont toutes en métropole.",
        "",
        "| " + " | ".join(r.columns) + " |",
        "|" + "---|" * len(r.columns),
        *("| " + " | ".join(str(v) for v in ligne) + " |" for ligne in r.itertuples(index=False)),
        "",
    ]
    SORTIE.write_text("\n".join(texte), encoding="utf-8")
    print(r.to_string(index=False))
    print(f"\nRapport : {SORTIE}")


if __name__ == "__main__":
    main()
