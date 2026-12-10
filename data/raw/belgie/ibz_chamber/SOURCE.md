# Chamber of Representatives election 2024 — official results (Belgium, FPS Home Affairs)

- **Publisher**: Federal Public Service Home Affairs (IBZ), election results site https://resultatselection.belgium.be
  and its API https://api.electionresults.belgium.be (swagger: https://api.electionresults.belgium.be/swagger/index.html).
- **File**: `chamber2024_levels.json`: the API answers `election-level/<id>` for the Kingdom and the 592 municipalities of the
  Chamber election of 2024-06-09 (listed with `election-level?ElectionDates=2024-06-09&Types=Chamber&Descriptions=...`), as
  one JSON array; 1494117 bytes, SHA-256 49bb9bbcb6284c5cac14b255347f0977977c4ad73249f225fb3ecacc0c5159b5.
- **Content**: official results as published by the electoral committees: valid and blank votes and votes per list
  (partyLabel, nrOfVotes) at each level.
- **Kind of source**: official election result.
- **Reference date**: election of 9 June 2024.
- **Download date**: 2026-12-10
- **Licence**: published as open data ("mis à disposition sous forme de données ouvertes",
  https://resultatselection.belgium.be/fr/information) without a named licence; raw file not versioned. Source
  "SPF Intérieur / FOD Binnenlandse Zaken".
- **Reproduce**: `pipeline/download_ibz_chamber.py`, then `pipeline/transform_ibz_chamber.py`.
