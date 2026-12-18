"""Korak 2 i 3: mjerenje ubrzanja (NumPy) i skaliranja (Dask).

Pokretanje:  python benchmark.py
Rezultat:    rezultati/rezultati.md (tabele) i rezultati/ubrzanje.png (grafik)

Svako mjerenje se ponavlja više puta i uzima se NAJBOLJE vrijeme
(timeit.repeat), jer na najbolje vrijeme najmanje utiču drugi procesi na računaru.
"""

import os
import shutil
import timeit
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # crta u fajl, bez otvaranja prozora
import matplotlib.pyplot as plt
import pandas as pd
from dask.distributed import Client, LocalCluster
from ocitavanja.generator import generisi, sacuvaj_fajlove
from ocitavanja.obrada import isti_rezultat, statistika_dask, statistika_numpy, statistika_spora

REDOVA = 1_000_000  # za poređenje spora / NumPy
BROJ_FAJLOVA = 20  # za Dask: 20 fajlova x 1.000.000 = 20 miliona očitavanja
RADNICI = [1, 2, 4]
FOLDER_PODATAKA = Path("podaci")
FOLDER_REZULTATA = Path("rezultati")


def najbolje_vrijeme(funkcija, ponavljanja: int) -> float:  # type: ignore[no-untyped-def]
    return min(timeit.repeat(funkcija, number=1, repeat=ponavljanja))


def ubrzanje_numpy() -> tuple[float, float]:
    df = generisi(REDOVA)
    assert isti_rezultat(statistika_spora(df), statistika_numpy(df)), "Rezultati se razlikuju!"
    t_spora = najbolje_vrijeme(lambda: statistika_spora(df), 3)
    t_numpy = najbolje_vrijeme(lambda: statistika_numpy(df), 5)
    return t_spora, t_numpy


def skaliranje_dask() -> tuple[float, dict[int, float]]:
    shutil.rmtree(FOLDER_PODATAKA, ignore_errors=True)
    putanje = sacuvaj_fajlove(FOLDER_PODATAKA, BROJ_FAJLOVA, REDOVA)

    def pandas_numpy() -> pd.DataFrame:
        sve = pd.concat([pd.read_parquet(p) for p in putanje], ignore_index=True)
        return statistika_numpy(sve)

    ocekivano = pandas_numpy()
    t_osnova = najbolje_vrijeme(pandas_numpy, 2)

    vremena = {}
    for n in RADNICI:
        with (
            LocalCluster(n_workers=n, threads_per_worker=1, processes=True) as klaster,
            Client(klaster) as client,
        ):
            assert isti_rezultat(statistika_dask(putanje, client), ocekivano)
            vremena[n] = najbolje_vrijeme(lambda: statistika_dask(putanje, client), 2)
    return t_osnova, vremena


def main() -> None:
    FOLDER_REZULTATA.mkdir(exist_ok=True)
    jezgra = os.cpu_count()
    print("Mjerim spora / NumPy ...")
    t_spora, t_numpy = ubrzanje_numpy()
    print("Mjerim Dask skaliranje ...")
    t_osnova, dask_vremena = skaliranje_dask()
    t1 = dask_vremena[1]

    linije = [
        f"Računar: {jezgra} jezgra. Najbolje od više mjerenja.",
        "",
        f"**Ubrzanje NumPy-jem** ({REDOVA:,} očitavanja, isti rezultat)",
        "",
        "| Verzija | Vrijeme (s) | Ubrzanje |",
        "|---|---|---|",
        f"| Python petlja (spora) | {t_spora:.3f} | 1x |",
        f"| NumPy | {t_numpy:.3f} | **{t_spora / t_numpy:.1f}x** |",
        "",
        f"**Skaliranje Daskom** ({BROJ_FAJLOVA} fajlova, {BROJ_FAJLOVA * REDOVA:,} očitavanja)",
        "",
        "| Varijanta | Vrijeme (s) | Ubrzanje u odnosu na 1 radnika |",
        "|---|---|---|",
        f"| pandas + NumPy, jedan proces | {t_osnova:.2f} | - |",
    ]
    linije += [
        f"| Dask, {n} radnik{'a' if n > 1 else ''} | {t:.2f} | {t1 / t:.2f}x |"
        for n, t in dask_vremena.items()
    ]
    tekst = "\n".join(linije) + "\n"
    (FOLDER_REZULTATA / "rezultati.md").write_text(tekst, encoding="utf-8")
    print(tekst)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    ax1.bar(["Python petlja", "NumPy"], [t_spora, t_numpy], color=["#c0504d", "#4f81bd"])
    ax1.set_ylabel("Vrijeme (s)")
    ax1.set_title(f"NumPy: {t_spora / t_numpy:.1f}x brže ({REDOVA:,} očitavanja)")
    ax2.plot(RADNICI, [t1 / dask_vremena[n] for n in RADNICI], "o-", label="Izmjereno")
    ax2.plot(RADNICI, RADNICI, "--", color="gray", label="Idealno (linearno)")
    ax2.axvline(jezgra or 1, color="#c0504d", linestyle=":", label=f"Broj jezgara ({jezgra})")
    ax2.set_xticks(RADNICI)
    ax2.set_xlabel("Broj Dask radnika")
    ax2.set_ylabel("Ubrzanje")
    ax2.set_title(f"Dask: {BROJ_FAJLOVA * REDOVA // 1_000_000} miliona očitavanja")
    ax2.legend()
    fig.tight_layout()
    fig.savefig(FOLDER_REZULTATA / "ubrzanje.png", dpi=120)
    print(f"Sačuvano: {FOLDER_REZULTATA}/rezultati.md i {FOLDER_REZULTATA}/ubrzanje.png")


if __name__ == "__main__":
    main()
