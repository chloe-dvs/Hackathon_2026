"""AS1 : modèle à deux états (mouillé / sec) de l'humectation horaire, et loi du nombre d'heures mouillées.

Idée (Arne Skaug pour Antoine, 16/12/2026). Les modèles horaires de l'équipe prédisent chaque heure
séparément, puis font la somme. Or le mouillage et le séchage sont deux physiques différentes : une feuille
sèche se mouille par la rosée, le brouillard ou la pluie ; une feuille mouillée le reste tant que le soleil
et le vent ne l'ont pas séchée. AS1 apprend donc, sur toutes les heures d'entraînement, la probabilité
d'être mouillé à l'heure t sachant l'état de l'heure t-1 :
    a_t = P(mouillé à t | mouillé à t-1, météo)      (persistance, séchage)
    b_t = P(mouillé à t | sec à t-1, météo)          (apparition : rosée, pluie, brouillard)
Un seul XGBoost (objectif reg:logistic, cible h dans [0, 1]) reçoit l'état précédent comme variable
`etat_prec` (0 ou 1, vrai état de h à t-1 pendant l'apprentissage) ; en prédiction on l'appelle deux fois,
avec etat_prec = 1 puis 0.

On enchaîne ensuite les 24 heures du jour J par programmation dynamique sur (état, nombre d'heures
mouillées) : on obtient la loi complète P(K = k), k = 0..24, du nombre d'heures mouillées du jour. L'état
de départ vient d'une propagation sur la veille J-1 (24 heures de chauffe à partir de la loi stationnaire).
Sorties journalières (variables `tr_*`) : espérance, médiane (prédiction optimale pour la MAE), P(K = 0)
(jour sec), P(K >= 22) (jour saturé), quartiles 25 % et 75 %.

Deux usages, mesurés par le script ci-dessous :
- `seul` : la médiane de la loi est la prédiction (aucun modèle journalier) ;
- `empile` : les variables tr_* entrent dans le modèle journalier de D3 (1 graine par défaut), comme le
  modèle horaire v2 : prédictions hors pli (GroupKFold interne par station) pour les jours
  d'entraînement, modèle final pour les jours à prédire ;
- `ref` : même code, sans les variables tr_* (référence de D3 à 1 graine, même machine).

Règles (docs/REGLES_DONNEES.md) : tout est appris dans fit sur les seules lignes autorisées (read_dir avec
for_training=True, assert_training_allowed) ; h n'est jamais lue en prédiction ; l'état précédent
d'apprentissage n'est lu que si l'heure précédente appartient à un jour d'entraînement.

Usage, depuis la racine du dépôt, environnement d1\\.venv :
    python -m experiments.as1.as1 --train <train_dir> --mode seul --mesures 2025,fixe,2023
    python -m experiments.as1.as1 --train <train_dir> --mode empile --mesures 2025,fixe,2023
    python -m experiments.as1.as1 --train <train_dir> --mode empile --mesures aucune --graines 3 \\
        --test <test_dir> --sample-submission <sample_submission.csv>     (CSV seul, sans CV)
Chaque mesure écrit experiments/as1/resultats/<mode>_<mesure>.json et est sautée si ce fichier existe
(reprise après coupure). --params '{...}' complète les paramètres de D3 à 1 graine. Ajouts de la nuit du
16 au 17/12 : --tag (suffixe des fichiers), --hp (hyperparamètres XGBoost d'AS1), --poids-anciens et
--annee-poids-plein (mode seul), prédictions hors pli dans <mode>_<mesure><tag>_oof.npz.
Version intégrée au modèle de l'équipe : Model(use_transitions=True), src/transitions.py.

Antoine CASSE
"""

from __future__ import annotations

import argparse
import inspect
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.cv import mae_par_climat
from src.data import TARGET, add_blocks, read_dir
from src.model import MAX_HOURS, OUTREMER_MAX_LONGITUDE, Model
from src.rules import assert_training_allowed
from src.validation import station_cv

