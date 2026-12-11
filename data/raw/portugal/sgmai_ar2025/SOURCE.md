# Assembly of the Republic election 2025 — results (Portugal, Ministry of Internal Administration)

- **Publisher**: Portuguese Republic, Ministry of Internal Administration, Secretaria-Geral (SGMAI); results site
  https://www.eleicoes.mai.gov.pt/legislativas2025/ ("Legislativas 2025", election of the Assembly of the Republic of 18 May 2025).
- **Files** (static JSON files of the site, kept as published):
  - `parties-AR.json` (SHA-256 b05ff278fb335d0a97f101de9fa17147598b6f9b19a41e0ed542ceb7323fd696): acronym and name of every party and coalition;
    https://www.eleicoes.mai.gov.pt/legislativas2025/assets/static/parties/parties-AR.json
  - `results.jsonl` (SHA-256 eda304cec4d5e201d2f79b163332f4500f79832509e057072e88d4e1d6976f36): one answer per territory of https://www.eleicoes.mai.gov.pt/legislativas2025/assets/static/territory-results/territory-results-<key>-AR.json:
    `LOCAL-500000` (the country, domestic), `FOREIGN-600000` (the votes abroad) and the 3092 civil
    parishes `LOCAL-<DICOFRE>` (the parishes of GISCO LAU 2024, `PT_<DICOFRE>`).
- **Content**: votes per party or coalition (`resultsParty`, by acronym), blank and null votes, registered voters.
  The site publishes the provisional count (escrutínio provisório) of every parish, all of them counted; the general
  count (apuramento geral) published afterwards by the Comissão Nacional de Eleições is by constituency only.
- **Kind of source**: official election result (provisional count).
- **Reference date**: election of 18 May 2025.
- **Download date**: 2026-12-11
- **Licence**: none stated on the results site. Shown with citation ("SGMAI, eleicoes.mai.gov.pt"); the files are
  not versioned.
- **Reproduce**: `pipeline/download_sgmai_pt_ar.py`, then `pipeline/transform_sgmai_pt_ar.py`.
