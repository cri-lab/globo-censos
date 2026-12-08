# ČSÚ — Foreigners by kraj and citizenship (DataStat CIZ003, selection CIZ003T001), 2026-09-30

- **Publisher**: Český statistický úřad (ČSÚ, Czech Statistical Office), DataStat database; source of the figures:
  Directorate of the Alien Police Service (Ministry of the Interior).
- **Dataset**: CIZ003 «Cizinci podle kraje, regionu soudržnosti a státního občanství» (definition changed
  2026-02-05); selection CIZ003T001 «Cizinci podle kraje a státního občanství».
- **Pages**: https://csu.gov.cz/pocet-cizincu-demograficke-udalosti · https://data.csu.gov.cz/datastat/dash?aPolozka=CIZ01
- **URLs**:
  - data (JSON-stat 2.0): https://data.csu.gov.cz/api/dotaz/v1/data/vybery/CIZ003T001
  - data (CSV): https://data.csu.gov.cz/api/dotaz/v1/data/vybery/CIZ003T001?format=CSV
  - dataset definition: https://data.csu.gov.cz/api/katalog/v1/sady/CIZ003
  - code lists 3228 (citizenship) and 86 (countries) of the ČSÚ classification system iSMS, Czech and
    English editions: https://apl2.czso.cz/iSMS/do_cis_export?kodcis=3228|86&typdat=0&cisvaz=&datpohl=&cisjaz=203|8260&format=2&separator=%2C
- **Selection**: as published by the API (newest quarter-end date): Czechia, the 14 kraje and «Nezjištěno» (kraj
  not stated); every citizenship (ISO numeric codes of code list 3228) with the subtotals «Cizinci celkem», «Celkem
  EU27», «Ostatní země celkem».
- **Universe**: FOREIGN RESIDENTS ONLY — persons who are not Czech citizens (EU citizens included) registered by the
  Alien Police with a residence permit, long-term visa or temporary protection. Czech citizens are not included.
- **Reference date**: 2026-09-30 (stock).
- **Download date**: 2026-12-08
- **Licence**: CC BY 4.0 — «Statistické informace Českého statistického úřadu zveřejněné prostřednictvím
  internetových stránek https://csu.gov.cz jsou licencovány v souladu s CC BY 4.0» (https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu). Raw files versioned.
- **Replaces**: the yearly open dataset 290038 (31 December 2024, by okres), discontinued by ČSÚ in 2026.
- **Files** (SHA-256):
  - `CIZ003.json` — 8a0b776acd671a3a5aaae6087c9b306fe71b1fb1b2b741780b89344441cb5b7f
  - `CIZ003T001.json` — a84056a2e45b5605e8dac845fc5575c3fc67cfb781ddd0848e50c7122ff25f32
  - `CIZ003T001.csv` — ccf7a8f151f51e21e31b690c00369c3b8573af4faf654d97f9f8e29c43513b72
  - `cis3228_cs.csv` — ce86c78307fb5db29ba9db4647fcf978de1311429dc729354ddaa250708f945e
  - `cis3228_en.csv` — badce029c62f50b16f7ed6a9c6ead404f8c542a920b7ff283a2e542b2e412df2
  - `cis86_cs.csv` — 905582667cd63e185c46de924fcaa2e7a83561bba8417a702f39f00151d0640f
  - `cis86_en.csv` — 99267bc6645ea30a84b478fd87a8e634ddece3d6dfabe1c6eb3c637d60a39442
- Transform: `pipeline/transform_czso_cizinci.py`.
