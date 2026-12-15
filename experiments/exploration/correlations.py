"""Exploration rapide et sans modèle prédictif : quels liens simples y a-t-il dans les données ?

Cinq analyses « naïves », quelques minutes au plus :
  1. corrélation de rang (Spearman) de chaque variable avec dh ;
  2. information mutuelle avec dh (capte aussi les liens non monotones) ;
  3. groupes de variables redondantes (|Spearman| >= 0.9 entre elles) ;
  4. ACP : combien de directions résument les variables, et lesquelles suivent dh ;
  5. k-moyennes : régimes météo des station-jours (dh moyen par régime) et types de stations.

Mêmes données que l'arbre (experiments/tot/arbre.py) : train_dir sans stations ni années de test.
Rapport : experiments/exploration/resultats/correlations_<date>.md

Usage :
    python3 experiments/exploration/correlations.py [--train data/raw/kaggle/train] [--n 60000]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.feature_selection import mutual_info_regression

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "experiments" / "tot"))
sys.path.insert(0, str(RACINE))
import arbre  # noqa: E402  (chargement filtré + blocs de variables)

GRAINE = 0


def tableau(df: pd.DataFrame, cols: list[str], fmt: str = "{:.3f}") -> list[str]:
    lignes = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df[cols].iterrows():
        lignes.append("| " + " | ".join(fmt.format(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return lignes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default=str(RACINE / "data/raw/kaggle/train"))
    ap.add_argument("--n", type=int, default=60_000, help="station-jours tirés pour les calculs coûteux")
    ap.add_argument("--k-jours", type=int, default=6)
    ap.add_argument("--k-stations", type=int, default=4)
    args = ap.parse_args()
    t0 = time.time()

    d = arbre.construire(Path(args.train))
    jour = d.jour
    blocs = [c for n, cs in d.colonnes_blocs.items() for c in cs]
    variables = [c for c in d.colonnes_base + blocs
                 if pd.api.types.is_numeric_dtype(jour[c]) and jour[c].nunique() > 1]
    origine = {c: "journalière" for c in d.colonnes_base}
    origine.update({c: f"bloc {n}" for n, cs in d.colonnes_blocs.items() for c in cs})
    ech = jour.sample(min(args.n, len(jour)), random_state=GRAINE)
    X = ech[variables].astype("float64")
    Xi = X.fillna(X.median())
    Z = (Xi - Xi.mean()) / Xi.std().replace(0, 1)
    out = [f"# Exploration rapide des corrélations ({time.strftime('%d/%m/%Y %H:%M')})", "",
           f"Données : `{args.train}`, stations et années de test retirées. {len(jour)} station-jours, "
           f"{jour.station_id.nunique()} stations ; calculs sur un tirage de {len(ech)} station-jours "
           f"(graine {GRAINE}). {len(variables)} variables : {len(d.colonnes_base)} journalières + "
           f"{len(blocs)} issues des blocs horaires.", ""]

    # 1-2. lien de chaque variable avec dh
    sp = ech[variables + ["dh"]].corr(method="spearman")["dh"].drop("dh")
    mi = pd.Series(mutual_info_regression(Xi, ech["dh"], random_state=GRAINE, n_neighbors=5), index=variables)
    lien = pd.DataFrame({"variable": variables, "origine": [origine.get(v, "") for v in variables],
                         "spearman": sp[variables].to_numpy(), "info_mutuelle": mi[variables].to_numpy()})
    lien["|spearman|"] = lien["spearman"].abs()
    lien = lien.sort_values("info_mutuelle", ascending=False)
    out += ["## 1-2. Lien de chaque variable avec dh", "",
            "Spearman : lien monotone (signe = sens). Information mutuelle (nats) : tout type de lien. "
            "Triées par information mutuelle ; 20 premières.", ""]
    out += tableau(lien.head(20), ["variable", "origine", "spearman", "info_mutuelle"])
    out += ["", "Les 8 variables les moins liées à dh :", ""]
    out += tableau(lien.tail(8), ["variable", "origine", "spearman", "info_mutuelle"])

    # 3. variables redondantes
    c = X.corr(method="spearman").abs().fillna(0)
    np.fill_diagonal(c.values, 1)
    groupes = fcluster(linkage(squareform(1 - c.values, checks=False), "average"), t=0.1, criterion="distance")
    out += ["", "## 3. Groupes de variables redondantes (|Spearman| moyen ≥ 0.9)", "",
            "Dans chaque groupe, garder une variable suffit souvent ; la première citée est la plus liée à dh.", ""]
    for g in pd.Series(groupes, index=variables).groupby(groupes):
        membres = sorted(g[1].index, key=lambda v: -mi[v])
        if len(membres) > 1:
            out.append(f"- {', '.join(f'`{m}`' for m in membres)}")

    # 4. ACP
    pca = PCA(n_components=10, random_state=GRAINE).fit(Z)
    comp = pca.transform(Z)
    cum = np.cumsum(pca.explained_variance_ratio_)
    out += ["", "## 4. ACP sur les variables standardisées", "",
            "Part de variance cumulée : " + ", ".join(f"{i + 1} : {v:.0%}" for i, v in enumerate(cum)) + ".", "",
            "| axe | variance | Spearman avec dh | variables qui le portent le plus |", "|---|---|---|---|"]
    for i in range(5):
        charges = pd.Series(pca.components_[i], index=variables)
        top = charges.abs().sort_values(ascending=False).index[:5]
        r = pd.Series(comp[:, i]).corr(ech["dh"].reset_index(drop=True), method="spearman")
        out.append(f"| {i + 1} | {pca.explained_variance_ratio_[i]:.0%} | {r:+.2f} | "
                   + ", ".join(f"{v} ({charges[v]:+.2f})" for v in top) + " |")

    # 5a. régimes de jours
    km = KMeans(args.k_jours, n_init=5, random_state=GRAINE).fit(Z)
    ech = ech.assign(regime=km.labels_)
    zc = pd.DataFrame(km.cluster_centers_, columns=variables)
    out += ["", f"## 5a. Régimes de jours (k-moyennes, k = {args.k_jours}, sans utiliser dh)", "",
            "dh n'entre pas dans le regroupement : on regarde ensuite s'il sépare bien dh.", "",
            "| régime | part | dh moyen | dh médian | écart-type dh | part dh = 0 | variables qui le distinguent (z) |",
            "|---|---|---|---|---|---|---|"]
    for k, g in sorted(ech.groupby("regime"), key=lambda t: t[1]["dh"].mean()):
        top = zc.loc[k].abs().sort_values(ascending=False).index[:4]
        out.append(f"| {k} | {len(g) / len(ech):.0%} | {g.dh.mean():.1f} | {g.dh.median():.1f} | {g.dh.std():.1f} | "
                   f"{(g.dh == 0).mean():.0%} | " + ", ".join(f"{v} {zc.loc[k, v]:+.1f}" for v in top) + " |")
    entre = ech.groupby("regime")["dh"].transform("mean")
    r2 = 1 - ((ech.dh - entre) ** 2).sum() / ((ech.dh - ech.dh.mean()) ** 2).sum()
    mae = (ech.dh - ech.groupby("regime")["dh"].transform("median")).abs().mean()
    out += ["", f"Le seul régime explique {r2:.0%} de la variance de dh ; prédire la médiane du régime donne une "
            f"MAE de {mae:.2f} h (sur le tirage, sans validation : ordre de grandeur seulement).", ""]

    # 5b. types de stations
    profil = jour.groupby("station_id")[variables].mean()
    profil = profil.loc[:, profil.std() > 0]
    zp = (profil - profil.mean()) / profil.std()
    zp = zp.fillna(0)
    ks = KMeans(args.k_stations, n_init=10, random_state=GRAINE).fit(zp)
    st = pd.DataFrame({"type": ks.labels_, "dh_moyen": jour.groupby("station_id")["dh"].mean()},
                      index=profil.index).join(jour.groupby("station_id")["name"].first())
    centres = pd.DataFrame(ks.cluster_centers_, columns=profil.columns)
    out += [f"## 5b. Types de stations (k-moyennes sur le profil moyen, k = {args.k_stations})", "",
            "| type | stations | dh moyen | traits marquants (z) | exemples |", "|---|---|---|---|---|"]
    for k, g in sorted(st.groupby("type"), key=lambda t: t[1]["dh_moyen"].mean()):
        top = centres.loc[k].abs().sort_values(ascending=False).index[:3]
        out.append(f"| {k} | {len(g)} | {g.dh_moyen.mean():.1f} | "
                   + ", ".join(f"{v} {centres.loc[k, v]:+.1f}" for v in top) + " | "
                   + ", ".join(g["name"].head(4)) + " |")
    out += ["", f"Durée : {time.time() - t0:.0f} s.", ""]

    dossier = RACINE / "experiments" / "exploration" / "resultats"
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"correlations_{time.strftime('%Y%m%d_%H%M')}.md"
    chemin.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    print(f"[rapport] {chemin.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
