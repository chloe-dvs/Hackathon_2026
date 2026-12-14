"""Arbre de pensées (Tree of Thoughts) pour explorer les choix de modélisation.

Chaque nœud est une « pensée » : une hypothèse (famille de modèle, bloc de variables, option)
appliquée à la configuration de son parent. L'agent :
  1. propose des pensées filles (opérateurs `proposer`, chacune justifiée par une hypothèse physique) ;
  2. les évalue en validation croisée par station entière (GroupKFold, docs/WORKFLOW.md) ;
  3. élague celles qui ne battent pas leur parent d'au moins `--gain-min` heures ;
  4. garde les `--largeur` meilleures (beam search) et recommence jusqu'à `--profondeur`.
Le résultat est un arbre lisible (experiments/tot/resultats/arbre_*.md) : chaque branche dit
quelle hypothèse a été testée et ce qu'elle a rapporté, ce qui alimente l'étude d'ablation.

Score de sélection : MAE moyenne par station, sur les stations de métropole seulement
(les 14 stations de test sont toutes en métropole, et chaque climat y pèse autant).

Règles : seules les données de train_dir sont lues ; les stations et années de test sont retirées
avant tout calcul (src/rules.py), et une assertion le vérifie.

Usage :
    python3 experiments/tot/arbre.py --train data/raw/kaggle/train
    python3 experiments/tot/arbre.py --train data/raw/kaggle/code_kit/sample/train --rapide
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
from src.contributions import nettoyage  # noqa: E402
from src.features import BLOCS, PENSEES  # noqa: E402
from src.rules import TEST_YEARS, is_test_station  # noqa: E402

GRAINE = 0
A_OUTREMER = True   # mis à jour par construire() : sans station d'outre-mer, l'option n'a pas de sens
NON_VARIABLES = {"station_id", "date", "date_j", "dh", "name"}
HP = {
    "base": dict(max_iter=300, learning_rate=0.08, max_leaf_nodes=31, min_samples_leaf=40),
    "profond": dict(max_iter=700, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=40),
}
VAR_HORAIRES = ["t", "u", "rr", "vt", "vx", "rg", "par_h", "i5", "u8", "u9"]
CTX_JOUR = ["tn", "tx", "um", "un", "rr", "rg", "v", "etpp", "u8", "u9"]


# --------------------------------------------------------------------------- données

def _lire(dossier: Path, sous: str) -> pd.DataFrame:
    fichiers = sorted(glob.glob(str(dossier / sous / "*.csv")))
    return pd.concat([pd.read_csv(f, dtype={"station_id": str}) for f in fichiers], ignore_index=True)


def charger(train_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lit train_dir et retire stations et années de test avant tout calcul."""
    st = pd.read_csv(train_dir / "stations.csv", dtype={"station_id": str})
    autorisees = set(st.loc[~st["name"].map(is_test_station), "station_id"])
    daily, hourly = _lire(train_dir, "daily"), _lire(train_dir, "hourly")
    for df in (daily, hourly):
        df["date"] = pd.to_datetime(df["date_j"])
    garder = lambda df: df[df["station_id"].isin(autorisees) & ~df["date"].dt.year.isin(TEST_YEARS)]
    daily, hourly = garder(daily), garder(hourly)
    daily = daily.merge(st[["station_id", "name", "altitude", "longitude", "latitude"]], on="station_id")
    assert not daily["name"].map(is_test_station).any() and not daily["date"].dt.year.isin(TEST_YEARS).any()
    assert not hourly["date"].dt.year.isin(TEST_YEARS).any()
    num = hourly.select_dtypes("float64").columns
    hourly[num] = hourly[num].astype("float32")
    hourly = hourly.sort_values(["station_id", "date", "heure"]).reset_index(drop=True)
    return daily.reset_index(drop=True), hourly


@dataclass
class Donnees:
    jour: pd.DataFrame                    # une ligne par station-jour avec dh connu
    colonnes_base: list[str]
    colonnes_blocs: dict[str, list[str]]
    heure: pd.DataFrame | None = None     # table horaire pour la famille hgb_heure (construite à la demande)
    hourly_brut: pd.DataFrame | None = None


