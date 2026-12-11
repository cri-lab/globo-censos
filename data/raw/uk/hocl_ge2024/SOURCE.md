# UK general election 2024 — official results by candidate (House of Commons Library)

- **Publisher**: House of Commons Library, election results site https://electionresults.parliament.uk/
  (general election of 4 July 2024: https://electionresults.parliament.uk/general-elections/6).
- **File**: `candidacies.csv` (https://electionresults.parliament.uk/general-elections/6/candidacies.csv); 3537368 bytes, SHA-256 50e7705fb9a3946c6ecc3e1554b1bac47714ac85ed06952979975288e2e1ecae.
- **Content**: votes of every candidate in the 650 constituencies (2024 boundaries), with the constituency's
  country and English region (GSS codes), its party as published ("Main party name") and the official total of
  valid votes. Constituencies lie wholly inside one country and one English region, so the votes are added up by
  country (UK nations) and by ITL 1 region exactly, without splitting any figure (QUESTIONS.md Q164.1 B1).
- **Kind of source**: official election result.
- **Reference date**: general election of 4 July 2024.
- **Download date**: 2026-12-10
- **Licence**: Open Parliament Licence v3.0 (https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/).
- **Reproduce**: `pipeline/download_hocl_ge.py`, then `pipeline/transform_hocl_ge.py`.
