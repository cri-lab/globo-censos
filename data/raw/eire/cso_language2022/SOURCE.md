# CSO — Census 2022 Small Area Population Statistics (SAPS): Irish language and foreign languages spoken (Central Statistics Office, Ireland)

- **Page**: https://www.cso.ie/en/census/census2022/census2022smallareapopulationstatistics/
- **URLs** (the same files as source `eire/cso_saps2022`; they are not downloaded twice, the transform reads them
  from `data/raw/eire/cso_saps2022/`, see `pipeline/download_cso_ireland.py`):
  - https://www.cso.ie/en/media/csoie/census/census2022/SAPS_2022_CSOLEA270923.csv (SAPS by CSO local electoral area (LEA), incl. a row for the State)
  - https://www.cso.ie/en/media/csoie/census/census2022/SAPS_2022_nuts3270923.csv (SAPS by NUTS3 region, incl. a row for the State)
  - https://www.cso.ie/en/media/csoie/census/census2022/Glossary_Saps_2022_REVISED_21102024.xlsx (SAPS glossary: column code -> theme, table, description)
- **Download date**: 2026-11-20 (files unchanged since; SHA-256 re-checked 2026-12-08).
- **Licence**: https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/ (statistical information on the website is
  "licensed under Creative Commons Attribution (CC BY 4.0)", checked 2026-12-08). Source to cite: Central
  Statistics Office, Census of Population 2022, Small Area Population Statistics. Raw files versioned.
- **Reference year**: 2022 (census night 3 April 2022; usually resident population).
- **Columns used** (labels from the glossary):
  - Theme 3 Table 1 "Population aged 3 years and over by ability to speak Irish": `T3_1YES` Yes, `T3_1NO` No,
    `T3_1NS` Not stated; total `T3_1T` -> variable `irish_ability`.
  - Theme 3 Table 2 "Irish speakers aged 3 years and over by frequency of speaking Irish", sex total columns
    `T3_2DIT` ... `T3_2NST` (10 frequency groups incl. "Never speaks Irish" and "Not stated"); total `T3_2ALLT`
    (= `T3_1YES`) -> variable `irish_frequency`. The male/female columns are not used.
  - Theme 2 Table 5 "Speakers of foreign languages by language spoken": `T2_5PL` Polish, `T2_5FR` French, `T2_5ES`
    Spanish, `T2_5OTH` Other (incl. not stated); total `T2_5T` -> variable `foreign_language_spoken`. Base =
    persons who speak a language other than English or Irish (one language per person: the cells add up to
    `T2_5T` in every area, and `T2_5T` equals the person count `T2_6T` of Table 6).
- **Files**:
  - `../cso_saps2022/SAPS_2022_CSOLEA270923.csv` (610524 bytes, SHA-256 5a26e2f6e41c6642906b763d78834030c792b1f809f20cecd9a22e24f791720a)
  - `../cso_saps2022/SAPS_2022_nuts3270923.csv` (50353 bytes, SHA-256 b73771e06f0f914600e55e40a234652d889b600f187afb690eeeccd12fc24370)
  - `../cso_saps2022/Glossary_Saps_2022_REVISED_21102024.xlsx` (35052 bytes, SHA-256 014a3c74a538bfc41fd4f522d3dd6b355c01e5b192fdb76d40f52086cc042b5d)
- Transform: `pipeline/transform_cso_ireland_language2022.py`.