# Modèle à deux états : src/transitions.py (même code que celui des mesures de la nuit du 16 au 17/12,
# déplacé pour Model(use_transitions=True)). HP_AS1 est le même dictionnaire : --hp le modifie en place.
from src.transitions import (  # noqa: F401 (réexportés pour les tests et les analyses)
    CLES, COLONNES_JOUR, HP_AS1, SEUIL_MOUILLE, SEUIL_SATURE, TAILLE_LOT, ModeleTransitions, _creneau,
    joindre, loi_du_jour, resumer,
)

# D3 à 1 graine (passation, section 5) : base des modes empile et ref.
D3_1G = {"use_rupture_continue": False, "use_glissant": False, "n_graines": 1, "reseau_canaux_d1": True}
# Références D1 sur le PC d'Antoine (MAE moyenne par climat ; D3 à 1 graine est au niveau de D1).
REF_D1 = {"fixe": 2.898, "2025": 2.880, "2023": 2.560}
SORTIE = Path("experiments/as1/resultats")


def _hors_outremer(X: pd.DataFrame) -> pd.Series:
    if "longitude" not in X.columns:
        return pd.Series(True, index=X.index)
    return ~(pd.to_numeric(X["longitude"], errors="coerce") < OUTREMER_MAX_LONGITUDE)


# ---------------------------------------------------------------------------------------------------
# Les deux usages
# ---------------------------------------------------------------------------------------------------

class AS1Seul:
    """Prédiction = médiane de la loi du jour (mode seul). Même interface que Model pour station_cv."""

    def __init__(self, random_state: int = 0, regime: bool = True, rupture_continue: bool = False,
                 registre: dict | None = None, poids_annees=None):
        self.random_state = random_state
        self.regime = regime
        self.rupture_continue = rupture_continue
        self.poids_annees = poids_annees   # fonction (années) -> poids, ou None (local, nuit du 17/12)
        self.registre = registre   # index de ligne -> variables tr_* (pour comparer médiane et espérance)

    def fit_frame(self, X: pd.DataFrame, y, hourly: pd.DataFrame | None = None) -> "AS1Seul":
        assert_training_allowed(X, "date", "station_name")
        garde = _hors_outremer(X)
        self.repli_ = float(np.median(np.asarray(y, dtype=float)[garde.to_numpy()]))
        self.m_ = ModeleTransitions(random_state=self.random_state, regime=self.regime,
                                    rupture_continue=self.rupture_continue,
                                    poids_annees=self.poids_annees).fit(hourly, X.loc[garde])
        return self

    def predict_frame(self, X: pd.DataFrame, hourly: pd.DataFrame | None = None) -> np.ndarray:
        v = joindre(X, self.m_.variables(hourly, X))
        if self.registre is not None:
            self.registre.update(zip(X.index, v[COLONNES_JOUR].to_numpy()))
        pred = v["tr_med"].fillna(v["tr_moy"]).fillna(self.repli_).to_numpy(float)
        return np.clip(pred, 0.0, MAX_HOURS)


