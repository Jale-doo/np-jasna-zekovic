"""Statistika po vozilu iz očitavanja: tri implementacije istog izračuna.

Za svako vozilo računamo:
  broj_ocitavanja, predjeno_km (najveća - najmanja kilometraža),
  prosjecna_temp, max_temp, broj_pregrijavanja (temp > 105 °C),
  min_napon, broj_slab_akumulator (napon < 11.8 V)

1. statistika_spora   - Python petlja red po red (polazna, spora verzija)
2. statistika_numpy   - vektorizovano u NumPy-ju (isti rezultat, mnogo brže)
3. statistika_dask    - Dask nad više Parquet fajlova (za skupove veće od memorije)
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PRAG_PREGRIJAVANJE = 105.0
PRAG_SLAB_AKUMULATOR = 11.8
REZULTAT_KOLONE = [
    "broj_ocitavanja",
    "predjeno_km",
    "prosjecna_temp",
    "max_temp",
    "broj_pregrijavanja",
    "min_napon",
    "broj_slab_akumulator",
]


def statistika_spora(df: pd.DataFrame) -> pd.DataFrame:
    """Polazna verzija: prolazi kroz svako očitavanje u Python petlji."""
    s: dict[int, dict[str, float]] = {}
    for red in df.itertuples(index=False):
        v = s.get(red.vozilo_id)
        if v is None:
            v = s[red.vozilo_id] = {
                "n": 0, "km_min": float("inf"), "km_max": float("-inf"),
                "temp_sum": 0.0, "temp_max": float("-inf"), "pregr": 0,
                "napon_min": float("inf"), "slab": 0,
            }  # fmt: skip
        v["n"] += 1
        v["km_min"] = min(v["km_min"], red.kilometraza)
        v["km_max"] = max(v["km_max"], red.kilometraza)
        v["temp_sum"] += red.temp_motora
        v["temp_max"] = max(v["temp_max"], red.temp_motora)
        if red.temp_motora > PRAG_PREGRIJAVANJE:
            v["pregr"] += 1
        v["napon_min"] = min(v["napon_min"], red.napon_akumulatora)
        if red.napon_akumulatora < PRAG_SLAB_AKUMULATOR:
            v["slab"] += 1

    redovi = {
        vid: [
            v["n"],
            v["km_max"] - v["km_min"],
            v["temp_sum"] / v["n"],
            v["temp_max"],
            v["pregr"],
            v["napon_min"],
            v["slab"],
        ]  # fmt: skip
        for vid, v in s.items()
    }
    return _kao_tabela(pd.DataFrame.from_dict(redovi, orient="index", columns=REZULTAT_KOLONE))


def statistika_numpy(df: pd.DataFrame) -> pd.DataFrame:
    """Ubrzana verzija: sortiramo po vozilu, pa jednom operacijom računamo po grupama.

    np.<operacija>.reduceat(niz, pocetci) primijeni operaciju na svaki
    uzastopni dio niza koji počinje na zadatim indeksima, odnosno na svako vozilo.
    """
    vid = df["vozilo_id"].to_numpy()
    redoslijed = np.argsort(vid, kind="stable")
    vid = vid[redoslijed]
    km = df["kilometraza"].to_numpy()[redoslijed]
    temp = df["temp_motora"].to_numpy()[redoslijed]
    napon = df["napon_akumulatora"].to_numpy()[redoslijed]

    vozila, pocetci, broj = np.unique(vid, return_index=True, return_counts=True)
    rezultat = pd.DataFrame(
        {
            "broj_ocitavanja": broj,
            "predjeno_km": np.maximum.reduceat(km, pocetci) - np.minimum.reduceat(km, pocetci),
            "prosjecna_temp": np.add.reduceat(temp, pocetci) / broj,
            "max_temp": np.maximum.reduceat(temp, pocetci),
            "broj_pregrijavanja": np.add.reduceat(
                temp > PRAG_PREGRIJAVANJE, pocetci, dtype=np.int64
            ),
            "min_napon": np.minimum.reduceat(napon, pocetci),
            "broj_slab_akumulator": np.add.reduceat(
                napon < PRAG_SLAB_AKUMULATOR, pocetci, dtype=np.int64
            ),
        },
        index=vozila,
    )
    return _kao_tabela(rezultat)


def statistika_dask(putanje: Sequence[Path], client: Any = None) -> pd.DataFrame:
    """Isti izračun nad više Parquet fajlova. Dask dijeli posao na radnike.

    Izračun je "lijen": ništa se ne izvršava do poziva .compute().
    """
    import dask.dataframe as dd

    ddf = dd.read_parquet([str(p) for p in putanje])
    ddf = ddf.assign(
        pregr=(ddf["temp_motora"] > PRAG_PREGRIJAVANJE).astype("int64"),
        slab=(ddf["napon_akumulatora"] < PRAG_SLAB_AKUMULATOR).astype("int64"),
    )
    agregat = ddf.groupby("vozilo_id").agg(
        n=("temp_motora", "count"),
        km_min=("kilometraza", "min"),
        km_max=("kilometraza", "max"),
        temp_sum=("temp_motora", "sum"),
        temp_max=("temp_motora", "max"),
        pregr=("pregr", "sum"),
        napon_min=("napon_akumulatora", "min"),
        slab=("slab", "sum"),
    )
    a = client.compute(agregat).result() if client is not None else agregat.compute()
    rezultat = pd.DataFrame(
        {
            "broj_ocitavanja": a["n"],
            "predjeno_km": a["km_max"] - a["km_min"],
            "prosjecna_temp": a["temp_sum"] / a["n"],
            "max_temp": a["temp_max"],
            "broj_pregrijavanja": a["pregr"],
            "min_napon": a["napon_min"],
            "broj_slab_akumulator": a["slab"],
        }
    )
    return _kao_tabela(rezultat)


def isti_rezultat(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    """Provjera "uz isti rezultat": iste vrijednosti, uz toleranciju za zaokruživanje float-a."""
    if list(a.index) != list(b.index) or list(a.columns) != list(b.columns):
        return False
    return bool(np.allclose(a.to_numpy(float), b.to_numpy(float), rtol=1e-9, atol=1e-9))


def _kao_tabela(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_index()
    df.index = df.index.astype("int64")
    df.index.name = "vozilo_id"
    for k in ("broj_ocitavanja", "broj_pregrijavanja", "broj_slab_akumulator"):
        df[k] = df[k].astype("int64")
    return df[REZULTAT_KOLONE]
