"""Fixtures: pripremljeni resursi koje pytest automatski daje testovima.

Test samo navede ime fixture-a kao parametar (npr. klijent) i dobije ga.
"""

from collections.abc import Iterator

import pytest
from app.main import app, daj_repozitorij
from app.repozitorij import MemorijskiRepozitorij
from fastapi.testclient import TestClient

KLJUC = "test-kljuc-123"


@pytest.fixture
def klijent() -> Iterator[TestClient]:
    """TestClient šalje HTTP zahtjeve aplikaciji bez pokretanja pravog servera.

    dependency_overrides zamjenjuje pravi repozitorij novim, praznim za
    svaki test, pa testovi ne zavise jedan od drugog.
    """
    repo = MemorijskiRepozitorij()
    app.dependency_overrides[daj_repozitorij] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()  # "čišćenje" poslije testa


@pytest.fixture
def api_kljuc(monkeypatch: pytest.MonkeyPatch) -> str:
    """Postavlja promjenljivu okruženja samo za vrijeme jednog testa."""
    monkeypatch.setenv("VOZNI_PARK_API_KLJUC", KLJUC)
    return KLJUC
