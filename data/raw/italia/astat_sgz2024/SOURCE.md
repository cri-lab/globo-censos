# ASTAT — astat info 56/2024: Ergebnisse Sprachgruppenzählung 2024 / Risultati censimento linguistico 2024

- **Publisher**: Landesinstitut für Statistik / Istituto provinciale di statistica (ASTAT), Autonomous Province of
  Bolzano/Bozen - South Tyrol; published 6 December 2024 (https://astat.provincia.bz.it/de/publikationen/ergebnisse-sprachgruppenzahlung-2024).
- **Files**:
  - `mit56_2024.pdf` — https://assets-eu-01.kc-usercontent.com/b5376750-8076-01cf-17d2-d343e29778a7/5deec178-b2a3-4e2d-8795-d37635c7e0f7/pressnote_1160209_mit56_2024.pdf (1736492 bytes, SHA-256 32a1bfafea4d605d930a3fe6a91f2d6c10201a6673feded8a3adac404ba9679c)
  - `mit56_2024.p5-8.txt` — text of pages 5-8 by `pdftotext -raw -enc UTF-8` (pdftotext version 4.00) (15646 bytes, SHA-256 7ceccc63f16d7d809733dad3aa6255a6208bbea22dfdb809eda65bcbd262897f)
- **Content**: language-group census 2024 (declarations of belonging to, or aggregation with, the Italian, German or
  Ladin language group; residents holding Italian citizenship on 30 September 2023; 450,373 valid declarations).
  Tab. 1: valid declarations by language group, absolute values (province). Tab. 2: per municipality (116), share of
  each group in the valid declarations, 2011 (population census) and 2024, in per cent with two decimals; the
  municipalities' counts are not published.
- **Reference dates**: 30 September 2023 (declared in 2024: shown as 2024) and 9 October 2011 (census 2011).
- **Download date**: 2026-12-10
- **Licence**: shown citing the source (ASTAT); reuse terms not confirmed, so the **raw files are not versioned**:
  regenerate with `pipeline/download_astat_sgz2024.py`.
- **Transform**: `pipeline/transform_astat_sgz2024.py` -> `data/processed/europa_astat_sgz2024.csv`
  (variable `language_group_declaration`: LAU 2024 municipalities, NUTS 3 ITH10, NUTS 2 ITH1).
