"""Generisanje sintetičkih očitavanja sa vozila (FleetGuard).

Pošto nemamo pravi vozni park, pravimo realističan skup: svako očitavanje
ima vozilo, kilometražu, temperaturu motora i napon akumulatora.
Isti seed uvijek daje iste podatke, pa su mjerenja ponovljiva.
"""

from pathlib import Path

import numpy as np
import pandas as pd

KOLONE = ["vozilo_id", "kilometraza", "temp_motora", "napon_akumulatora"]


def generisi(n: int, n_vozila: int = 500, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    vozilo_id = rng.integers(1, n_vozila + 1, size=n)
    pocetna_km = rng.integers(5_000, 300_000, size=n_vozila + 1)
    return pd.DataFrame(
        {
            "vozilo_id": vozilo_id,
            "kilometraza": pocetna_km[vozilo_id] + rng.uniform(0, 20_000, size=n),
            "temp_motora": rng.normal(90, 8, size=n),
            "napon_akumulatora": rng.normal(12.6, 0.4, size=n),
        }
    )


def sacuvaj_fajlove(
    folder: Path, broj_fajlova: int, redova_po_fajlu: int, n_vozila: int = 500
) -> list[Path]:
    """Upisuje više Parquet fajlova, kao da svaki stiže iz drugog dana ili izvora."""
    folder.mkdir(parents=True, exist_ok=True)
    putanje = []
    for i in range(broj_fajlova):
        putanja = folder / f"ocitavanja_{i:02d}.parquet"
        generisi(redova_po_fajlu, n_vozila, seed=i).to_parquet(putanja, index=False)
        putanje.append(putanja)
    return putanje
