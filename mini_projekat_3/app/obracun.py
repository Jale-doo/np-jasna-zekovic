"""Poslovna logika izvještaja, odvojena od API-ja (princip S).

Funkcija ne zna ništa o HTTP-u, pa se testira direktno.
Pravilo "servis na svakih 15.000 km" je privremeno. U završnom projektu
ga zamjenjuje ML model koji procjenjuje potrebu za servisom.
"""

from app.modeli import Izvjestaj, Servis, Vozilo

INTERVAL_SERVISA_KM = 15_000


def napravi_izvjestaj(
    vozilo: Vozilo, servisi: list[Servis], interval_km: int = INTERVAL_SERVISA_KM
) -> Izvjestaj:
    posljednji_km = max((s.kilometraza for s in servisi), default=0)
    od_servisa = vozilo.kilometraza - posljednji_km
    return Izvjestaj(
        vozilo_id=vozilo.id,
        broj_servisa=len(servisi),
        ukupni_trosak=round(sum(s.trosak for s in servisi), 2),
        km_od_posljednjeg_servisa=od_servisa,
        potreban_servis=od_servisa >= interval_km,
    )
