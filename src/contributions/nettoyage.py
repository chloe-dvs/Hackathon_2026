"""Nettoyage de la cible : repérer les jours où le capteur d'humectation est probablement en panne.

Ne s'applique qu'aux données d'entraînement (dans fit) : on retire des lignes d'apprentissage,
on ne modifie jamais les entrées ni les prédictions. Les règles sont fixes (seuils écrits à la main,
justifiés par l'exploration du 14/12 sur train/) : rien n'est appris, et aucune donnée de test n'est lue.

Constats qui motivent les règles (train/, 39 stations, 137 356 jours avec dh) :
- 3 556 jours dans des séries d'au moins 30 jours à dh = 0, avec 1 243 jours de pluie dedans
  (ex. NAIZIN : 569 jours à 0 malgré 976 mm de pluie ; FAGNIÈRES : 350 jours, 866 mm). Un capteur
  qui ne voit pas la pluie est en panne.
- 2 810 jours à dh = 0 alors que la pluie horaire du même jour dépasse 1 mm.
- 197 jours à dh ≈ 24 h alors que l'HR minimale est sous 50 % et qu'il ne pleut pas : capteur bloqué mouillé.
- Le rr journalier est cumulé de 6 h à 6 h (corrélation 0,83 seulement avec la pluie horaire du même
  date_j) : les règles utilisent donc la pluie horaire, alignée sur dh (dh = somme des h horaires).

Entrées : `daily` (station_id, date, dh, un) et `hourly` (station_id, date, rr, u), triés ou non.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

KEYS = ["station_id", "date"]

# Seuils (heures, mm, %)
PLUIE_MOUILLE = 1.0        # pluie horaire du jour (mm) qui mouille forcément le capteur
PLUIE_ISOLEE = 2.0         # seuil plus strict pour un jour sec isolé
SERIE_MIN = 7              # longueur minimale (jours) d'une série suspecte
PREUVES_SERIE = 2          # jours de pluie nécessaires pour condamner une série de dh = 0
HR_SECHE = 50.0            # HR minimale (%) incompatible avec 24 h d'humectation sans pluie
HEURES_MIN = 20            # couverture horaire minimale pour que les variables horaires aient un sens


def _series(flag: pd.Series, station: pd.Series, date: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Identifiant et longueur de la série de jours consécutifs où `flag` est vrai, par station.

    Lignes triées par station puis date. Un trou de dates (jour absent, années de test retirées)
    coupe la série : deux suites de part et d'un trou ne forment pas une seule série.
    """
    trou = date.diff() != pd.Timedelta(days=1)
    rupture = (flag != flag.groupby(station).shift()) | (station != station.shift()) | trou
    ident = rupture.cumsum()
    longueur = flag.groupby(ident).transform("sum")
    return ident, longueur.where(flag, 0)


def jours_suspects(daily: pd.DataFrame, hourly: pd.DataFrame) -> pd.DataFrame:
    """Une colonne booléenne par règle, index de `daily`. Vrai = jour à retirer de l'entraînement."""
    cles = [hourly["station_id"], hourly["date"]]
    agg = pd.DataFrame({
        "pluie_h": hourly["rr"].groupby(cles).sum(min_count=1),
        "n_heures": hourly["u"].groupby(cles).count(),
    }).reset_index()
    d = daily[KEYS + ["dh", "un"]].reset_index().merge(agg, on=KEYS, how="left")
    d = d.sort_values(KEYS).reset_index(drop=True)
    pluie = d["pluie_h"].fillna(0)
    sec, mouille = d["dh"] == 0, d["dh"] >= 23.5

    # R1 : série d'au moins 7 jours à dh = 0 contenant au moins 2 jours de pluie -> toute la série
    ident, longueur = _series(sec, d["station_id"], d["date"])
    preuves = (sec & (pluie >= PLUIE_MOUILLE)).groupby(ident).transform("sum")
    r1 = sec & (longueur >= SERIE_MIN) & (preuves >= PREUVES_SERIE)

    # R2 : jour sec isolé alors qu'il a plu au moins 2 mm dans la journée
    r2 = sec & (pluie >= PLUIE_ISOLEE) & ~r1

    # R3 : humectation quasi totale impossible (air sec, pas de pluie), et la série qui la contient
    impossible = mouille & (d["un"] < HR_SECHE) & (pluie < 0.2)
    ident, longueur = _series(mouille, d["station_id"], d["date"])
    serie_condamnee = impossible.groupby(ident).transform("any") & (longueur >= SERIE_MIN)
    r3 = impossible | (mouille & serie_condamnee)

    # R4 : valeur hors bornes ; R5 : trop peu d'heures pour calculer les variables horaires
    r4 = d["dh"] > 24
    r5 = d["n_heures"].fillna(0) < HEURES_MIN

    out = pd.DataFrame({"capteur_sec_bloque": r1, "sec_sous_la_pluie": r2, "capteur_mouille_bloque": r3,
                        "hors_bornes": r4, "heures_manquantes": r5}).set_index(d["index"])
    return out.reindex(daily.index).fillna(False).astype(bool)


