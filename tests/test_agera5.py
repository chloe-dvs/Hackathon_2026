"""Source AgERA5 (src/external/agera5.py) : lecture brute des zips du CDS, maille la plus proche, NaN tolérés."""

import io
import zipfile

import numpy as np
import pandas as pd
import pytest

from src.external.agera5 import variables_agera5

h5py = pytest.importorskip("h5py")


def _nc(valeur):
    b = io.BytesIO()
    with h5py.File(b, "w") as h:
        h["lat"] = np.array([44.1, 44.0])
        h["lon"] = np.array([4.0, 4.1])
        d = h.create_dataset("Cloud_Cover_Mean_24h", data=np.full((1, 2, 2), valeur, dtype="float32"))
        d.attrs["_FillValue"] = np.array([-9999.0], dtype="float32")
    return b.getvalue()


def _daily():
    return pd.DataFrame({"station_id": [1, 1, 2], "latitude": [44.0, 44.0, 16.0],
                         "longitude": [4.0, 4.0, -61.0],
                         "date": pd.to_datetime(["2015-03-01", "2015-03-02", "2015-03-01"])})


def test_sans_source_renvoie_un_bloc_vide():
    d = _daily()
    assert variables_agera5(d, None).shape == (3, 0)


def test_maille_proche_jour_manquant_et_outremer(tmp_path):
    dossier = tmp_path / "agera5" / "nebulosite"
    dossier.mkdir(parents=True)
    with zipfile.ZipFile(dossier / "2015.zip", "w") as z:
        z.writestr("Cloud-Cover_Mean-24h_C3S-glob-agric_AgERA5_20150301_final-v2.0.0.area-subset.nc", _nc(0.5))
        z.writestr("Cloud-Cover_Mean-24h_C3S-glob-agric_AgERA5_20150302_final-v2.0.0.area-subset.nc", _nc(-9999.0))
    v = variables_agera5(_daily(), str(tmp_path))
    assert list(v.columns) == ["ag_nebulosite"]
    assert np.isclose(v.loc[0, "ag_nebulosite"], 0.5)
    assert np.isnan(v.loc[1, "ag_nebulosite"])   # valeur de remplissage
    assert np.isnan(v.loc[2, "ag_nebulosite"])   # outre-mer : hors grille
