# Statbel (Belgium) — Population per nationality and gender, per municipality since 1992

- **Publisher**: Statbel (Directorate-General Statistics – Statistics Belgium), statistic «Structure of the
  population» (from the National Register, population on 1 January).
- **Page**: https://statbel.fgov.be/en/themes/population/structure-population
- **Files**:
  - `popstranger-1992-nl.xlsx` — https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.1%20Structuur%20van%20de%20bevolking/popstranger-1992-nl.xlsx (31745923 bytes, SHA-256 fca12fa285d634e701728d5712903ea11b633b8a984c8c7421cb539e81d43a5b)
  - `popstranger-1992-fr.xlsx` — https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.1%20Structuur%20van%20de%20bevolking/popstranger-1992-fr.xlsx (32622321 bytes, SHA-256 34bd32e1d0900e2a1a036b058989dd13a236c580e83648d903316e1465c9ef4a)
  - `Statisticaldistricts_from01012023.xlsx` — https://statbel.fgov.be/sites/default/files/files/documents/Statisticaldistricts_from01012023.xlsx (1020250 bytes, SHA-256 19ac323349b4f94447c8762af6a70dd01dc0d00f49117323752c4ea02488eafd)
  - `Statisticaldistricts_from01012025.xlsx` — https://statbel.fgov.be/sites/default/files/files/opendata/Statistische%20sectoren/Statisticaldistricts_from01012025.xlsx (1083947 bytes, SHA-256 2076514c1db714efd50445f89df529a8fc9b503d826e8533fa7ad3cbd50a2f74)
- **Classification page** (statistical sectors from 1 January 2025): https://statbel.fgov.be/nl/over-statbel/methodologie/classificaties/geografie
- **Download date**: 2026-12-08
- **Licence**: Statbel publishes its statistics for free reuse with the source cited («Source: Statbel»); the exact
  licence text was not checked (as for `belgique/statbel_origin2000_timeline`, QUESTIONS.md Q126), so the raw files
  are **not versioned** (regenerate with `pipeline/download_statbel_popstranger.py`).
- **Raw files**: `data/raw/belgique/statbel_popstranger/`
- **Content**: one sheet per 1 January from 1992 to 2026: Belgium, regions, provinces, arrondissements and the
  municipalities of that year, by nationality (Belgian; individual countries; continent totals; «Andere landen van
  ...»; «Andere (Ontbrekend - Staatsloze)») and sex (MANNEN / VROUWEN / TOTAAL).
- **Reference dates used**: 1 January 2026 (current figure, `belgique/statbel_popstranger`) and 1 January
  2000–2025 (timeline, `belgique/statbel_popstranger_timeline`).
- **Reproduce**: `pipeline/download_statbel_popstranger.py`, then `pipeline/transform_statbel_popstranger.py`.
