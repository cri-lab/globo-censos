# Eurostat — migr_pop1ctz / migr_pop3ctb: population on 1 January by broad groups of citizenship / country of birth

- **URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<dataset>
- **Query**: {'format': 'JSON', 'lang': 'EN', 'age': 'TOTAL', 'sex': 'T', 'unit': 'NR', 'geo': ['HR', 'EL', 'CY', 'PL', 'MT', 'IE', 'LI'], 'lastTimePeriod': 1}
- **Download date**: 2026-12-07 (datasets last updated by Eurostat 2026-11-26T11:00:00+0100, 2026-11-26T23:00:00+0100)
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference date**: 1 January 2025.
- **Countries**: HR, EL, CY, PL, MT, IE, LI — national level only, and only in broad groups: reporting country (NAT), EU27
  countries except the reporting country (EU27_2020_FOR), non-EU27 countries nor reporting country
  (NEU27_2020_FOR), stateless (STLS, citizenship only), unknown (UNK). The overlapping aggregates (EFTA, candidate
  countries, foreign country) are not used (QUESTIONS.md Q68).
- **Files** (SHA-256):
  - `migr_pop1ctz.json` (Population on 1 January by age group, sex and citizenship) — 41131f9e2a70818ad70c18a4cdb198f77b7f99c8b04a250f8bc4f944a12ca548
  - `migr_pop3ctb.json` (Population on 1 January by age group, sex and country of birth) — e772dd2b3101b8fe24ffdac6145c9296f8e501f3efa64f72efeea2032a38a424
- **Reproduce**: `pipeline/download_eurostat_migr_pop_groups.py` + `pipeline/transform_eurostat_migr_pop_groups.py`.
