# Parliamentary elections 1999-2023 — votes by party and municipality (Statistics Finland)

- **Publisher**: Statistics Finland, StatFin table 13sw "Support for parties and votes cast according to the
  municipal division of each election year in Parliamentary elections, 1983-2023"
  (https://pxdata.stat.fi/PxWeb/pxweb/en/StatFin/StatFin__evaa/statfin_evaa_pxt_13sw.px/).
- **Files**:
  - `13sw_1999.json`: 271364 bytes, SHA-256 ea7f8f430dfd757ff0126e28cef82e3a898c450dd4f7369d659e7d20856aea3f
  - `13sw_2003.json`: 289605 bytes, SHA-256 e323f1e8a480b1ac43e8ea074117381272bac017ebfc58e99632408311936cb5
  - `13sw_2007.json`: 294582 bytes, SHA-256 5221a1ac46015ce236e7dbe6bdd961635f03440c2b0ba89fe86c499caadb8d1b
  - `13sw_2011.json`: 302965 bytes, SHA-256 1a55483d4602b7b29506c74cc6ffc2c930d844b9c6a7fb5e282e8f5ef0f1228b
  - `13sw_2015.json`: 311399 bytes, SHA-256 3fc5b5f338725534ad486516eefcc835792a24fd17e4a4f7f6eb4741df659440
  - `13sw_2019.json`: 298570 bytes, SHA-256 91640feaf36b98b6950ed7dbd7f2156f77723208a8c42306c0738432f436f17d
  - `13sw_2023.json`: 279203 bytes, SHA-256 8d6fb131ad8ea704e2c1545647ddf75493984fffc849430f55e3d30d4c9d49fa
  - `13sw_meta_en.json`: 15710 bytes, SHA-256 0ecb25b09784016cc0d0cb1ee6acbd2b1b5cbff2408452edbcf4d6fc01674e80
  `13sw_<year>.json` are the json-stat2 answers of POSTs to https://pxdata.stat.fi/PxWeb/api/v1/fi/StatFin/evaa/13sw.px (one per election, both sexes, all parties, whole
  country, constituencies and municipalities, "evaa_aanet" = votes cast); `13sw_meta_en.json` is the English table
  description.
- **Content**: votes cast per party (party abbreviations as published) in each Parliamentary election, in the
  municipal division of the election year. Votes cast abroad are counted in the voter's municipality.
- **Kind of source**: official election statistics.
- **Reference date**: elections of 1999, 2003, 2007, 2011, 2015, 2019 and 2023.
- **Download date**: 2026-12-10
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0), per Statistics Finland's terms of use; source "Statistics Finland".
- **Reproduce**: `pipeline/download_statfi_evaa.py`, then `pipeline/transform_statfi_evaa.py`.
