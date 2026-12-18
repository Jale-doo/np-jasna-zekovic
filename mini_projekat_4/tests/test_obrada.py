"""Testovi: sve tri verzije moraju dati ISTI rezultat, i on mora biti tačan."""

from collections.abc import Callable
from pathlib import Path

import pandas as pd
import pytest
from ocitavanja.generator import KOLONE, generisi, sacuvaj_fajlove
from ocitavanja.obrada import (
    REZULTAT_KOLONE,
    isti_rezultat,
    statistika_dask,
    statistika_numpy,
    statistika_spora,
)

# Mali primjer koji se može provjeriti "olovkom": vozilo 7 ima tri očitavanja, vozilo 3 jedno.
MALI = pd.DataFrame(
    {
        "vozilo_id": [7, 3, 7, 7],
        "kilometraza": [1000.0, 50.0, 1200.0, 1100.0],
        "temp_motora": [90.0, 80.0, 110.0, 100.0],
        "napon_akumulatora": [12.5, 11.0, 12.7, 11.9],
    }
)
OCEKIVANO = pd.DataFrame(
    {
        "broj_ocitavanja": [1, 3],
        "predjeno_km": [0.0, 200.0],
        "prosjecna_temp": [80.0, 100.0],
        "max_temp": [80.0, 110.0],
        "broj_pregrijavanja": [0, 1],
        "min_napon": [11.0, 11.9],
        "broj_slab_akumulator": [1, 0],
    },
    index=pd.Index([3, 7], name="vozilo_id"),
)


def _dask_iz_dataframe(df: pd.DataFrame, folder: Path) -> pd.DataFrame:
    putanja = folder / "mali.parquet"
    df.to_parquet(putanja, index=False)
    return statistika_dask([putanja])


@pytest.fixture(params=["spora", "numpy", "dask"])
def verzija(
    request: pytest.FixtureRequest, tmp_path: Path
) -> Callable[[pd.DataFrame], pd.DataFrame]:
    """Isti test se pokreće tri puta, jednom za svaku verziju obrade."""
    if request.param == "spora":
        return statistika_spora
    if request.param == "numpy":
        return statistika_numpy
    return lambda df: _dask_iz_dataframe(df, tmp_path)


def test_mali_primjer_izracunat_rucno(verzija: Callable[[pd.DataFrame], pd.DataFrame]) -> None:
    assert isti_rezultat(verzija(MALI), OCEKIVANO)


def test_pragovi_su_strogi(verzija: Callable[[pd.DataFrame], pd.DataFrame]) -> None:
    """Tačno 105 °C nije pregrijavanje, a tačno 11.8 V nije slab akumulator."""
    df = pd.DataFrame(
        {
            "vozilo_id": [1, 1, 1],
            "kilometraza": [0.0, 1.0, 2.0],
            "temp_motora": [105.0, 105.01, 90.0],
            "napon_akumulatora": [11.8, 11.79, 12.0],
        }
    )
    rezultat = verzija(df)

    assert rezultat.loc[1, "broj_pregrijavanja"] == 1
    assert rezultat.loc[1, "broj_slab_akumulator"] == 1


def test_spora_i_numpy_isti_rezultat_na_vecem_skupu() -> None:
    df = generisi(50_000, n_vozila=200, seed=7)

    assert isti_rezultat(statistika_spora(df), statistika_numpy(df))


def test_dask_nad_vise_fajlova_isti_kao_numpy(tmp_path: Path) -> None:
    putanje = sacuvaj_fajlove(tmp_path, broj_fajlova=3, redova_po_fajlu=10_000, n_vozila=50)
    sve = pd.concat([pd.read_parquet(p) for p in putanje], ignore_index=True)

    assert isti_rezultat(statistika_dask(putanje), statistika_numpy(sve))


def test_generator_je_ponovljiv_i_ima_prave_kolone() -> None:
    a, b = generisi(1_000, seed=1), generisi(1_000, seed=1)

    assert list(a.columns) == KOLONE
    pd.testing.assert_frame_equal(a, b)
    assert a["vozilo_id"].between(1, 500).all()


def test_isti_rezultat_primijeti_razliku() -> None:
    izmijenjeno = OCEKIVANO.copy()
    izmijenjeno.loc[7, "max_temp"] = 111.0

    assert not isti_rezultat(OCEKIVANO, izmijenjeno)
    assert list(OCEKIVANO.columns) == REZULTAT_KOLONE
