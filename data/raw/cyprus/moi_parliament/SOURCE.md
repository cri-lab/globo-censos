# Parliamentary election 2026 — official results (Cyprus, Ministry of Interior)

- **Publisher**: Republic of Cyprus, Ministry of Interior, Elections Service; results site https://results.elections.moi.gov.cy/
  ("Βουλευτικές Εκλογές 2026", election id 190; all 1,283 ballot boxes counted).
- **Files** (answers of the site's JSON API, Greek edition, kept as published):
  - `national.json` (SHA-256 dee16c6c01254844b0c444eff7ec6847de59e847e792df4f6bd2651b4e17bac1): the whole island, with the list of the 480 pairs of
    area (`Id`, where the votes are cast; `District` = its district) and electoral district (`VotesArea`);
    URL https://results.elections.moi.gov.cy/api/greek/Results?electionId=190&districtId=&areaId=&pollingstationId=&ballotboxId=
  - `areas.jsonl` (SHA-256 5409facd4a69f30a88facc7d8117de21ce9d374222b97942e7379d4ce81b4470): one answer per pair (districtId = the electoral district,
    areaId = the area; the answer's `Breadcrumb` names both).
- **Content**: valid ballots per party, alliance or independent candidate (`CandidateResults`), with registered
  voters, voters, valid, invalid and blank ballots. An area is the municipality or community where the polling
  stations are; its id is the official community code (GISCO LAU 2024 `CY_<code>`). Voters of the electoral districts
  of Kyrenia and (most of) Famagusta, displaced in 1974, vote at polling stations in the government-controlled
  area, so one area can hold the votes of several electoral districts.
- **Kind of source**: official election result.
- **Reference date**: election of 24 May 2026.
- **Download date**: 2026-12-11
- **Licence**: none stated on the results site. Shown with citation ("Υπουργείο Εσωτερικών — Υπηρεσία Εκλογών,
  results.elections.moi.gov.cy"); the files are not versioned.
- **Reproduce**: `pipeline/download_moi_cy_parliament.py`, then `pipeline/transform_moi_cy_parliament.py`.
