# United Nations Statistics Division — Demographic Yearbook census table "Population by language" (UNdata)

- **Publisher**: United Nations Statistics Division (UNSD), Demographic Statistics Database (UNdata, dataset POP,
  table code 27 "Population by language, sex and urban/rural residence"), compiled from the census tabulations
  that national statistical offices report to UNSD.
- **Files** (UNdata record view of the country, saved as served):
  - `MT.html`: https://data.un.org/Data.aspx?d=POP&f=tableCode%3a27%3bcountryCode%3a470; 74324 bytes, SHA-256 2cf05582d534f9db9234860dd5e5de6dabb7d1284feac37a13348aec45ebc71f.
- **Malta**: Census of Population and Housing 2021 (NSO Malta), "Census - de jure - complete tabulation", "Final
  figure, complete", source year 2024; footnote 1: "Data refer to population 5 years of age and over". Rows used:
  area Total, both sexes; languages as published (Arabic, English, French, German, Italian, Maltese, Other) and the
  Total. UNSD does not name the census question; NSO Malta's census volume 3 calls the topic the main language
  spoken.
- **Reference date**: census day 2021 (Malta).
- **Download date**: 2026-12-09
- **Licence**: UNdata terms of use: data may be copied, duplicated and further distributed provided that UNdata is
  cited as the reference. Pages versioned.
- **Reproduce**: `pipeline/download_undyb_language.py`, then `pipeline/transform_undyb_language.py` →
  `data/processed/europa_undyb_language.csv`.
