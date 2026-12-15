"""Blocs physiques horaires (src/features/physique.py) : contrat, mémoire et formules."""

import numpy as np
import pandas as pd

from src.features.physique import (BLOCS_PHYSIQUES, W_MAX, _grandeurs, cart_horaire, hysteresis,
                                   reservoir)


def _horaire(n_jours=3, station=1, rr=0.0, u=80.0, t=12.0, i5=11.0, vt=7.2, rg=0.0):
    jours = pd.date_range("2020-05-01", periods=n_jours)
    h = pd.DataFrame({"station_id": station, "date": np.repeat(jours, 24), "heure": np.tile(np.arange(1, 25), n_jours)})
    h["datetime"] = h["date"] + pd.to_timedelta(h["heure"], unit="h")
    for col, v in {"rr": rr, "u": u, "t": t, "i5": i5, "vt": vt, "rg": rg}.items():
        h[col] = v
    return h


def _journalier(h):
    return h[["station_id", "date"]].drop_duplicates().reset_index(drop=True)


def test_blocs_respectent_le_contrat():
    h = _horaire()
    d = _journalier(h)
    for nom, bloc in BLOCS_PHYSIQUES.items():
        X = bloc(d, h)
        assert X.index.equals(d.index), nom
        assert len(X.columns) > 0 and X.notna().all().all(), nom
    assert BLOCS_PHYSIQUES["penman"](d, pd.DataFrame()).shape == (len(d), 0)


def test_reservoir_borne_et_remis_a_zero_apres_un_trou():
    debut = np.array([True, False, False, True, False])
    w = reservoir(debut, pluie=np.array([1.0, 0, 0, 0, 0]), rosee=np.zeros(5), evap=np.full(5, 0.1))
    assert w[0] == W_MAX                     # la pluie remplit au plus W_MAX
    assert np.isclose(w[1], W_MAX - 0.1)     # puis l'évaporation le vide
    assert w[3] == 0.0                       # nouveau segment : stock remis à zéro


def test_hysteresis_garde_l_etat_entre_les_seuils():
    debut = np.array([True, False, False, False, True])
    entre = np.array([True, False, False, False, False])
    sort = np.array([False, False, True, False, False])
    assert hysteresis(debut, entre, sort).tolist() == [1, 1, 0, 0, 0]


def test_cart_sec_si_air_sec_et_mouille_par_air_sature_et_calme():
    h = _horaire(n_jours=1)
    h.loc[:11, "u"], h.loc[12:, "u"] = 40.0, 100.0
    h["vt"] = 3.6                            # 1 m/s : air calme (catégorie 2)
    mouille, _ = cart_horaire(_grandeurs(h))
    assert mouille[:12].sum() == 0 and mouille[12:].sum() == 12


def test_penman_rosee_la_nuit_par_air_sature_et_ciel_clair():
    h = _horaire(n_jours=2, u=100.0, t=10.0, i5=7.0, vt=1.0)   # i5 < t : refroidissement radiatif
    X = BLOCS_PHYSIQUES["penman"](_journalier(h), h)
    assert (X["pm_rosee_mm"] > 0).all() and X["pm_dh"].iloc[1] == 24
    assert X["pm_w0"].iloc[0] == 0 and X["pm_w0"].iloc[1] > 0   # le stock passe d'un jour au suivant