# Niveaux de nettoyage testés dans l'arbre de pensées : chaque niveau ajoute des règles au précédent.
NIVEAUX = {
    "aucun": [],
    "series": ["capteur_sec_bloque", "capteur_mouille_bloque", "hors_bornes", "heures_manquantes"],
    "strict": ["capteur_sec_bloque", "capteur_mouille_bloque", "hors_bornes", "heures_manquantes",
               "sec_sous_la_pluie"],
}


def masque(suspects: pd.DataFrame, niveau: str) -> pd.Series:
    """Vrai = jour retiré de l'entraînement au niveau demandé."""
    regles = NIVEAUX[niveau]
    if not regles:
        return pd.Series(False, index=suspects.index)
    return suspects[regles].any(axis=1)


# ---------------------------------------------------------------------------------------------
# Garder plutôt que jeter : trois façons de traiter un jour suspect, comparées dans l'arbre.
#   retirer    : poids 0 (nettoyage classique) ;
#   ponderer   : poids réduit selon la force de la preuve de panne (la météo du jour reste juste,
#                seule l'étiquette est douteuse : on lui fait moins confiance sans la perdre) ;
#   corriger   : on remplace l'étiquette par celle d'un modèle appris sur les jours fiables
#                (pseudo-étiquetage), avec un poids réduit. Fait dans le pli d'entraînement seulement.
# Les poids sont des constantes choisies à la main, pas appris.

CONFIANCE = {                      # poids d'un jour signalé par la règle, en mode « ponderer »
    "capteur_sec_bloque": 0.1,     # série longue et pluie dedans : panne quasi certaine
    "capteur_mouille_bloque": 0.1,
    "hors_bornes": 0.0,
    "sec_sous_la_pluie": 0.4,      # jour isolé : panne probable, mais un capteur peut sécher vite
    "heures_manquantes": 0.7,      # l'étiquette est bonne, ce sont les variables horaires qui manquent
}
POIDS_PSEUDO = 0.5                 # poids d'une étiquette corrigée en mode « corriger »
REGLES_ETIQUETTE = ["capteur_sec_bloque", "capteur_mouille_bloque", "hors_bornes", "sec_sous_la_pluie"]


def poids(suspects: pd.DataFrame, mode: str) -> pd.Series:
    """Poids d'apprentissage de chaque jour (1 = fiable)."""
    w = pd.Series(1.0, index=suspects.index)
    if mode == "aucun":
        return w
    if mode == "retirer":
        return w.where(~masque(suspects, "strict"), 0.0)
    if mode in ("ponderer", "corriger"):
        for regle, c in CONFIANCE.items():
            if mode == "corriger" and regle in REGLES_ETIQUETTE:
                c = POIDS_PSEUDO          # l'étiquette sera remplacée, on lui redonne du poids
            w = w.where(~suspects[regle], np.minimum(w, c))
        return w
    raise ValueError(f"mode de nettoyage inconnu : {mode}")


def a_corriger(suspects: pd.DataFrame) -> pd.Series:
    """Jours dont l'étiquette est jugée fausse (à remplacer en mode « corriger »)."""
    return suspects[REGLES_ETIQUETTE].any(axis=1)