def construire(train_dir: Path) -> Donnees:
    t0 = time.time()
    daily, hourly = charger(train_dir)
    colonnes_base = [c for c in daily.columns if c not in NON_VARIABLES]
    morceaux, colonnes_blocs = [daily], {}
    for nom, bloc in BLOCS.items():
        b = bloc(daily, hourly)
        colonnes_blocs[nom] = list(b.columns)
        morceaux.append(b)
    # référence physique : heures à HR >= s, pour s de 70 à 99
    phys = hourly[["station_id", "date"]].copy()
    for s in range(70, 100):
        phys[f"phys_{s}"] = (hourly["u"] >= s).astype("float32")
    phys = daily[["station_id", "date"]].merge(phys.groupby(["station_id", "date"]).sum().reset_index(),
                                                on=["station_id", "date"], how="left").drop(columns=["station_id", "date"])
    morceaux.append(phys.set_axis(daily.index))
    morceaux.append(nettoyage.jours_suspects(daily, hourly).add_prefix("susp_"))
    jour = pd.concat(morceaux, axis=1)
    jour = jour[jour["dh"].notna()].reset_index(drop=True)
    global A_OUTREMER
    A_OUTREMER = bool((~_metro(jour["station_id"])).any())
    print(f"[données] {len(jour)} station-jours, {jour.station_id.nunique()} stations, "
          f"{len(hourly)} lignes horaires, {time.time() - t0:.0f} s")
    return Donnees(jour, colonnes_base, colonnes_blocs, hourly_brut=hourly)


