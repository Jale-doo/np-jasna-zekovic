# Mini projekat 3 - Vozni park API

API za evidenciju vozila i servisa, napravljen u FastAPI-ju. Ovo je prvi dio mog završnog
projekta (evidencija voznog parka sa predviđanjem održavanja). Pravilo "servis na svakih
15.000 km" je za sada jednostavno, a u završnom projektu ga zamjenjuje ML model.

## Endpointi

| Metoda | Putanja | Šta radi | API ključ |
|---|---|---|---|
| GET | `/health` | provjera da li servis radi | ne |
| POST | `/vozila` | upis novog vozila | da |
| GET | `/vozila/{id}` | pregled vozila | ne |
| POST | `/vozila/{id}/servisi` | upis servisa (pomjera kilometražu vozila) | da |
| GET | `/vozila/{id}/izvjestaj` | broj servisa, ukupni trošak, da li je potreban servis | ne |

## Pokretanje

```
cd mini_projekat_3
pip install -r requirements.txt
$env:VOZNI_PARK_API_KLJUC = "neka-tajna"
uvicorn app.main:app --reload
```

Zatim otvoriti http://127.0.0.1:8000/docs, gdje se svi endpointi mogu isprobati. Za upis treba
kliknuti na endpoint, pa "Try it out" i u polje `x-api-key` upisati isti ključ.

Testovi: `pytest`

## Testovi

30 testova u `tests/test_api.py`:
- ispravni zahtjevi: upis i pregled vozila, servis, izvještaj
- granični slučajevi: godište 1980 i tekuća godina, kilometraža 0, potreban servis tačno na 15.000 km
  (14.999 ne, 15.000 da)
- neispravni unosi (422): godište 1979 i u budućnosti, negativna kilometraža, mala slova i čudni znakovi
  u registraciji, prazna marka, pogrešan tip, polje koje nedostaje, servis u budućnosti, trošak 0,
  pogrešan format datuma, kilometraža manja od prethodnog servisa
- nepostojeće vozilo (404)
- bezbjednost: upis bez ključa ili sa pogrešnim ključem (401), server bez podešenog ključa (503)

U `tests/conftest.py` su fixture-i: `klijent` daje svakom testu novu, praznu aplikaciju
(preko `dependency_overrides`), a `api_kljuc` postavlja ključ samo za vrijeme testa.

Da bih provjerila da testovi stvarno nešto dokazuju, namjerno sam pokvarila kod na tri mjesta
(granica servisa `>=` u `>`, minimalno godište 1980 u 1970, uklonjena provjera ključa). Svaki put je
pao tačno onaj test koji treba.

## Bezbjednosni pregled

- **bandit** (`bandit -r app`): nema nalaza.
  Kada se pokrene i nad `tests`, prijavi 20 puta B101 (upotreba `assert`). To nije problem jer
  pytest radi preko `assert`, a upozorenje važi za produkcijski kod (Python sa `-O` preskače
  `assert`). Zato CI skenira samo `app`.
- **pip-audit** (`pip-audit -r requirements.txt`): nema poznatih ranjivosti.

Oba alata se pokreću u GitHub Actions pri svakom pushu.

## Rizici i mjere

| Rizik | Mjera |
|---|---|
| Neispravan ili zlonamjeran unos (npr. `"PG AB123; DROP TABLE"`, ogromni brojevi i tekstovi) | Pydantic provjerava tip, granice, dužinu i dozvoljene znakove prije nego što kod uopšte dobije podatke. Neispravno odbija sa 422. |
| Neovlašćen upis ili izmjena podataka | Upis vozila i servisa traži API ključ u zaglavlju `X-API-Key`. Poređenje ide preko `secrets.compare_digest`, da se ključ ne može pogađati po brzini odgovora. |
| Tajna (API ključ) u repozitorijumu | Ključ se čita iz promjenljive okruženja `VOZNI_PARK_API_KLJUC` i nigdje nije upisan u kod. Ako nije podešen, upis je odbijen (503) umjesto da radi bez zaštite. |
| Ranjive biblioteke | pip-audit u CI-u pri svakom pushu. Ako se pojavi ranjivost, CI pada. |
| Previše zahtjeva (preopterećenje) | Za sada nije riješeno. U završnom projektu: ograničenje broja zahtjeva (rate limiting). |

## Rad sa AI

### Upit 1 - izrada

> **Uloga:** iskusni Python programer koji poznaje FastAPI, pytest i bezbjednost web aplikacija.
>
> **Zadatak (mini projekat 3, tekst sa slajda):**
> - Koristiti API iz nedjelje 5 ili kreirati novi sa dva endpointa
> - Napisati najmanje osam pytest testova (uključujući neispravne unose i granične slučajeve)
> - Dodati GitHub Actions workflow: ruff, mypy, pytest
> - Pokrenuti bandit i pip-audit, ispraviti ili obrazložiti nalaze
> - U README-u opisati najmanje tri rizika i mjere njihovog smanjenja
>
> **Konkretno:** novi API za vozni park, jer je to tema mog završnog projekta.
> 1. Vozilo (registracija, marka, godište, kilometraža) i servis (datum, kilometraža, trošak, opis),
>    sa provjerom granica za svako polje.
> 2. Endpointi za upis i pregled vozila, upis servisa i izvještaj (ukupni trošak, da li je potreban
>    servis, za sada pravilom od 15.000 km).
> 3. Upis zaštićen API ključem koji se čita iz promjenljive okruženja.
> 4. Čuvanje podataka iza Protocol-a, da se kasnije može zamijeniti bazom.
> 5. Testovi sa fixture-ima i parametrize, a svaki test dobija svoj prazan repozitorij.
>
> **Ograničenja:** type hints, kod prolazi ruff i mypy, bez stvari koje zadatak ne traži.
> Objasni šta radi svaki dio, jer mi je u subotu kolokvijum.

### Upit 2 - testovi (slajd 9, 6. nedjelja)

> Napisati pytest testove za priloženu funkciju. Obuhvatiti:
> 1. Uobičajene ulaze.
> 2. Granične slučajeve (prazan ulaz, None, negativne vrijednosti).
> 3. Neispravne ulaze koji treba da izazovu izuzetak.
> Ne koristiti zamjenske objekte osim ako je neophodno. Za svaki test navesti šta potvrđuje.

Upit sam koristila za provjeru napisanih testova. Pregled je potvrdio da su pokrivene sve tri
grupe: uobičajeni ulazi, vrijednosti tačno na granici (1980, tekuća godina, 15.000 km) i odmah iza
nje (1979, 14.999 km), i neispravni ulazi. Jedini zamjenski objekat je prazan repozitorij za svaki
test, i on je neophodan, jer bi bez njega testovi zavisili jedan od drugog.
Po savjetu sa istog slajda, testove sam provjerila namjernim kvarenjem koda (opisano gore).

### Ispravke i odluke
- ruff je javio pet predugačkih linija, sređene su sa `ruff format`.
- Za grešku "kilometraža manja od prethodnog servisa" koristim broj `422` umjesto konstante
  `HTTP_422_UNPROCESSABLE_CONTENT`, jer ta konstanta ne postoji u starijim verzijama FastAPI-ja.
- bandit nalaze u testovima (B101) sam obrazložila umjesto da ih utišam sa `# nosec`.
- Rate limiting nisam dodala, jer zadatak ne traži, ali je naveden kao rizik za završni projekat.
