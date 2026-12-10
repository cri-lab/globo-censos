# V-Dem (Varieties of Democracy) dataset v16 — Regimes of the World

- **Publisher**: V-Dem Institute, University of Gothenburg.
- **Dataset**: V-Dem Country-Year dataset v16 (March 2026), as distributed by the V-Dem Institute in its official R
  package `vdemdata` (https://github.com/vdeminstitute/vdemdata, package version 16.0, commit `f4dd26922e658442524dfd954bf14f7ebe622d5d`, "v16 release").
  The same dataset is offered at https://v-dem.net/data/the-v-dem-dataset/ behind a contact form.
- **Files**:
  - `vdem.RData` (https://raw.githubusercontent.com/vdeminstitute/vdemdata/f4dd26922e658442524dfd954bf14f7ebe622d5d/data/vdem.RData); 33878255 bytes, SHA-256 39b412d39a061c18f20c98e4ad4d6355b05a0441df31be4ee9aec420dc3d95ea.
  - `codebook.RData` (https://raw.githubusercontent.com/vdeminstitute/vdemdata/f4dd26922e658442524dfd954bf14f7ebe622d5d/data/codebook.RData); 148633 bytes, SHA-256 2840d879cb9071b1f742f5f18c5373518a586ac90454b58dbf5f4309077f0700.
- **Variable used**: `v2x_regime`, "Regimes of the world -- the RoW measure" (Lührmann, Tannenberg & Lindberg 2018):
  0 Closed autocracy, 1 Electoral autocracy, 2 Electoral democracy, 3 Liberal democracy. The labels are read from the
  codebook (`responses` of `v2x_regime`).
- **Reference period**: calendar years 2000-2025 are used (the timeline starts in 2000); the newest is 2025.
- **Coverage gaps**: Andorra, Liechtenstein, Monaco and San Marino are not in V-Dem (drawn `no data`; the Political
  Regimes of the World classification is shown there). Territories that are not independent are not classified.
- **Kind of source**: academic classification (expert survey), not an official statistic (user request 2026-12-10,
  same kind as QUESTIONS.md Q165).
- **Download date**: 2026-12-10
- **Licence**: CC BY-SA 4.0 (V-Dem dataset). `vdem.RData` (~34 MB) is not versioned (regenerate with the download
  script); `codebook.RData` is versioned.
- **Please cite**: Coppedge, Michael, John Gerring, Carl Henrik Knutsen, Staffan I. Lindberg, Jan Teorell et al. 2026.
  "V-Dem [Country-Year/Country-Date] Dataset v16". Varieties of Democracy (V-Dem) Project.
  https://doi.org/10.23696/vdemds26 ; and Lührmann, Anna, Marcus Tannenberg and Staffan I. Lindberg. 2018.
  "Regimes of the World (RoW): Opening New Avenues for the Comparative Study of Political Regimes". Politics and
  Governance 6(1).
- **Reproduce**: `pipeline/download_vdem_regimes.py`, then `pipeline/transform_vdem_regimes.py` →
  `data/processed/*_vdem_regimes.csv` (2025) and `data/processed/*_vdem_regimes_timeline.csv` (2000-2024).
