"""Zaštita endpointa koji upisuju podatke: API ključ u zaglavlju X-API-Key.

- Ključ NIJE u kodu. Čita se iz promjenljive okruženja VOZNI_PARK_API_KLJUC
  ("tajne van koda", 6. nedjelja).
- secrets.compare_digest poredi ključeve u konstantnom vremenu, pa napadač
  ne može po brzini odgovora da pogađa ključ slovo po slovo.
"""

import os
import secrets
from typing import Annotated

from fastapi import Header, HTTPException, status


def provjeri_api_kljuc(x_api_key: Annotated[str | None, Header()] = None) -> None:
    ocekivani = os.environ.get("VOZNI_PARK_API_KLJUC")
    if not ocekivani:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "API ključ nije podešen na serveru"
        )
    if x_api_key is None or not secrets.compare_digest(x_api_key, ocekivani):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Neispravan ili nedostaje API ključ")
