# Mini projekat 4 - optimizacija i skaliranje

Dio završnog projekta FleetGuard: obrada očitavanja sa vozila (kilometraža, temperatura motora,
napon akumulatora) u statistiku po vozilu. Za svako vozilo se računa broj očitavanja, pređeni
kilometri, prosječna i najveća temperatura, broj pregrijavanja (iznad 105 °C), najmanji napon i
broj očitavanja sa slabim akumulatorom (ispod 11,8 V).

Podaci su sintetički (`ocitavanja/generator.py`), jer nemam pristup pravom voznom parku.
Isti seed uvijek daje iste podatke, pa se mjerenja mogu ponoviti.

## Pokretanje

```
cd mini_projekat_4
pip install -r requirements.txt
python profilisanje.py     # korak 1: gdje je usko grlo
python benchmark.py        # koraci 2 i 3: tabela i grafik u folderu rezultati/
pytest                     # 10 testova
```

`benchmark.py` generiše oko 520 MB podataka u folder `podaci/` (nije u repozitorijumu) i traje
oko minut.

## 1. Profilisanje

Polazna verzija (`statistika_spora` u `ocitavanja/obrada.py`) prolazi kroz očitavanja u Python
petlji, red po red. cProfile za 200.000 očitavanja (`rezultati/profil.txt`):

| Šta | Broj poziva |
|---|---|
| ukupno poziva funkcija | 1.604.578 |
| pravljenje objekta za svaki red (`_make`) | 200.000 |
| `min` i `max` | po 400.000 |
| `dict.get` | 200.000 |

Usko grlo nije samo računanje, nego to što Python za **svaki red** pravi novi objekat i poziva
više funkcija. Sa milion očitavanja to je više od 8 miliona poziva.

## 2. Ubrzanje NumPy-jem

`statistika_numpy` sortira očitavanja po vozilu i računa sve odjednom nad cijelim nizom
(`np.maximum.reduceat`, `np.add.reduceat`...), bez Python petlje (vektorizacija).

| Verzija (1.000.000 očitavanja) | Vrijeme (s) | Ubrzanje |
|---|---|---|
| Python petlja (spora) | 0.636 | 1x |
| NumPy | 0.040 | **16.1x** |

Rezultat je isti. To provjerava `isti_rezultat()` u samom benchmarku i tri testa.

## 3. Skaliranje Daskom

`statistika_dask` čita 20 Parquet fajlova (20 miliona očitavanja) i dijeli posao na radnike.

| Varijanta (20.000.000 očitavanja) | Vrijeme (s) | Ubrzanje u odnosu na 1 radnika |
|---|---|---|
| pandas + NumPy, jedan proces | 2.19 | - |
| Dask, 1 radnik | 2.52 | 1.00x |
| Dask, 2 radnika | 1.43 | 1.76x |
| Dask, 4 radnika | 1.50 | 1.69x |

![Grafik ubrzanja](rezultati/ubrzanje.png)

Mjereno na računaru sa 2 jezgra. Svako vrijeme je najbolje od više mjerenja.

**Zakon Amdahla:** iz ubrzanja 1,76x sa 2 radnika, paralelizabilni dio posla je oko
p = (1 − 1/1,76) / (1 − 1/2) ≈ **0,86**. Najveće moguće ubrzanje je onda 1 / (1 − 0,86) ≈ **7x**,
bez obzira na broj radnika. Sa 8 jezgara bi se očekivalo oko 4x.

## Zaključak

- Najveći dobitak je od NumPy-ja (16x), a ne od više procesora. Prvo treba ukloniti Python
  petlju, pa tek onda dodavati resurse.
- Dask sa jednim radnikom je sporiji od običnog pandas-a (2,52 s prema 2,19 s), zbog
  raspoređivanja posla i komunikacije između procesa. Isplati se tek sa više radnika ili kada
  podaci ne mogu stati u memoriju.
