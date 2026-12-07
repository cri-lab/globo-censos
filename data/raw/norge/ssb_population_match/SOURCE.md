# SSB (Statistics Norway) — total population of Norway, 1 January 2000-2025

- **Publisher**: Statistisk sentralbyrå (SSB, Statistics Norway), StatBank table 07459 "Population, by sex and
  one-year age groups (M)", population register.
- **API**: PxWeb v0, https://data.ssb.no/api/v0/en/table/07459 (POST query, json-stat2), English edition. Query: Region "0" (The whole country),
  ContentsCode Personer1, Tid 2000-2025; sex and age left out of the query (eliminated -> totals).
- **Reference date**: 1 January of each year.
- **Download date**: 2026-12-07
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens), as `data/raw/norge/ssb_population/SOURCE.md`.
- **File**: `07459.json` (2794 bytes, SHA-256 5099bb2b7560a3859f30ddf5ea54ee5c3176a6b36e05e8d88495f152fb372a3e)
- **Use**: same-date population of the foreign-born table's older years (norge/ssb_05185_timeline), read by
  `pipeline/population_match_ssb_norway.py` (user decision 2026-12-07).
