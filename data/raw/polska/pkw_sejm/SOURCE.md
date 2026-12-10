# Sejm election 2023 — official results (National Electoral Commission, Poland)

- **Publisher**: Państwowa Komisja Wyborcza (PKW) / Krajowe Biuro Wyborcze, results site of the elections to the Sejm
  and Senate of 15 October 2023 (https://sejmsenat2023.pkw.gov.pl/sejmsenat2023/pl/dane_w_arkuszach).
- **Files** (CSV in zip, UTF-8, ";"):
  - `wyniki_gl_na_listy_po_gminach_sejm_csv.zip` (https://sejmsenat2023.pkw.gov.pl/sejmsenat2023/data/csv/wyniki_gl_na_listy_po_gminach_sejm_csv.zip), 155899 bytes, SHA-256 511d3c016c0878d246c63b668a69718faf14a999724b006ac4a9acdcffdb9db1
  - `wyniki_gl_na_listy_po_powiatach_sejm_csv.zip` (https://sejmsenat2023.pkw.gov.pl/sejmsenat2023/data/csv/wyniki_gl_na_listy_po_powiatach_sejm_csv.zip), 30313 bytes, SHA-256 f29ff8e129451507feda78c5b299a7307a405456b97e1e18cd30a621cfd44414
  - `wyniki_gl_na_listy_po_wojewodztwach_sejm_csv.zip` (https://sejmsenat2023.pkw.gov.pl/sejmsenat2023/data/csv/wyniki_gl_na_listy_po_wojewodztwach_sejm_csv.zip), 2790 bytes, SHA-256 935d94a887ea739f91506f0c8a89456e5d4bf7de6bed92c97769b42c04638b9f
- **Content**: votes per committee list in the Sejm election, as counted in the protocols of every municipality
  (gmina; the 18 Warsaw districts apart; each foreign country apart), every county (powiat; Warsaw whole, plus
  "statki" = ships and "zagranica" = abroad) and every voivodeship. The national result is the sum of all protocols
  (voivodeships + ships + abroad), which is how the PKW establishes it.
- **Kind of source**: official election result.
- **Reference date**: election of 15 October 2023.
- **Download date**: 2026-12-10
- **Licence**: no reuse licence stated on the PKW sites; official documents are excluded from copyright under the
  Polish Copyright Act (art. 4), but as no explicit licence is given the raw files are not versioned (.gitignore) and
  are regenerated with this script. Source "Państwowa Komisja Wyborcza".
- **Reproduce**: `pipeline/download_pkw_sejm.py`, then `pipeline/transform_pkw_sejm.py`.