class ModelAS1(Model):
    """Model (D1 / D3) dont le modèle journalier reçoit en plus les variables tr_* d'AS1 (mode empile)."""

    def __init__(self, use_transitions: bool = True, transitions_n_plis: int = 4, **params):
        # AS1 est géré ici ; celui que Model a reçu depuis (src/transitions.py) reste coupé, pour que les
        # mesures de ce script restent celles de la nuit du 16 au 17/12.
        super().__init__(**{**params, "use_transitions": False})
        self.as1_actif = use_transitions
        self.transitions_n_plis = transitions_n_plis

    def _params_init(self) -> dict:
        noms = [n for n in inspect.signature(Model.__init__).parameters if n != "self"]
        d = {n: getattr(self, n) for n in noms if hasattr(self, n)}
        d.update(use_transitions=self.as1_actif, transitions_n_plis=self.transitions_n_plis)
        return d

    def fit_frame(self, X: pd.DataFrame, y, hourly: pd.DataFrame | None = None) -> "ModelAS1":
        self.as1_transitions_ = None
        if int(getattr(self, "n_graines", 1)) > 1 or not self.as1_actif:
            super().fit_frame(X, y, hourly=hourly)   # graines : chaque copie est un ModelAS1
            for copie in getattr(self, "graines_", None) or []:
                copie.registre = getattr(self, "registre", None)
            return self
        assert_training_allowed(X, self.date_col, self.station_name_col)
        if hourly is None or hourly.empty:
            raise ValueError("use_transitions=True demande les données horaires (hourly)")
        poids = self._poids_annees if float(getattr(self, "poids_anciens", 1.0)) != 1.0 else None
        self.as1_transitions_ = ModeleTransitions(
            random_state=self.random_state, n_plis=self.transitions_n_plis,
            regime=self.use_regime_capteur, rupture_continue=self.use_rupture_continue, poids_annees=poids)
        garde = _hors_outremer(X)
        X = joindre(X, self.as1_transitions_.fit_hors_pli(hourly, X.loc[garde]))
        return super().fit_frame(X, y, hourly=hourly)

    def predict_frame(self, X: pd.DataFrame, hourly: pd.DataFrame | None = None) -> np.ndarray:
        if getattr(self, "graines_", None) is None and getattr(self, "as1_transitions_", None) is not None:
            X = joindre(X, self.as1_transitions_.variables(hourly, X))
            registre = getattr(self, "registre", None)   # mesures : AS1 seul noté dans la même CV
            if registre is not None:
                registre.update(zip(X.index, X[COLONNES_JOUR].to_numpy()))
        return super().predict_frame(X, hourly=hourly)


# ---------------------------------------------------------------------------------------------------
# Mesures
# ---------------------------------------------------------------------------------------------------

def _params(mode: str, extra: dict) -> dict:
    if mode == "seul":
        return dict(extra)
    base = {**D3_1G, **extra}
    base["use_transitions"] = mode == "empile"
    return base


def _poids_annees_seul(params: dict):
    """Mode seul : poids `poids_anciens` pour les années < `annee_poids_plein` (None si non demandé)."""
    p, a = params.get("poids_anciens"), params.get("annee_poids_plein")
    if p is None or a is None:
        return None
    return lambda annees: np.where(np.asarray(annees) < a, float(p), 1.0)


