# GUS — Population at 31 December by gmina (Local Data Bank, variable 60641), 2025

- **Publisher**: Główny Urząd Statystyczny (GUS, Statistics Poland), Bank Danych Lokalnych (BDL, Local Data Bank),
  https://bdl.stat.gov.pl/
- **Variable**: 60641 — subject P1336 "Population by place of residence and sex divided into urban and rural
  areas"; dimensions "total | place of residence | as of 31 December | total" (unit: person). "Place of residence" = actual place of residence
  (official population estimate), not the registered residence ("domicile").
- **API**: BDL REST API v1, https://bdl.stat.gov.pl/api/v1/data/by-variable/60641?unit-level=<0|2|3|4|6>&year=<y>&lang=pl (JSON, paged, no key);
  variable metadata https://bdl.stat.gov.pl/api/v1/variables/60641?lang=en.
- **Selection**: years 2024 and 2025 (newest on the download date); Poland (unit level 0), voivodeships (level 2), regions (level 3) and
  subregions (level 4), every gmina-level unit (level 6: urban, rural and urban-rural gminas, the town and rural parts of urban-rural gminas, Warsaw districts),
  unit ids and names as published (Polish).
- **Download date**: 2026-12-10
- **Reference date**: 31 December 2025.
- **Licence**: GUS copyright notice (https://stat.gov.pl/copyright): no objection to copying files and pages,
  including into own works, on condition that the source is given. Source to cite: Statistics Poland (GUS), Local Data
  Bank. Raw files versioned.
- **Files** (SHA-256):
  - `60641.variable.json` — 8e822e63d57e35743c8e2eabe4341624a8f3947d43300a016e2ab5b68beafd88
  - `60641.level0.json` — e488888d13c27a9b5efe6aa809de2deae30071fb83c6dc47cadd41f8b8b909a9
  - `60641.level2.json` — a30e49efd1e47072f2462ae0e23bb3e309d46c26ca76fe6a59f98adee7f2da04
  - `60641.level3.json` — 0a7756326052ffda30f44d1380746cd8602d498c18de34749bd8e37196765e3c
  - `60641.level4.json` — 736dba946393d7e0a3ef9b529b430f446ed6bd8fca80899fb9e2bf119064fa96
  - `60641.level6.json` — bce3b05bccc2e473e892cefd304ea769badd90daef28455ba7ff24f15124ce79
- **Used for** (`pipeline/population_gus_poland.py`): total population of Poland (NUTS 0), of Mazowieckie voivodeship
  (historic unit PL-HIST-14) and of each gmina (LAU 2024),
  shown in the tooltip and panel (Phase 0c F2), never mixed with the map shares.
