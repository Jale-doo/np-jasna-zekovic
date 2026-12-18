"""Korak 1: profilisanje spore verzije pomoću cProfile.

Pokretanje:  python profilisanje.py
Rezultat:    ispis na ekran i rezultati/profil.txt

cProfile bilježi svaki poziv funkcije: koliko puta je pozvana (ncalls),
koliko je vremena provela sama (tottime) i ukupno sa pozvanim funkcijama (cumtime).
"""

import cProfile
import io
import pstats
from pathlib import Path

from ocitavanja.generator import generisi
from ocitavanja.obrada import statistika_spora

REDOVA = 200_000


def main() -> None:
    df = generisi(REDOVA)
    profiler = cProfile.Profile()
    profiler.enable()
    statistika_spora(df)
    profiler.disable()

    izlaz = io.StringIO()
    pstats.Stats(profiler, stream=izlaz).sort_stats("tottime").print_stats(8)
    tekst = f"cProfile za statistika_spora, {REDOVA:,} očitavanja\n" + izlaz.getvalue()
    print(tekst)
    Path("rezultati").mkdir(exist_ok=True)
    Path("rezultati/profil.txt").write_text(tekst, encoding="utf-8")


if __name__ == "__main__":
    main()