def table_horaire(d: Donnees) -> pd.DataFrame:
    """Une ligne par station-heure : variables horaires, voisinage temporel, contexte journalier."""
    if d.heure is not None:
        return d.heure
    h = d.hourly_brut
    x = h[["station_id", "date", "heure", "h"] + VAR_HORAIRES].copy()
    x["dep"] = (h["t"] - (243.12 * (g := np.log(h["u"].clip(1, 100) / 100) + 17.62 * h["t"] / (243.12 + h["t"]))
                          / (17.62 - g))).astype("float32")
    x["h_sin"], x["h_cos"] = np.sin(2 * np.pi * h["heure"] / 24), np.cos(2 * np.pi * h["heure"] / 24)
    x["i5_t"] = h["i5"] - h["t"]
    par_station = h.groupby("station_id")
    for k in (1, 2, 3):
        x[f"u_m{k}"] = par_station["u"].shift(k)
    x["u_p1"] = par_station["u"].shift(-1)
    x["rr_3h"] = par_station["rr"].transform(lambda s: s.rolling(3, min_periods=1).sum())
    x["rr_12h"] = par_station["rr"].transform(lambda s: s.rolling(12, min_periods=1).sum())
    x["hu90_6h"] = (h["u"] >= 90).astype("float32").groupby(h["station_id"]).transform(
        lambda s: s.rolling(6, min_periods=1).sum())
    ctx = d.jour[["station_id", "date", "altitude", "longitude", "latitude"] + CTX_JOUR]
    ctx = ctx.rename(columns={c: f"j_{c}" for c in CTX_JOUR})
    x = x.merge(ctx, on=["station_id", "date"], how="inner")   # seulement les jours où dh est connu
    doy = x["date"].dt.dayofyear
    x["doy_sin"], x["doy_cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    d.heure = x
    return x


# --------------------------------------------------------------------------- évaluation

def _metro(station_id: pd.Series) -> pd.Series:
    return ~station_id.astype(str).str.startswith("97")


def _suspects(jour: pd.DataFrame) -> pd.DataFrame:
    return jour[[c for c in jour.columns if c.startswith("susp_")]].rename(columns=lambda c: c[5:])


def _scores(jour: pd.DataFrame, pred: np.ndarray) -> dict:
    e = pd.DataFrame({"station_id": jour["station_id"].to_numpy(),
                      "err": np.abs(np.clip(pred, 0, 24) - jour["dh"].to_numpy())})
    par_station = e.groupby("station_id")["err"].mean()
    metro = par_station[_metro(par_station.index.to_series()).to_numpy()]
    # même score, calculé seulement sur les jours que nettoyage juge fiables (information, pas sélection)
    fiable = ~nettoyage.masque(_suspects(jour), "strict").to_numpy()
    ps = e[fiable].groupby("station_id")["err"].mean()
    ps = ps[_metro(ps.index.to_series()).to_numpy()]
    return {"score": round(float(metro.mean()), 4),
            "score_jours_fiables": round(float(ps.mean()), 4),
            "mae_globale": round(float(e["err"].mean()), 4),
            "mae_metro_pire": round(float(metro.max()), 3),
            "n_stations_metro": int(len(metro))}


def evaluer(cfg: dict, d: Donnees, n_plis: int, rapide: bool) -> dict:
    jour = d.jour
    plis = list(GroupKFold(n_splits=min(n_plis, jour.station_id.nunique())).split(jour, groups=jour.station_id))
    pred = np.full(len(jour), np.nan)
    hp = dict(HP[cfg["hp"]], random_state=GRAINE)
    if rapide:
        hp["max_iter"] = min(hp["max_iter"], 100)
    for tr, va in plis:
        tr = tr[_metro(jour.station_id.iloc[tr]).to_numpy()] if not cfg["outremer"] else tr
        a, b = jour.iloc[tr], jour.iloc[va]
        mode = cfg.get("nettoyage", "aucun")
        w = nettoyage.poids(_suspects(a), mode)
        a, w = a[w > 0].copy(), w[w > 0]
        if cfg["famille"] == "physique":
            # seuil d'HR choisi sur les stations d'entraînement du pli seulement
            err = {s: np.abs(a[f"phys_{s}"] - a["dh"]) for s in range(70, 100)}
            maes = {s: np.average(e.fillna(0), weights=w * e.notna()) for s, e in err.items()}
            s = min(maes, key=maes.get)
            pred[va] = b[f"phys_{s}"].fillna(a["dh"].median()).to_numpy()
        elif cfg["famille"] == "hgb_jour":
            cols = d.colonnes_base + [c for n in cfg["blocs"] for c in d.colonnes_blocs[n]]
            if mode == "corriger":
                # pseudo-étiquettes : modèle appris sur les jours fiables du pli d'entraînement
                faux = nettoyage.a_corriger(_suspects(a))
                propre = HistGradientBoostingRegressor(loss="absolute_error", **hp).fit(
                    a.loc[w == 1, cols], a.loc[w == 1, "dh"])
                if faux.any():
                    a.loc[faux, "dh"] = np.clip(propre.predict(a.loc[faux, cols]), 0, 24)
            m = HistGradientBoostingRegressor(loss="absolute_error", **hp).fit(a[cols], a["dh"], sample_weight=w)
            pred[va] = m.predict(b[cols])
        elif cfg["famille"] == "hgb_heure":
            x = table_horaire(d)
            cols = [c for c in x.columns if c not in ("station_id", "date", "heure", "h")]
            if not cfg["ctx_jour"]:
                cols = [c for c in cols if not c.startswith("j_")]
            stations_tr = set(a.station_id)
            xa = x[x.station_id.isin(stations_tr) & x.h.notna()]
            wj = pd.Series(w.to_numpy(), index=pd.MultiIndex.from_frame(a[["station_id", "date"]]))
            wa = wj.reindex(pd.MultiIndex.from_frame(xa[["station_id", "date"]])).fillna(0).to_numpy()
            xa, wa = xa[wa > 0], wa[wa > 0]
            if len(xa) > 800_000:
                i = np.random.default_rng(GRAINE).choice(len(xa), 800_000, replace=False)
                xa, wa = xa.iloc[i], wa[i]
            m = HistGradientBoostingRegressor(loss="squared_error", **hp).fit(xa[cols], xa["h"], sample_weight=wa)
            xb = x[x.station_id.isin(set(b.station_id))]
            somme = pd.Series(np.clip(m.predict(xb[cols]), 0, 1), index=xb.index).groupby(
                [xb.station_id, xb.date]).sum()
            cle = pd.MultiIndex.from_frame(b[["station_id", "date"]])
            pred[va] = somme.reindex(cle).fillna(a["dh"].median()).to_numpy()
    return _scores(jour, pred)


# --------------------------------------------------------------------------- arbre

@dataclass
class Noeud:
    id: int
    parent: int | None
    pensee: str
    cfg: dict
    profondeur: int
    score: float = np.nan
    mesures: dict = field(default_factory=dict)
    statut: str = "à évaluer"
    duree: float = 0.0


def cle(cfg: dict) -> str:
    return json.dumps({k: (sorted(v) if isinstance(v, (list, tuple, set)) else v) for k, v in cfg.items()},
                      sort_keys=True)


def racines() -> list[tuple[str, dict]]:
    base = {"blocs": (), "outremer": True, "hp": "base", "ctx_jour": False, "nettoyage": "aucun"}
    return [
        ("Référence physique : l'humectation suit l'humidité, dh ≈ nombre d'heures où HR ≥ seuil "
         "(seuil choisi sur les stations d'entraînement du pli).", dict(base, famille="physique")),
        ("Apprentissage sur les seules variables journalières : la réponse est une fonction non linéaire "
         "de l'humidité, de la pluie et du rayonnement du jour.", dict(base, famille="hgb_jour")),
        ("Changer de granularité : dh est la somme exacte des h horaires, donc prédire chaque heure "
         "puis sommer exploite la dynamique intra-journalière.", dict(base, famille="hgb_heure")),
    ]


def proposer(n: Noeud) -> list[tuple[str, dict]]:
    """Pensées filles d'un nœud : chaque opérateur change une seule chose (ablation lisible)."""
    c, out = n.cfg, []
    if c["famille"] == "physique":
        out.append(("Corriger la règle physique par apprentissage : garder les heures d'HR et laisser un "
                    "modèle apprendre les écarts (pluie, vent, rosée).",
                    dict(c, famille="hgb_jour", blocs=("humidite",))))
        return out
    if c["famille"] == "hgb_jour":
        for nom in BLOCS:
            if nom not in c["blocs"]:
                out.append((f"Ajouter le bloc « {nom} » : {PENSEES[nom]}", dict(c, blocs=tuple(c["blocs"]) + (nom,))))
        if n.profondeur >= 2:
            for nom in c["blocs"]:
                out.append((f"Retirer le bloc « {nom} » : est-il redondant avec les autres ?",
                            dict(c, blocs=tuple(b for b in c["blocs"] if b != nom))))
    if c["famille"] == "hgb_heure":
        out.append(("Donner au modèle horaire le contexte du jour (Tn, Tx, HR, pluie, ETP) : l'heure seule "
                    "ne dit pas si la journée est sèche.", dict(c, ctx_jour=not c["ctx_jour"])))
    if c.get("nettoyage", "aucun") == "aucun":
        out.append(("Retirer de l'entraînement les jours où le capteur d'humectation est en panne (séries "
                    "bloquées à 0 sous la pluie, 24 h par air sec) : de fausses étiquettes faussent l'apprentissage.",
                    dict(c, nettoyage="retirer")))
        out.append(("Pondérer au lieu de jeter : la météo de ces jours est juste, seule l'étiquette est douteuse ; "
                    "lui donner un poids selon la force de la preuve de panne.", dict(c, nettoyage="ponderer")))
        if c["famille"] == "hgb_jour":
            out.append(("Corriger au lieu de jeter : remplacer l'étiquette douteuse par celle d'un modèle appris sur "
                        "les jours fiables (pseudo-étiquetage), avec un poids réduit.", dict(c, nettoyage="corriger")))
    if A_OUTREMER:
        out.append(("Retirer l'outre-mer de l'entraînement : les stations de test sont en métropole, les climats "
                    "tropicaux peuvent brouiller le modèle." if c["outremer"] else
                    "Remettre l'outre-mer : plus de données, même tropicales, peuvent aider.",
                    dict(c, outremer=not c["outremer"])))
    if c["hp"] == "base":
        out.append(("Modèle plus riche (plus d'arbres, plus de feuilles) : les interactions humidité × vent × "
                    "rayonnement sont peut-être sous-apprises.", dict(c, hp="profond")))
    return out


JOURNAL = RACINE / "experiments" / "tot" / "resultats" / "noeuds.jsonl"


def lire_journal(journal: Path, contexte: dict) -> dict[str, dict]:
    """Nœuds déjà évalués (même données, mêmes plis, même mode) : configuration -> mesures."""
    if not journal.exists():
        return {}
    deja = {}
    for ligne in journal.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(ligne)
        except json.JSONDecodeError:   # dernière ligne tronquée par un arrêt brutal
            continue
        if e.get("contexte") == contexte:
            deja[e["cle"]] = e
    return deja


def chercher(d: Donnees, largeur: int, profondeur: int, gain_min: float, n_plis: int, rapide: bool,
             familles: set[str], journal: Path | None = None, contexte: dict | None = None) -> list[Noeud]:
    """Chaque nœud évalué est ajouté aussitôt à `journal` ; une relance reprend ceux qui y sont déjà."""
    arbre: list[Noeud] = []
    cache: dict[str, Noeud] = {}
    deja = lire_journal(journal, contexte) if journal else {}
    if deja:
        print(f"[reprise] {len(deja)} nœud(s) déjà évalué(s) lus dans {journal.name}")

    def evaluer_noeud(n: Noeud) -> None:
        k = cle(n.cfg)
        if k in cache:
            n.score, n.mesures, n.statut = cache[k].score, cache[k].mesures, f"doublon du nœud {cache[k].id}"
            return
        if k in deja:
            n.mesures, n.duree = deja[k]["mesures"], deja[k]["duree"]
            n.score = n.mesures["score"]
            cache[k] = n
            print(f"  [{n.id:>3}] prof. {n.profondeur}  score {n.score:.4f}  (repris)  {n.pensee[:90]}", flush=True)
            return
        t0 = time.time()
        n.mesures = evaluer(n.cfg, d, n_plis, rapide)
        n.score, n.duree = n.mesures["score"], time.time() - t0
        cache[k] = n
        if journal:
            journal.parent.mkdir(parents=True, exist_ok=True)
            with journal.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"contexte": contexte, "cle": k, "id": n.id, "parent": n.parent,
                                    "profondeur": n.profondeur, "pensee": n.pensee, "mesures": n.mesures,
                                    "duree": round(n.duree, 1), "heure": time.strftime("%Y-%m-%d %H:%M:%S")},
                                   ensure_ascii=False) + "\n")
        print(f"  [{n.id:>3}] prof. {n.profondeur}  score {n.score:.4f}  ({n.duree:.0f} s)  {n.pensee[:90]}",
              flush=True)

    frontiere = []
    for pensee, cfg in racines():
        if cfg["famille"] not in familles:
            continue
        n = Noeud(len(arbre), None, pensee, cfg, 0)
        arbre.append(n)
        evaluer_noeud(n)
        n.statut = "gardé"
        frontiere.append(n)

    for p in range(1, profondeur + 1):
        print(f"[profondeur {p}] {len(frontiere)} nœud(s) à développer")
        enfants = []
        for parent in frontiere:
            for pensee, cfg in proposer(parent):
                if cfg["famille"] not in familles:
                    continue
                n = Noeud(len(arbre), parent.id, pensee, cfg, p)
                arbre.append(n)
                evaluer_noeud(n)
                if n.statut.startswith("doublon"):
                    continue
                if n.score < parent.score - gain_min:
                    n.statut = "candidat"
                    enfants.append(n)
                else:
                    n.statut = f"élagué (gain {parent.score - n.score:+.4f} h)"
        enfants.sort(key=lambda n: n.score)
        for n in enfants[largeur:]:
            n.statut = "hors faisceau"
        frontiere = enfants[:largeur]
        for n in frontiere:
            n.statut = "gardé"
        if not frontiere:
            print("[arrêt] plus aucune pensée n'améliore son parent")
            break
    return arbre


