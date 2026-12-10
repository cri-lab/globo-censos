# Chamber of Deputies election 2025 — official results (Czech Statistical Office)

- **Publisher**: Czech Statistical Office (ČSÚ), election server volby.gov.cz, open data of the election to the
  Chamber of Deputies of 3-4 October 2025 (https://volby.gov.cz/opendata/ps2025/ps2025_opendata.htm).
- **Files**: `vysledky.xml` (https://volby.gov.cz/appdata/ps2025/odata/vysledky.xml: Czech Republic and the 14 regions, votes per party list),
  `vysledky_zahranici.xml` (votes cast abroad), `okresy/vysledky_okres_<district NUTS>.xml` (77
  districts: votes per party list in every municipality and city district), `cnumnuts.csv` (district code list, from
  https://volby.gov.cz/opendata/ps2025/PS2025ciselniky20251005_csv.zip). 79 XML files, combined SHA-256 8d09ef96cca2fd1fb16d5e894ba606f0c4a725ca729757049c31fb9bac551958.
- **Content**: final result (all polling districts counted). Votes cast abroad are part of the national result and of
  the region they are assigned to, but of no municipality. Municipalities with city districts (Prague, Brno,
  Ostrava...) are also given as a whole ("OBEC_S_MCMO").
- **Kind of source**: official election result.
- **Reference date**: election of 3-4 October 2025.
- **Download date**: 2026-12-10
- **Licence**: CC BY 4.0 (ČSÚ, https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu); source "Český statistický úřad, volby.gov.cz".
- **Reproduce**: `pipeline/download_volby_ps.py`, then `pipeline/transform_volby_ps.py`.
