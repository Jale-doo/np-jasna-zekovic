"""Vozni park API - prvi dio završnog projekta.

Endpointi:
  GET  /health                    - da li servis radi
  POST /vozila                    - novo vozilo (traži API ključ)
  GET  /vozila/{id}               - pregled vozila
  POST /vozila/{id}/servisi       - upis servisa (traži API ključ)
  GET  /vozila/{id}/izvjestaj     - troškovi i da li je potreban servis

Pokretanje:  uvicorn app.main:app --reload
Dokumentacija: http://127.0.0.1:8000/docs
"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status

from app.bezbjednost import provjeri_api_kljuc
from app.modeli import Izvjestaj, NoviServis, NovoVozilo, Servis, Vozilo
from app.obracun import napravi_izvjestaj
from app.repozitorij import MemorijskiRepozitorij, RepozitorijVoznogParka

app = FastAPI(title="Vozni park API")
ZASTICENO = [Depends(provjeri_api_kljuc)]


@lru_cache(maxsize=1)  # Singleton iz 3. nedjelje: cijela aplikacija dijeli jedan repozitorij
def daj_repozitorij() -> RepozitorijVoznogParka:
    return MemorijskiRepozitorij()


Repo = Annotated[RepozitorijVoznogParka, Depends(daj_repozitorij)]


def nadji_ili_404(repo: RepozitorijVoznogParka, vozilo_id: int) -> Vozilo:
    vozilo = repo.nadji_vozilo(vozilo_id)
    if vozilo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Vozilo {vozilo_id} ne postoji")
    return vozilo


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/vozila", status_code=status.HTTP_201_CREATED, dependencies=ZASTICENO)
def novo_vozilo(novo: NovoVozilo, repo: Repo) -> Vozilo:
    return repo.dodaj_vozilo(novo)


@app.get("/vozila/{vozilo_id}")
def vozilo(vozilo_id: int, repo: Repo) -> Vozilo:
    return nadji_ili_404(repo, vozilo_id)


@app.post(
    "/vozila/{vozilo_id}/servisi", status_code=status.HTTP_201_CREATED, dependencies=ZASTICENO
)
def novi_servis(vozilo_id: int, novi: NoviServis, repo: Repo) -> Servis:
    nadji_ili_404(repo, vozilo_id)
    prethodni = repo.servisi_vozila(vozilo_id)
    if prethodni and novi.kilometraza < max(s.kilometraza for s in prethodni):
        raise HTTPException(
            422,  # neobradiv sadržaj, isti kod koji vraća i Pydantic
            "Kilometraža servisa je manja od kilometraže prethodnog servisa",
        )
    return repo.dodaj_servis(vozilo_id, novi)


@app.get("/vozila/{vozilo_id}/izvjestaj")
def izvjestaj(vozilo_id: int, repo: Repo) -> Izvjestaj:
    vozilo = nadji_ili_404(repo, vozilo_id)
    return napravi_izvjestaj(vozilo, repo.servisi_vozila(vozilo_id))