# --------------------------------------------------------------------------- rapport

def rapport(arbre: list[Noeud], args, duree: float) -> Path:
    dossier = RACINE / "experiments" / "tot" / "resultats"
    dossier.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M")
    meilleur = min((n for n in arbre if not np.isnan(n.score)), key=lambda n: n.score)
    enfants: dict[int | None, list[Noeud]] = {}
    for n in arbre:
        enfants.setdefault(n.parent, []).append(n)

    lignes = [f"# Arbre de pensées du {time.strftime('%d/%m/%Y %H:%M')}", "",
              f"Données : `{args.train}`. Validation : GroupKFold à {args.plis} plis par station entière ; "
              "score = MAE moyenne par station de métropole (heures). Années 2024/2026 et stations de test exclues.",
              f"Paramètres : largeur {args.largeur}, profondeur {args.profondeur}, gain minimal {args.gain_min} h"
              f"{', mode rapide' if args.rapide else ''}. {len(arbre)} nœuds, {duree / 60:.1f} min.", "",
              f"**Meilleure branche : nœud {meilleur.id}, score {meilleur.score:.4f} h** "
              f"(MAE globale {meilleur.mesures['mae_globale']}).", "", "```"]

    def dessiner(pid, prefixe):
        fils = sorted(enfants.get(pid, []), key=lambda n: n.score)
        for i, n in enumerate(fils):
            dernier = i == len(fils) - 1
            marque = "★ " if n is meilleur else ""
            lignes.append(f"{prefixe}{'└─' if dernier else '├─'} [{n.id}] {marque}{n.score:.4f}  {n.statut}  "
                          f"{n.pensee.split(':')[0][:70]}")
            dessiner(n.id, prefixe + ("   " if dernier else "│  "))
    dessiner(None, "")
    lignes += ["```", "", "## Chemin de la meilleure branche", ""]
    chemin, n = [], meilleur
    while n is not None:
        chemin.append(n)
        n = arbre[n.parent] if n.parent is not None else None
    for n in reversed(chemin):
        lignes.append(f"- **[{n.id}] {n.score:.4f} h** : {n.pensee}")
    lignes += ["", f"Configuration finale : `{cle(meilleur.cfg)}`", ""]
    (dossier / f"arbre_{stamp}.md").write_text("\n".join(lignes), encoding="utf-8")
    (dossier / f"arbre_{stamp}.json").write_text(json.dumps(
        [dict(n.__dict__, score=None if np.isnan(n.score) else n.score) for n in arbre],
        ensure_ascii=False, indent=1, default=list), encoding="utf-8")
    return dossier / f"arbre_{stamp}.md"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--train", default=str(RACINE / "data/raw/kaggle/train"))
    ap.add_argument("--largeur", type=int, default=3, help="nombre de pensées gardées à chaque profondeur")
    ap.add_argument("--profondeur", type=int, default=4)
    ap.add_argument("--gain-min", type=float, default=0.005, help="gain minimal (h) pour garder une pensée")
    ap.add_argument("--plis", type=int, default=5)
    ap.add_argument("--familles", default="physique,hgb_jour,hgb_heure")
    ap.add_argument("--rapide", action="store_true", help="100 itérations au plus (pour tester le code)")
    ap.add_argument("--journal", default=str(JOURNAL),
                    help="fichier où chaque nœud est sauvegardé dès son évaluation (reprise après arrêt)")
    ap.add_argument("--sans-reprise", action="store_true", help="ignorer les nœuds déjà présents dans le journal")
    args = ap.parse_args()
    t0 = time.time()
    d = construire(Path(args.train))
    contexte = {"train": str(Path(args.train).resolve()), "plis": args.plis, "rapide": args.rapide}
    journal = Path(args.journal)
    if args.sans_reprise and journal.exists():
        journal.rename(journal.with_suffix(f".{time.strftime('%Y%m%d_%H%M%S')}.jsonl"))
    arbre = chercher(d, args.largeur, args.profondeur, args.gain_min, args.plis, args.rapide,
                     set(args.familles.split(",")), journal, contexte)
    chemin = rapport(arbre, args, time.time() - t0)
    print(f"[rapport] {chemin.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
