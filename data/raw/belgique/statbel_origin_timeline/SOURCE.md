# Statbel (Belgium) — Population par origine et pays de naissance, par commune (timeline, 1 January 2001–2025)

- **Publisher**: Statbel (Direction générale Statistique – Statistics Belgium), statistic «Diversité selon
  l'origine» (from the National Register).
- **Page**: https://statbel.fgov.be/fr/themes/population/structure-de-la-population/origine
- **File**: `Origine_par_commune.xlsx` — https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.13%20Herkomst/Origine%20par%20commune.xlsx
  (same download as `belgique/statbel_origin`; size, SHA-256 and download date in `data/raw/belgique/statbel_origin/SOURCE.md`)
- **Raw files**: `data/raw/belgique/statbel_origin/` (and, for the 2025 mergers, Statbel's statistical-sector lists
  in `data/raw/belgique/statbel_popstranger/`)
- **Licence**: Statbel publishes its statistics for free reuse with the source cited («Source: Statbel»); the exact
  licence text was not checked (QUESTIONS.md Q126), so the raw file is **not versioned** (regenerate with
  `pipeline/download_statbel_origin.py`).
- **Reference dates used**: 1 January 2001–2025, one sheet per year (timeline). The current figure (1 January 2026)
  is `belgique/statbel_origin`; 1 January 2000 is `belgique/statbel_origin2000_timeline`.
- **Use**: QUESTIONS.md Q154 (option A, accepted 2026-12-09).
- **Reproduce**: `pipeline/download_statbel_origin.py`, then `pipeline/transform_statbel_origin.py`.
