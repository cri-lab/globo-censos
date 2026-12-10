# Riksdag election 2026 — votes by party and municipality (Statistics Sweden)

- **Publisher**: Statistics Sweden (SCB), Statistical Database table ME0104T3 "Riksdagsval - valresultat efter region
  och parti mm" (https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__ME__ME0104__ME0104C/ME0104T3/); table
  updated 2026-11-23T07:00:00Z.
- **Files**:
  - `ME0104T3_2026.json`: 31822 bytes, SHA-256 c6582ce1c9c1a2ccc1989ad26d4708acff67624f3f190989921d32ef6fb3288a
  - `ME0104T3_meta_en.json`: 7555 bytes, SHA-256 2c56d7ddf60a14d20951b537577f209e27b81c2aba7cb943898f8d3dcd974a6b
  `ME0104T3_2026.json` is the json-stat2 answer of a POST to https://api.scb.se/OV0104/v1/doris/sv/ssd/ME/ME0104/ME0104C/ME0104T3 (all regions, all parties, ME0104B6 = number of
  votes, election year 2026); `ME0104T3_meta_en.json` is the English table description, for the party names in
  English.
- **Content**: votes per party in the Riksdag election of 13 September 2026 for Sweden (VR00), the constituencies
  and every municipality; also invalid ballots and non-voters (not used). Votes of Swedes abroad are counted in their
  municipality of registration, so the municipalities add up to the national figures.
- **Kind of source**: official election statistics.
- **Reference date**: election of 13 September 2026.
- **Download date**: 2026-12-10
- **Licence**: CC0 (SCB open data, https://www.scb.se/en/services/open-data-api/).
- **Reproduce**: `pipeline/download_scb_riksdag.py`, then `pipeline/transform_scb_riksdag.py`.