def preparer(train_dir: str, params: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Données d'entraînement autorisées, blocs de variables de Model calculés une fois."""
    modele = ModelAS1(**{k: v for k, v in params.items() if k in inspect.signature(Model.__init__).parameters})
    raw = modele.ecreter_hr(read_dir(train_dir, for_training=True))
    df = add_blocks(raw, modele._blocks()).dropna(subset=[TARGET]).reset_index(drop=True)
    return df, raw.hourly


def mesurer(mode: str, mesure: str, df: pd.DataFrame, hourly: pd.DataFrame, params: dict) -> dict:
    annees = None if mesure == "fixe" else [int(mesure)]
    registre: dict = {}
    if mode == "seul":
        fabrique = lambda: AS1Seul(regime=params.get("regime", True),           # noqa: E731
                                   rupture_continue=params.get("rupture_continue", False), registre=registre,
                                   poids_annees=_poids_annees_seul(params))
    else:
        def fabrique():
            m = ModelAS1(**params)
            m.registre = registre
            return m
    t0 = time.time()
    res = station_cv(df, fabrique, target_col=TARGET, date_col="date", station_col="station_id",
                     station_name_col="station_name", n_splits=5, hourly=hourly, annees_val=annees)
    y = df[TARGET].to_numpy(float)
    evalue = ~np.isnan(res["oof"])
    d = df[evalue].reset_index(drop=True)
    err = pd.Series(np.abs(res["oof"][evalue] - y[evalue]))
    out = {"mode": mode, "mesure": mesure, "params": params, "mae": round(float(err.mean()), 4)}
    out.update(mae_par_climat(d["station_id"], err))
    out["mae_by_station"] = err.groupby(d["station_name"].to_numpy()).mean().round(3).to_dict()
    biais = pd.Series(res["oof"][evalue] - y[evalue])
    out["biais"] = round(float(biais.mean()), 3)
    classes = pd.cut(pd.Series(y[evalue]), [-0.01, 0, 6, 12, 18, 23.99, 24], labels=[
        "0", "]0;6]", "]6;12]", "]12;18]", "]18;24[", "24"])
    out["biais_par_dh"] = biais.groupby(classes.to_numpy(), observed=True).mean().round(2).to_dict()
    if registre:   # la même CV notée avec d'autres sorties d'AS1 (information, rien n'est choisi ici)
        idx = np.flatnonzero(evalue)
        tr = np.array([registre.get(i, [np.nan] * len(COLONNES_JOUR)) for i in idx], dtype=float)
        repli = float(np.nanmedian(y))
        med = np.clip(np.where(np.isnan(tr[:, 1]), np.nan_to_num(tr[:, 0], nan=repli), tr[:, 1]), 0, MAX_HOURS)
        moy = np.clip(np.nan_to_num(tr[:, 0], nan=repli), 0, MAX_HOURS)
        variantes = {"esperance": moy}
        if mode != "seul":
            variantes["as1_seul_mediane"] = med
            for w in (0.25, 0.5, 0.6, 0.75):
                variantes[f"melange_{w}_as1"] = (1 - w) * res["oof"][evalue] + w * med
        # Prédictions hors pli gardées pour régler le mélange sans relancer la CV (local, PC d'Antoine).
        # index = ligne de df (identique d'un mode à l'autre) : sert à aligner seul et empilé.
        out["_oof"] = {"index": idx, "oof": res["oof"][evalue], "med": med, "y": y[evalue],
                       "station_id": d["station_id"].astype(str).to_numpy(), "date": d["date"].astype(str).to_numpy()}
        for nom, pred in variantes.items():
            e = pd.Series(np.abs(pred - y[evalue]))
            out[nom] = {"mae": round(float(e.mean()), 4), **mae_par_climat(d["station_id"], e)}
    out["secondes"] = round(time.time() - t0, 1)
    return out


def soumission(train_dir: str, test_dir: str, sample_path: str, out: str, mode: str, params: dict) -> float:
    t0 = time.time()
    if mode == "seul":
        raw = read_dir(train_dir, for_training=True)
        daily = raw.daily.dropna(subset=[TARGET]).reset_index(drop=True)
        m = AS1Seul().fit_frame(daily.drop(columns=[TARGET]), daily[TARGET], hourly=raw.hourly)
        fit_s = time.time() - t0
        rt = read_dir(test_dir, for_training=False)
        X = rt.daily.drop(columns=[TARGET], errors="ignore")
        pred = pd.DataFrame({"station_id": X["station_id"], "date": X["date"].dt.strftime("%Y-%m-%d"),
                             "dh": m.predict_frame(X, hourly=rt.hourly)})
    else:
        m = ModelAS1(**params).fit(train_dir)
        fit_s = time.time() - t0
        pred = m.predict(test_dir)
    pred["id"] = pred["station_id"].astype(str) + "_" + pred["date"].astype(str)
    sample = pd.read_csv(sample_path, dtype={"id": str})
    sub = sample[["id"]].merge(pred[["id", "dh"]], on="id", how="left")
    manque = int(sub["dh"].isna().sum())
    if manque:
        raise ValueError(f"{manque} lignes du sample_submission sans prédiction")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    sub.to_csv(out, index=False)
    return fit_s


def journal(msg: str) -> None:
    ligne = f"{time.strftime('%H:%M:%S')} {msg}"
    print(ligne, flush=True)
    with open(SORTIE / "journal.txt", "a", encoding="utf-8") as f:
        f.write(ligne + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True)
    ap.add_argument("--mode", choices=("seul", "empile", "ref"), required=True)
    ap.add_argument("--mesures", default="2025,fixe,2023")
    ap.add_argument("--params", default="{}")
    ap.add_argument("--graines", type=int, help="n_graines des modes empile et ref (défaut 1) ; évite le JSON sous PowerShell")
    ap.add_argument("--test")
    ap.add_argument("--sample-submission")
    ap.add_argument("--out")
    ap.add_argument("--poids-anciens", type=float, help="mode seul : poids des années < --annee-poids-plein")
    ap.add_argument("--annee-poids-plein", type=int, help="mode seul : première année à poids 1")
    ap.add_argument("--hp", default="", help="JSON fusionné dans HP_AS1 (ex. '{\"max_leaves\": 63}')")
    ap.add_argument("--tag", default="", help="suffixe des fichiers de résultats (ex. _3g), pour ne pas sauter une mesure déjà faite")
    a = ap.parse_args()
    SORTIE.mkdir(parents=True, exist_ok=True)
    if a.hp:
        # JSON, ou « cle=valeur,cle=valeur » (PowerShell 5 retire les guillemets passés à python).
        HP_AS1.update(json.loads(a.hp) if a.hp.lstrip().startswith("{") else
                      {k.strip(): json.loads(v) for k, v in (p.split("=", 1) for p in a.hp.split(","))})   # surcharge des hyperparamètres XGBoost d'AS1 (modes seul et empile)
        journal(f"HP_AS1 = {json.dumps(HP_AS1)}")
    extra = json.loads(a.params)
    if a.graines:
        extra["n_graines"] = a.graines
    if a.mode == "seul" and a.poids_anciens is not None and a.annee_poids_plein is not None:
        extra.update(poids_anciens=a.poids_anciens, annee_poids_plein=a.annee_poids_plein)
    params = _params(a.mode, extra)
    mesures = [m.strip() for m in a.mesures.split(",") if m.strip() and m.strip().lower() != "aucune"]
    journal(f"AS1 mode {a.mode}, mesures {mesures}, paramètres {json.dumps(params)}")
    df = hourly = None
    for mesure in mesures:
        cible = SORTIE / f"{a.mode}_{mesure}{a.tag}.json"
        if cible.exists() and cible.stat().st_size > 0:
            journal(f"déjà fait : {cible.name}")
            continue
        if df is None:
            t0 = time.time()
            df, hourly = preparer(a.train, params)
            journal(f"données prêtes en {time.time() - t0:.0f} s : {len(df)} jours, {len(hourly)} heures")
        journal(f"lance {a.mode} {mesure}")
        try:
            r = mesurer(a.mode, mesure, df, hourly, params)
        except Exception as e:   # une mesure en échec n'arrête pas les suivantes
            journal(f"ÉCHEC {a.mode} {mesure} : {e!r}")
            continue
        oof = r.pop("_oof", None)
        if oof is not None:
            np.savez_compressed(SORTIE / f"{a.mode}_{mesure}{a.tag}_oof.npz", **oof)
        cible.write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
        c = r.get("mae_climate_mean")
        ref = REF_D1.get(mesure)
        ecart = f"{c - ref:+.3f} contre D1 {ref}" if (c is not None and ref is not None) else "pas de référence D1"
        extra = "".join(f" ; {nom} : climat {r[nom].get('mae_climate_mean')}"
                        for nom in ("esperance", "as1_seul_mediane", "melange_0.25_as1", "melange_0.5_as1",
                                    "melange_0.6_as1", "melange_0.75_as1")
                        if nom in r)
        journal(f"fini {a.mode} {mesure} en {r['secondes']:.0f} s : climat {c} ({ecart}), "
                f"globale {r['mae']:.3f}, par climat {r.get('mae_by_climate')}{extra}")
    if a.test:
        g = params.get("n_graines", 1)
        out = a.out or f"soumissions_locales/AS1_{a.mode}{'' if a.mode == 'seul' else f'_{g}g'}.csv"
        journal(f"soumission {a.mode} : fit complet puis prédiction")
        fit_s = soumission(a.train, a.test, a.sample_submission, out, a.mode, params)
        journal(f"soumission écrite dans {out} (fit {fit_s:.0f} s)")
    journal("terminé")
    # Sous Windows, Python peut planter en se fermant après un calcul GPU (src/cv.py) : sortie directe.
    sys.stdout.flush()
    sys.stderr.flush()
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(-1), 0)
    os._exit(0)


if __name__ == "__main__":
    main()
