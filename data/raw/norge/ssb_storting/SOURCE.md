# Storting election 2025 — valid votes by party and municipality (Statistics Norway)

- **Publisher**: Statistics Norway (SSB), StatBank table 08092 "Stortingsvalet. Godkjende røyster, etter region,
  politisk parti" (https://www.ssb.no/en/statbank/table/08092); table updated 2025-11-27T07:00:00Z.
- **Files**:
  - `08092_2025.json`: 1775382 bytes, SHA-256 a59621dc560095e8e00c3adad18e96b9b100623be96c8aa81eb123b5cad5363d
  - `08092_meta_en.json`: 33640 bytes, SHA-256 04a8121fcdc3c4ab1bdb13f0966798ea372d213bf67ab233d055c7ce8a91db2f
  `08092_2025.json` is the json-stat2 answer of a POST to https://data.ssb.no/api/v0/no/table/08092 (all regions, all parties, "Godkjente1" = valid
  votes, year 2025); `08092_meta_en.json` is the English table description (https://data.ssb.no/api/v0/en/table/08092), for the party names in
  English.
- **Content**: approved (valid) votes per party list in the Storting election of 8 September 2025, for the whole
  country, the 19 electoral districts and every municipality (2024 municipal codes). Advance votes and votes cast
  abroad are counted in the voter's municipality, so the municipalities add up to the national total.
- **Kind of source**: official election statistics.
- **Reference date**: election of 8 September 2025.
- **Download date**: 2026-12-10
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens); source "Statistics Norway".
- **Reproduce**: `pipeline/download_ssb_storting.py`, then `pipeline/transform_ssb_storting.py`.
