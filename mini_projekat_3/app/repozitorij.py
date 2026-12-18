"""Čuvanje podataka iza Protocol-a (princip D, kao u mini projektu 1).

API zavisi od RepozitorijVoznogParka, a ne od konkretne baze. Danas je to
memorija, a u završnom projektu baza podataka, bez izmjene endpointa.
"""

from typing import Protocol

from app.modeli import NoviServis, NovoVozilo, Servis, Vozilo


class RepozitorijVoznogParka(Protocol):
    def dodaj_vozilo(self, novo: NovoVozilo) -> Vozilo: ...
    def nadji_vozilo(self, vozilo_id: int) -> Vozilo | None: ...
    def dodaj_servis(self, vozilo_id: int, novi: NoviServis) -> Servis: ...
    def servisi_vozila(self, vozilo_id: int) -> list[Servis]: ...


class MemorijskiRepozitorij:
    def __init__(self) -> None:
        self._vozila: dict[int, Vozilo] = {}
        self._servisi: list[Servis] = []

    def dodaj_vozilo(self, novo: NovoVozilo) -> Vozilo:
        vozilo = Vozilo(id=len(self._vozila) + 1, **novo.model_dump())
        self._vozila[vozilo.id] = vozilo
        return vozilo

    def nadji_vozilo(self, vozilo_id: int) -> Vozilo | None:
        return self._vozila.get(vozilo_id)

    def dodaj_servis(self, vozilo_id: int, novi: NoviServis) -> Servis:
        servis = Servis(id=len(self._servisi) + 1, vozilo_id=vozilo_id, **novi.model_dump())
        self._servisi.append(servis)
        vozilo = self._vozila[vozilo_id]
        if servis.kilometraza > vozilo.kilometraza:  # servis pomjera kilometražu naprijed
            self._vozila[vozilo_id] = vozilo.model_copy(update={"kilometraza": servis.kilometraza})
        return servis

    def servisi_vozila(self, vozilo_id: int) -> list[Servis]:
        return [s for s in self._servisi if s.vozilo_id == vozilo_id]
