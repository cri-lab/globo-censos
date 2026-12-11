# National Assembly election 2026 — official results (Central Election Commission of Bulgaria)

- **Publisher**: Central Election Commission (Централна избирателна комисия, CIK), with Information Services JSC as
  processor of the results; election of members of the National Assembly of 19 April 2026, open data page https://results.cik.bg/pe202604/opendata/index.html.
- **File**: https://results.cik.bg/pe202604/opendata/export.zip (26762696 bytes, SHA-256 40da58a58d220b0080cacc7fe8f391dd1726262630fb807c558b5a8a4b3a7f4a): the updated database adopted by CIK decision
  4806-НС of 23 April 2026. Kept from it:
  - `cik_parties_19.04.2026.txt`: 969 bytes, SHA-256 9b9982cf24716689e53b0b75bcf8de9bbde79e1e6ed4d99b457eaa1bdd01b8ba
  - `local_parties_19.04.2026.txt`: 47571 bytes, SHA-256 d0bf7efe980f24ec0948ebf1f4a51287ff5a32e810a2e1a5e08f38a77efd2157
  - `sections_19.04.2026.txt`: 2224433 bytes, SHA-256 b143abcc8a35dbb06dd3a26411cab7c5a9966c7658bac86af94a27abbbf2bf84
  - `votes_19.04.2026.txt`: 2985820 bytes, SHA-256 99e70fe771b4378adbf0ff11a6b0dad0cf4166126e1ead5e3d1808f191501ef5
  - `readme_19.04.2026.txt`: 19513 bytes, SHA-256 bb90382ebd677545f41271d224c0938e7e094eea0d3ba75b496ff59158c90fa7
  (`cik_parties`: number and name of every party, coalition and initiative committee; `local_parties`: the same
  per constituency, with the initiative committees of independent candidates registered in one constituency
  (numbers above the national list); `sections`: every polling
  station, its 9-digit code = constituency (2) + municipality (2) + administrative district (2) + station (3), and
  its settlement; `votes`: valid votes per party of every station protocol, total, paper and machine; `readme`:
  the layout of the files, in Bulgarian).
- **Content**: final result. Constituency 32 holds the stations abroad: part of the national total, of no
  municipality. The municipality of a station is the 2-digit municipality code inside the province of its
  constituency, as in GISCO LAU 2024 (`BG_<province code><municipality code>`).
- **Kind of source**: official election result.
- **Reference date**: election of 19 April 2026.
- **Download date**: 2026-12-11
- **Licence**: open data under the Bulgarian Access to Public Information Act (Directive 2003/98/EC on the re-use of
  public sector information, as amended); no named licence. Shown with citation ("Централна избирателна комисия,
  results.cik.bg"); the files are not versioned.
- **Reproduce**: `pipeline/download_cik_bg_ns.py`, then `pipeline/transform_cik_bg_ns.py`.
