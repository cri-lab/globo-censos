# Folketing election 2026 — votes by party, whole country and municipalities (Statistics Denmark)

- **Publisher**: Statistics Denmark (DST), StatBank tables FV26TOT "Folketingsvalg 2026" and FVKOM "Folketingsvalg
  efter kommune" (https://www.statbank.dk/FV26TOT, https://www.statbank.dk/FVKOM), via the StatBank API (https://api.statbank.dk/v1).
- **Files**:
  - `FV26TOT_da.csv`: 4591 bytes, SHA-256 03ece576f95e347204325a045c191c76d65c77d323e48386fbe43202f4c8ad1e
  - `FVKOM_2026_da.csv`: 263975 bytes, SHA-256 23b4a93c5259c667e6f75776510f025ea592eeff70d1fa70b6ccfdaa431ca605
  - `VALRES_en.json`: 6947 bytes, SHA-256 563ef4b3a1205e70f856c05cda10912ef47255dede89943b953357516e51e45f
  CSV in Danish with codes ("<code> <text>"): FV26TOT for all of Denmark (area 0), FVKOM for every municipality,
  election year 2026; `VALRES_en.json` = English description of FVKOM, for the party names in English.
- **Content**: valid votes per party list (and candidates outside the parties), invalid votes by reason and number of
  voters, Folketing election of 2026. Denmark only: the Faroe Islands and Greenland elect their own
  members separately. Postal (advance) votes are counted in the voter's municipality.
- **Kind of source**: official election statistics.
- **Reference date**: Folketing election of 2026.
- **Download date**: 2026-12-10
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens);
  source "Statistics Denmark".
- **Reproduce**: `pipeline/download_dst_folketing.py`, then `pipeline/transform_dst_folketing.py`.
