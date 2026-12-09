# Statistics Jersey — adult population by nationality, end of 2016-2024 (timeline)

- **Same file and source as `jersey/statsjersey_nationalities`**: see `data/raw/jersey/statsjersey_nationalities/SOURCE.md`
  (Statistics Jersey, "Population and migration 2025: nationalities and work permits", datasheet workbook
  `D-Population-and-migration-2025-datasheets.xlsx`, published 2026-09-23; licence CC BY 4.0, file versioned there).
- **Reference dates used**: end of each year (31 December) 2016-2024, shown only in the timeline; the end of 2025 is
  the current figure (`jersey/statsjersey_nationalities`).
- **Universe**: adults aged 16 or over, linked administrative data, **experimental statistics**. The listed
  nationalities are the ten largest European and non-European ones **at the end of 2025**, followed back in time;
  the rest of each group (and any suppressed count below 10) is in "Other European / non-European nationalities
  (not listed)".
- **Reproduce**: `pipeline/transform_statsjersey_nationalities.py` →
  `data/processed/jersey_statsjersey_nationalities_timeline.csv`.
