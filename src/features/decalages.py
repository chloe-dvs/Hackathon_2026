"""Passé et futur proches en colonnes sur la ligne de `dh` (conseil du professeur, 17/12).

Pour chaque variable numérique du modèle journalier, on ajoute ses valeurs aux jours voisins de la
même station (t-1, t-2, t-3 et t+1 par défaut), alignées sur la ligne du jour à prédire : le gradient
boosting voit directement la veille, l'avant-veille, etc., au lieu de les reconstruire. Les variables
empilées (modèle horaire, réseau, transitions) sont décalées comme les autres : leur valeur de la
veille est une prédiction hors pli, comme celle du jour.

Décalage calendaire, par station : la valeur de t-k est celle de la date d - k de la même station,
NaN si ce jour manque (pas de glissement à travers un trou de série). Aucune donnée de la cible :
seules les colonnes d'entrée (et les variables empilées, calculées sans `dh` du jour prédit) sont
décalées. Rien n'est appris : la même transformation s'applique dans `fit` et dans `predict`.

Les colonnes constantes par station (coordonnées, régime) et le calendrier ne sont pas décalés.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

NON_DECALEES = ("latitude", "longitude", "altitude", "doy_sin", "doy_cos")
PREFIXES_NON_DECALES = ("regime",)


def colonnes_a_decaler(feats: pd.DataFrame) -> list[str]:
    return [c for c in feats.columns
            if c not in NON_DECALEES and not c.startswith(PREFIXES_NON_DECALES)]


def ajouter_decalages(feats: pd.DataFrame, station: pd.Series, date: pd.Series,
                      decalages: tuple[int, ...] = (1, 2, 3, -1)) -> pd.DataFrame:
    """feats + colonnes `<var>_m<k>` (passé, k > 0) et `<var>_p<k>` (futur, k < 0), même index."""
    cols = colonnes_a_decaler(feats)
    if not cols or not decalages:
        return feats
    jour = pd.to_datetime(pd.Series(np.asarray(date), index=feats.index)).dt.normalize()
    sta = pd.Series(np.asarray(station), index=feats.index)
    base = feats[cols].astype("float32")
    # Table (station, date) -> valeurs ; doublons éventuels moyennés.
    table = base.assign(_s=sta.to_numpy(), _d=jour.to_numpy()).groupby(["_s", "_d"]).mean()
    morceaux = [feats]
    for k in decalages:
        cle = pd.MultiIndex.from_arrays([sta.to_numpy(), (jour - pd.Timedelta(days=k)).to_numpy()])
        v = table.reindex(cle)
        suffixe = f"_m{k}" if k > 0 else f"_p{-k}"
        v.columns = [c + suffixe for c in cols]
        morceaux.append(v.set_axis(feats.index))
    return pd.concat(morceaux, axis=1)
