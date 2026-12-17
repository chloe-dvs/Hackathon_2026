"""Source SYNOP OMM (src/external/synop.py) : lecture brute, poste le plus proche, NaN tolérés."""

import gzip
import json

import numpy as np
import pandas as pd

from src.external.synop import COLONNES, variables_synop


def _daily():
    return pd.DataFrame({"station_id": [1, 1, 2], "latitude": [44.0, 44.0, 16.0],
                         "longitude": [4.0, 4.0, -61.0],
                         "date": pd.to_datetime(["2015-03-01", "2015-03-02", "2015-03-01"])})


def _ecrire(dossier):
    s = dossier / "synop"
    s.mkdir()
    geo = {"features": [{"properties": {"Id": "07001"}, "geometry": {"coordinates": [4.1, 44.1]}}]}
    (s / "postes_synop.geojson").write_text(json.dumps(geo))
    lignes = ["geo_id_wmo;validity_time;n;nbas;ww;vv",
              "07001;2015-03-01T00:00:00Z;100;8;45;200",
              "07001;2015-03-01T03:00:00Z;50;4;0;20000",
              "07001;2015-03-01T12:00:00Z;0;0;0;30000"]
    with gzip.open(s / "synop_2015.csv.gz", "wt") as f:
        f.write("\n".join(lignes) + "\n")


def test_sans_source_renvoie_des_nan():
    d = _daily()
    v = variables_synop(d, None)
    assert v.index.equals(d.index) and list(v.columns) == COLONNES and v.isna().all().all()


def test_poste_proche_et_outremer_nan(tmp_path):
    _ecrire(tmp_path)
    d = _daily()
    v = variables_synop(d, str(tmp_path))
    assert np.isclose(v.loc[0, "sy_n_nuit"], 75.0)            # nuit : 00 et 03 h
    assert np.isclose(v.loc[0, "sy_brouillard_nuit"], 0.5)    # ww 45 à 00 h
    assert np.isclose(v.loc[0, "sy_vv_min_log"], np.log10(200))
    assert v.loc[1].isna().all()                              # jour sans observation
    assert v.loc[2].isna().all()                              # outre-mer : aucun poste à moins de 150 km
