# National Assembly election 2026 — results by marz (Armenia)

- **Publisher**: Central Electoral Commission of the Republic of Armenia (CEC), page of the parliamentary elections,
  https://www.elections.am/Elections/Parliamentary
- **Files**:
  - `resultsByMarzes.pdf` = https://res.elections.am/images/forGenerals/NA2026/resultsByMarzes_15-06-2026.pdf (340559 bytes, SHA-256 436ba08efc8ae77149cb66e40540cafd527137a4d36f2e0209382f53dd0df51a)
  - `resultsByStations.xlsx` = https://res.elections.am/images/forGenerals/NA2026/resultsarm07.06.26v_14-06-2026.xlsx (347110 bytes, SHA-256 fc210f9ff5fea13abbb1fe5b302b419d20ac7cf19247117f7fb078bae7533afd)
- **Content**: `resultsByMarzes.pdf` (CEC table of 15-06-2026, 4 pages): for Yerevan, the ten marzes, the electronic
  votes ("Էլ. քվ") and the total: electors, participants, invalid ballots, and per party its votes and share, plus a
  last column with the size of the discrepancies ("Անճշտությունների չափը"). `resultsByStations.xlsx` (14-06-2026): the
  same per polling station (2,005 stations in 38 territorial electoral commissions) and one row of electronic votes,
  with the 18 party names in full in its header.
- **Kind of source**: official election result (summary tables of the electoral commission).
- **Reference date**: election of 7 June 2026.
- **Download date**: 2026-12-11
- **Licence**: none stated; the raw files are not versioned (regenerate them with the download script) and the source
  is cited.
- **Reproduce**: `pipeline/download_cec_am_parliament.py`, then `pipeline/transform_cec_am_parliament.py`.
