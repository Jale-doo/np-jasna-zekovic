"""Pydantic modeli: oblik i pravila podataka koji ulaze u API i izlaze iz njega.

Field(ge=0, le=2_000_000) znači "veće ili jednako 0, manje ili jednako 2 miliona".
Ako klijent pošalje nešto van granica, FastAPI sam vrati grešku 422 i naš kod
se uopšte ne izvrši. To je prva odbrana od neispravnog unosa.
"""

from datetime import date

from pydantic import BaseModel, Field, field_validator


class NovoVozilo(BaseModel):
    # velika slova, cifre, razmak i crtica, npr. "PG AB123" ili "PG-AB-123"
    registracija: str = Field(pattern=r"^[A-Z0-9][A-Z0-9 -]{1,11}$")
    marka: str = Field(min_length=1, max_length=50, pattern=r"\S")
    godiste: int = Field(ge=1980)
    kilometraza: int = Field(ge=0, le=2_000_000)

    @field_validator("godiste")
    @classmethod
    def nije_iz_buducnosti(cls, godiste: int) -> int:
        if godiste > date.today().year:
            raise ValueError("Godište ne može biti u budućnosti")
        return godiste


class Vozilo(NovoVozilo):
    id: int


class NoviServis(BaseModel):
    datum: date
    kilometraza: int = Field(ge=0, le=2_000_000)
    trosak: float = Field(gt=0, le=100_000)
    opis: str = Field(min_length=1, max_length=200, pattern=r"\S")

    @field_validator("datum")
    @classmethod
    def nije_u_buducnosti(cls, datum: date) -> date:
        if datum > date.today():
            raise ValueError("Datum servisa ne može biti u budućnosti")
        return datum


class Servis(NoviServis):
    id: int
    vozilo_id: int


class Izvjestaj(BaseModel):
    vozilo_id: int
    broj_servisa: int
    ukupni_trosak: float
    km_od_posljednjeg_servisa: int
    potreban_servis: bool
