"""Testovi API-ja: ispravni zahtjevi, neispravni unosi, granice i zaštita."""

from datetime import date, timedelta
from typing import Any

import pytest
from app.modeli import Servis, Vozilo
from app.obracun import napravi_izvjestaj
from fastapi.testclient import TestClient

VOZILO = {
    "registracija": "PG AB123",
    "marka": "Škoda Octavia",
    "godiste": 2019,
    "kilometraza": 80_000,
}
SERVIS = {"datum": "2026-03-10", "kilometraza": 82_000, "trosak": 150.0, "opis": "Mali servis"}


@pytest.fixture
def zaglavlja(api_kljuc: str) -> dict[str, str]:
    return {"X-API-Key": api_kljuc}


@pytest.fixture
def vozilo_id(klijent: TestClient, zaglavlja: dict[str, str]) -> int:
    """Fixture koji koristi druge fixture-e: unaprijed upisano vozilo."""
    return int(klijent.post("/vozila", json=VOZILO, headers=zaglavlja).json()["id"])


# --- Osnovno ------------------------------------------------------------------


def test_health(klijent: TestClient) -> None:
    odgovor = klijent.get("/health")

    assert odgovor.status_code == 200
    assert odgovor.json() == {"status": "ok"}


def test_novo_vozilo_pa_pregled(klijent: TestClient, zaglavlja: dict[str, str]) -> None:
    napravljeno = klijent.post("/vozila", json=VOZILO, headers=zaglavlja)

    assert napravljeno.status_code == 201
    assert napravljeno.json() == {"id": 1, **VOZILO}
    assert klijent.get("/vozila/1").json() == napravljeno.json()


def test_nepostojece_vozilo_daje_404(klijent: TestClient) -> None:
    assert klijent.get("/vozila/999").status_code == 404
    assert klijent.get("/vozila/999/izvjestaj").status_code == 404


# --- Granični slučajevi i neispravni unosi za vozilo --------------------------


@pytest.mark.parametrize(
    "izmjena",
    [{"godiste": 1980}, {"godiste": date.today().year}, {"kilometraza": 0}, {"registracija": "AB"}],
)
def test_granicne_vrijednosti_vozila_prolaze(
    klijent: TestClient, zaglavlja: dict[str, str], izmjena: dict[str, Any]
) -> None:
    odgovor = klijent.post("/vozila", json={**VOZILO, **izmjena}, headers=zaglavlja)

    assert odgovor.status_code == 201


@pytest.mark.parametrize(
    "izmjena",
    [
        {"godiste": 1979},  # odmah ispod granice
        {"godiste": date.today().year + 1},  # budućnost
        {"kilometraza": -1},
        {"kilometraza": 2_000_001},
        {"registracija": "pg ab123"},  # mala slova
        {"registracija": ""},
        {"registracija": "PG AB123; DROP TABLE"},  # nedozvoljeni znakovi
        {"marka": "   "},
        {"godiste": "dvije hiljade"},  # pogrešan tip
    ],
)
def test_neispravno_vozilo_daje_422(
    klijent: TestClient, zaglavlja: dict[str, str], izmjena: dict[str, Any]
) -> None:
    odgovor = klijent.post("/vozila", json={**VOZILO, **izmjena}, headers=zaglavlja)

    assert odgovor.status_code == 422


def test_vozilo_bez_obaveznog_polja_daje_422(
    klijent: TestClient, zaglavlja: dict[str, str]
) -> None:
    bez_marke = {k: v for k, v in VOZILO.items() if k != "marka"}

    assert klijent.post("/vozila", json=bez_marke, headers=zaglavlja).status_code == 422


# --- Servisi i izvještaj ------------------------------------------------------


def test_servis_azurira_kilometrazu_i_izvjestaj(
    klijent: TestClient, zaglavlja: dict[str, str], vozilo_id: int
) -> None:
    odgovor = klijent.post(f"/vozila/{vozilo_id}/servisi", json=SERVIS, headers=zaglavlja)

    assert odgovor.status_code == 201
    assert klijent.get(f"/vozila/{vozilo_id}").json()["kilometraza"] == 82_000
    assert klijent.get(f"/vozila/{vozilo_id}/izvjestaj").json() == {
        "vozilo_id": vozilo_id,
        "broj_servisa": 1,
        "ukupni_trosak": 150.0,
        "km_od_posljednjeg_servisa": 0,
        "potreban_servis": False,
    }


def test_servis_za_nepostojece_vozilo_daje_404(
    klijent: TestClient, zaglavlja: dict[str, str]
) -> None:
    assert klijent.post("/vozila/999/servisi", json=SERVIS, headers=zaglavlja).status_code == 404


def test_servis_sa_manjom_kilometrazom_od_prethodnog_daje_422(
    klijent: TestClient, zaglavlja: dict[str, str], vozilo_id: int
) -> None:
    klijent.post(f"/vozila/{vozilo_id}/servisi", json=SERVIS, headers=zaglavlja)
    stariji = {**SERVIS, "kilometraza": 81_000}

    odgovor = klijent.post(f"/vozila/{vozilo_id}/servisi", json=stariji, headers=zaglavlja)

    assert odgovor.status_code == 422


@pytest.mark.parametrize(
    "izmjena",
    [
        {"datum": str(date.today() + timedelta(days=1))},
        {"trosak": 0},
        {"trosak": 100_001},
        {"opis": ""},
        {"datum": "10.03.2026"},  # pogrešan format datuma
    ],
)
def test_neispravan_servis_daje_422(
    klijent: TestClient, zaglavlja: dict[str, str], vozilo_id: int, izmjena: dict[str, Any]
) -> None:
    odgovor = klijent.post(
        f"/vozila/{vozilo_id}/servisi", json={**SERVIS, **izmjena}, headers=zaglavlja
    )

    assert odgovor.status_code == 422


@pytest.mark.parametrize(("predjeno", "potreban"), [(14_999, False), (15_000, True)])
def test_potreban_servis_na_granici_od_15000_km(predjeno: int, potreban: bool) -> None:
    vozilo = Vozilo(id=1, registracija="PG AB123", marka="Fiat", godiste=2015, kilometraza=50_000)
    servis = Servis(
        id=1,
        vozilo_id=1,
        datum=date(2025, 1, 1),
        kilometraza=50_000 - predjeno,
        trosak=100,
        opis="Servis",
    )

    assert napravi_izvjestaj(vozilo, [servis]).potreban_servis is potreban


# --- Bezbjednost --------------------------------------------------------------


@pytest.mark.parametrize("pogresna_zaglavlja", [{}, {"X-API-Key": "pogresan"}])
def test_upis_bez_ispravnog_kljuca_daje_401(
    klijent: TestClient, api_kljuc: str, pogresna_zaglavlja: dict[str, str]
) -> None:
    assert klijent.post("/vozila", json=VOZILO, headers=pogresna_zaglavlja).status_code == 401
    assert (
        klijent.post("/vozila/1/servisi", json=SERVIS, headers=pogresna_zaglavlja).status_code
        == 401
    )


def test_bez_podesenog_kljuca_na_serveru_daje_503(
    klijent: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("VOZNI_PARK_API_KLJUC", raising=False)

    odgovor = klijent.post("/vozila", json=VOZILO, headers={"X-API-Key": "bilo-sta"})

    assert odgovor.status_code == 503
