# Parliamentary election 2025 — results by raion (Republic of Moldova)

- **Publisher**: Central Electoral Commission of the Republic of Moldova (CEC), results platform "Rezultate
  preliminare", https://pv.cec.md/preliminare
- **Files**:
  - `GetElectionResults.json` = https://pv-data.cec.md/GetElectionResults.json (415122 bytes, SHA-256 61e5ae6a17f726eec61e664a6788f31d848cfd298d4ee8ebd060bbcf2597613f):
    election round 20179, per electoral competitor and area: polling stations, polling stations processed
    (2274 of 2274 for the whole election), valid votes of the area and votes of the competitor. Area types (`Type`):
    0 = the polling stations in Moldova, 1 = the whole election (Moldova and abroad), 2 = the 37 first-level electoral
    districts (`KeyId`: 2 Chișinău, 3 Bălți, 5–36 the raioane, 37 ATU Gagauzia, 14721 administrative-territorial
    units of the Left Bank of the Dniester, 14722 polling stations abroad), 3 = the five sectors of Chișinău,
    4 = one other aggregate, 5 = countries abroad.
  - `competitors.json`: the list of the 23 electoral competitors (id, short name, Romanian and Russian name), read
    from the platform's script https://pv.cec.md/_next/static/chunks/687-866f59c4c1e487b7.js.
  - The district codes (`KeyId` → ISO 3166-2 code `mapID`) are also in the platform's scripts; they are written in
    `pipeline/transform_cec_md_parliament.py` with the district names.
- **Kind of source**: official election result (results platform of the electoral commission, all protocols
  processed; the national shares are those of the CEC's final result, e.g. PAS 50.20 %).
- **Reference date**: election of 28 September 2025.
- **Download date**: 2026-12-11
- **Licence**: none stated; the raw JSON files are not versioned (regenerate them with the download script) and the
  source is cited.
- **Reproduce**: `pipeline/download_cec_md_parliament.py`, then `pipeline/transform_cec_md_parliament.py`.
