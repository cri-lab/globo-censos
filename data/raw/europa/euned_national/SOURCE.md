# EU-NED v2.0 — national parliamentary elections by NUTS 2024 region

- **Dataset**: Schraff, Dominik, Ioannis Vergioglou and Buket Buse Demirci. "EU-NED: The European NUTS-Level Election
  Dataset", version 2.0 (released 2026-11-16), Harvard Dataverse, https://doi.org/10.7910/DVN/IQRYP5
  (ETH Zurich, European Politics Research Group; supported by the European Commission's Joint Research Centre).
- **Files**:
  - `eu_ned_national_nuts2024.tab` (https://dataverse.harvard.edu/api/access/datafile/14444453?format=original); 18210695 bytes, SHA-256 714be903ea03d73bc47dd91f6090ecd38d6c10f1646072e6453f748a145332cd.
  - `eu_ned_national_nuts2024_codebook.pdf` (https://dataverse.harvard.edu/api/access/datafile/14444455); 327494 bytes, SHA-256 fc04dd142ba76abbd5d805b45a40830a5afb32b31866eae25d4ef06a1a6babd5.
- **Content**: national parliamentary election results by party for every NUTS region at the lowest level the source
  reaches (NUTS 3 in most countries; NUTS 2 for Ireland and the United Kingdom; NUTS 1 for Slovenia), 32 countries
  (EU, Norway, Switzerland, the United Kingdom, Turkey), elections 1990-2025. Columns: country, nutslevel, nuts2016,
  nuts2024, regionname, year (e.g. "2024 (June)" when a country held two elections that year), party_abbreviation,
  party_english, party_native, partyfacts_id, partyvote, electorate, totalvote, validvote.
- **Processing in the source** (codebook): results collected from the national electoral authorities (some early
  elections from the European Election Database, cross-checked with official national totals) and aggregated from
  municipalities or polling stations to NUTS 2024; where a municipality was split between successors, its votes were
  apportioned with population weights (a few historical cases, e.g. the Netherlands, Finland). Votes cast abroad are
  generally excluded. Parties below 1 % nationally and in every region are grouped as "OTHER".
- **Kind of source**: academic compilation of official election results.
- **Download date**: 2026-12-10
- **Licence**: CC0 1.0 (Dataverse record). The results file (~21 MB) is not versioned (regenerate with the download
  script); the codebook is versioned.
- **Please cite**: Schraff, Dominik, Ioannis Vergioglou and Buket Buse Demirci. 2022. The European NUTS-Level Election
  Dataset: A Tool to Map the European Electoral Geography. Party Politics. https://doi.org/10.1177/13540688221083553
- **Reproduce**: `pipeline/download_euned_national.py`, then `pipeline/transform_euned_national.py`.