- Sa 4 radnika na 2 jezgra nema dodatnog ubrzanja, jer radnici samo čekaju na ista jezgra.
  Grafik to jasno pokazuje.
- Dask čita fajl po fajl, pa isti kod radi i kada podaci ne mogu stati u memoriju odjednom. Za
  FleetGuard je to važno, jer očitavanja stižu stalno.

## Testovi

10 testova u `tests/test_obrada.py`:
- mali primjer izračunat ručno, za sve tri verzije (spora, NumPy, Dask)
- pragovi: tačno 105 °C nije pregrijavanje, a tačno 11,8 V nije slab akumulator (sve tri verzije)
- spora i NumPy daju isti rezultat na 50.000 očitavanja
- Dask nad tri fajla daje isti rezultat kao NumPy
- generator je ponovljiv i ima prave kolone
- provjera `isti_rezultat` primijeti razliku

Testove sam provjerila namjernim kvarenjem koda: kada se prag promijeni u `>=` ili se izbaci
sortiranje po vozilu, testovi padaju.

## Rad sa AI

### Upit 1 - izrada

> **Uloga:** iskusni Python programer koji poznaje NumPy, profilisanje i Dask.
>
> **Zadatak (mini projekat 4, tekst sa slajda):**
> - Odabrati sporu funkciju ili pipeline (iz vlastitog rada ili zadat)
> - Profilisanjem prikazati usko grlo (timeit, cProfile ili py-spy)
> - Ubrzati najmanje 5 puta (NumPy, Numba ili multiprocessing) uz isti rezultat
> - Skalirati na veći skup podataka pomoću Dask-a i izmjeriti ubrzanje
> - U README-u: tabela i grafik ubrzanja, zaključak i upotrijebljeni upiti
>
> **Konkretno:** pipeline iz mog završnog projekta FleetGuard.
> 1. Generator sintetičkih očitavanja (vozilo, kilometraža, temperatura motora, napon akumulatora).
> 2. Spora verzija sa Python petljom koja računa statistiku po vozilu (pregrijavanja iznad 105 °C,
>    slab akumulator ispod 11,8 V, pređeni kilometri).
> 3. Profilisanje spore verzije cProfile-om.
> 4. NumPy verzija bez petlje, sa provjerom da je rezultat isti.
> 5. Dask verzija nad više Parquet fajlova, mjerena sa 1, 2 i 4 radnika.
> 6. Skripta koja sama pravi tabelu i grafik ubrzanja.
>
> **Ograničenja:** type hints, ruff i mypy bez grešaka, testovi koji porede sve tri verzije.
> Objasni šta radi svaki dio.

### Upit 2 - procjena paralelizabilnog dijela (vježba sa slajda 18)

> Na osnovu izmjerenog ubrzanja 1,76x sa 2 Dask radnika procijeni paralelizabilni dio posla po
> zakonu Amdahla i najveće moguće ubrzanje. Objasni zašto 4 radnika na 2 jezgra ne ubrzavaju dalje.

Odgovor je u dijelu "Zakon Amdahla" i u zaključku.

### Ispravke i odluke
- ruff je javio pogrešan redoslijed importa i dvije predugačke linije, sređene su sa `ruff format`.
- Rezultati se porede sa malom tolerancijom (`np.allclose`), a ne sa `==`, jer sabiranje
  decimalnih brojeva drugim redoslijedom može dati razliku na zadnjoj decimali.
- Za vrijeme se uzima najbolje od više mjerenja (`timeit.repeat`), a ne prosjek, jer na najbolje
  vrijeme najmanje utiču drugi programi na računaru.
- U tabelu sam uključila i "pandas + NumPy, jedan proces", da se vidi da Dask sa jednim radnikom
  nije brži od običnog pandas-a.
- Numba i multiprocessing nisam koristila, jer je NumPy već dao 16x, više od traženih 5x.
