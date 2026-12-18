Računar: 2 jezgra. Najbolje od više mjerenja.

**Ubrzanje NumPy-jem** (1,000,000 očitavanja, isti rezultat)

| Verzija | Vrijeme (s) | Ubrzanje |
|---|---|---|
| Python petlja (spora) | 0.636 | 1x |
| NumPy | 0.040 | **16.1x** |

**Skaliranje Daskom** (20 fajlova, 20,000,000 očitavanja)

| Varijanta | Vrijeme (s) | Ubrzanje u odnosu na 1 radnika |
|---|---|---|
| pandas + NumPy, jedan proces | 2.19 | - |
| Dask, 1 radnik | 2.52 | 1.00x |
| Dask, 2 radnika | 1.43 | 1.76x |
| Dask, 4 radnika | 1.50 | 1.69x |
