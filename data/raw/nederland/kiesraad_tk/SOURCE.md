# House of Representatives election 2025 — official count (Kiesraad)

- **Publisher**: Kiesraad (Electoral Council, central electoral committee), dataset "verkiezingsuitslag-tweede-kamer-2025" on data.overheid.nl
  (https://data.overheid.nl/dataset/verkiezingsuitslag-tweede-kamer-2025).
- **File**: `TK2025_deel1.zip` = "Verkiezingsuitslag Tweede Kamer 2025 (Deel 1)" (https://data.overheid.nl/sites/default/files/dataset/a16f3352-c9ce-4831-a314-f989d442a258/resources/Verkiezingsuitslag%20Tweede%20Kamer%202025%20%28Deel%201%29.zip), 2605146 bytes, SHA-256 51cbc01dbb0e49c2fae944d1e6bbe05382d85cd41426a2c22bd267ec220263ed;
  EML 5 files: `Totaaltelling_TK2025.eml.xml` (national total), `Kieskring tellingen/Telling_TK2025_kieskring_*.eml.xml`
  (each electoral district: votes per list in every municipality as established by the district committee; in
  's-Gravenhage also "NBSB", the postal votes from abroad), `Opmerkingen bestanden.txt` (notes of the Kiesraad).
- **Content**: votes per list in the election of 29 October 2025. The Caribbean public bodies (Bonaire, Saba, Sint
  Eustatius) are part of the national total but outside the map.
- **Kind of source**: official election result.
- **Reference date**: election of 29 October 2025.
- **Download date**: 2026-12-10
- **Licence**: CC0 1.0 (http://creativecommons.org/publicdomain/zero/1.0/deed.nl).
- **Reproduce**: `pipeline/download_kiesraad_tk.py`, then `pipeline/transform_kiesraad_tk.py`.
