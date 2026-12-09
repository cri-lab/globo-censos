# Statistics Jersey — adult population by nationality, end of 2016-2025 (experimental statistics)

- **Publisher**: Statistics Jersey (Government of Jersey).
- **Report**: "Population and migration 2025: nationalities and work permits", published 2026-09-23:
  https://stats.je/publication/population-and-migration-2025-nationalities-and-work-permits/ (next edition 2027-09-22).
- **File**: `D-Population-and-migration-2025-datasheets.xlsx` — the series' datasheet workbook, from https://stats.je/d-population-and-migration-2025-datasheets-20260923/ (redirects to
  https://stats.je/wp-content/uploads/2026/10/D-Population-and-migration-2025-datasheets-20260923.xlsx); 234372 bytes, SHA-256 2fe67ba1a5a9e70e382d8098623da43b353970b1f4ed44b8db663d803e233b82. Produced 2026-09-23.
- **Sheets used**: "Nationality categories" (Table 6: adult population by nationality category: Jersey or British,
  European, Non-European), "European nationalities" (Table 7) and "Non-European nationalities" (Table 8): the ten
  largest nationalities of each group at the end of 2025, for every year 2016-2025.
- **Reference date**: end of each year (31 December) 2016-2025; the newest is the end of 2025.
- **Universe**: **adults aged 16 or over** resident in Jersey, estimated from linked administrative data. The
  series is published as **experimental statistics** (not accredited official statistics). "Jersey or British" is a
  single category as published. Counts below 10 are suppressed in the workbook (blank cells).
- **Download date**: 2026-12-09
- **Licence**: Creative Commons Attribution 4.0 International (https://stats.je/copyright-and-disclaimer/);
  attribution to Statistics Jersey. File versioned.
- **Geography**: the whole island as one unit (JENE511 `JE`).
- **Reproduce**: `pipeline/download_statsjersey_nationalities.py`, then `pipeline/transform_statsjersey_nationalities.py` →
  `data/processed/jersey_statsjersey_nationalities.csv` (end of 2025) and
  `data/processed/jersey_statsjersey_nationalities_timeline.csv` (end of 2016-2024).
