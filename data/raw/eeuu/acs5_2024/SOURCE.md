# U.S. Census Bureau — American Community Survey 5-Year Estimates 2024 (2020-2024), Table-Based Summary File

- **Base URL**: https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/ (`data/5YRData/` and `documentation/`)
- **Tables downloaded**: B03002, B04006, B05001, B05001PR, B05006, B05006PR, B05012, B05012PR, C16001
- **Download date**: 2026-12-07
- **Licence**: public domain (U.S. Government Work).
- **Reference year**: 2024 (period 2020-2024, 5-year estimates).
- **Why not the API**: `api.census.gov` recently started requiring a key; these files do not.
- **Levels**: county (priority), state and nation (`0100000US`), all inside each `.dat`; they are separated using `Geos20245YR.txt`.
- **Files**: `acsdt5y2024-<table>.dat` (data), `Geos20245YR.txt` (geographies),
  `ACS20245YR_Table_Shells.txt` (official variable labels).
- **Use**: counties without a newer 1-year estimate (see `data/raw/eeuu/acs1_2025/`).
