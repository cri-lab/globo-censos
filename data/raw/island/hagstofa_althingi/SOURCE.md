# Althingi general elections 1999-2024 — valid votes by party (Statistics Iceland)

- **Publisher**: Statistics Iceland (Hagstofa Íslands), PX table KOS02121 "Results of general elections to the
  Althingi 1963-2024" (https://px.hagstofa.is/pxen/pxweb/en/Ibuar/Ibuar__kosningar__althingi__althurslit/KOS02121.px).
- **Files**:
  - `KOS02121_1999-2024.json`: 3735 bytes, SHA-256 c9820a13f9744c225b81b22aa18dd40bdce61c5a6aee9b20eff3cf8835511bdd
  - `KOS02121_meta_en.json`: 1201 bytes, SHA-256 85eca932ba4bd0a824b8485361cd0362acdceaff28c93432ed3f9a6cd43f3c1c
  `KOS02121_1999-2024.json` is the json-stat2 answer of a POST to https://px.hagstofa.is/pxis/api/v1/is/Ibuar/kosningar/althingi/althurslit/KOS02121.px ("Gild atkvæði" = valid votes, all parties, elections
  1999, 2003, 2007, 2009, 2013, 2016, 2017, 2021, 2024); `KOS02121_meta_en.json` is the English table description.
- **Content**: valid votes per party for the whole country (party names as published; "Aðrir og utan flokka" =
  others and non-party lists, as one published row).
- **Kind of source**: official election statistics.
- **Reference date**: elections of 1999, 2003, 2007, 2009, 2013, 2016, 2017, 2021, 2024.
- **Download date**: 2026-12-10
- **Licence**: CC BY 4.0 (Statistics Iceland, https://www.statice.is/about-statistics-iceland/terms-of-use/).
- **Reproduce**: `pipeline/download_hagstofa_althingi.py`, then `pipeline/transform_hagstofa_althingi.py`.
