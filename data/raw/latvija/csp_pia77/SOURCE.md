# Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — Adult Education Survey 2022

- **API**: PxWeb, https://data.stat.gov.lv/api/v1/{en|lv}/OSP_OD/apsekojumi/pieaug_izgl/PIA77.px; English (`en`) and Latvian (`lv`).
- **Table**: PIA77 "Mother tongue and language used at home by region in 2022 (per cent of the population in the
  relevant group)". Every cell: language use (mother tongue, language used at home) x language (Latvian,
  ..Latgalian, Belarusian, Russian, Ukrainian, Other) x region (Latvia and the 6 statistical regions LV006 Riga,
  LV007 Pierīga, LV008 Vidzeme, LV003 Kurzeme, LV009 Zemgale, LV005 Latgale = NUTS 3).
- **Survey**: Adult Education Survey 2022, sample survey of the population aged 18-69. Per cent only, no counts.
  "..Latgalian" is a sub-item of Latvian (indented in the table).
- **Download date**: 2026-12-10
- **Reference year**: 2022. Shown as a sample survey (QUESTIONS.md Q150 = A).
- **Licence**: no reuse licence found on the portal (QUESTIONS.md Q17). Shown citing the source: Official Statistics
  Portal of Latvia, Central Statistical Bureau, Adult Education Survey 2022. **Raw files not versioned**:
  regenerate with `pipeline/download_csp_latvia_pia77.py`.
- **Files**:
  - `PIA77.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_OD/apsekojumi/pieaug_izgl/PIA77.px (745 bytes, SHA-256 3a647476752829a42e70390db83f277a7cbaaa001392c510afe77f5a23685e45)
  - `PIA77.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_OD/apsekojumi/pieaug_izgl/PIA77.px (POST, json-stat2) (3435 bytes, SHA-256 f21842cc4b0d97b835d46b646280727f590d315bc7f7ee37161d00b76cd8c38a)
  - `PIA77.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_OD/apsekojumi/pieaug_izgl/PIA77.px (804 bytes, SHA-256 3888e8b30aba3eb13eabcf40aceb187178d5971b60685c1aa7982328bce6f65a)
  - `PIA77.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_OD/apsekojumi/pieaug_izgl/PIA77.px (POST, json-stat2) (3725 bytes, SHA-256 79b19e597ec472678a4a84e8ade1d269006a67873b0bd5cb3adbc7af5560c362)
- Transform: `pipeline/transform_csp_latvia_pia77.py` -> `mother_tongue` and `language_at_home` at NUTS0 LV,
  NUTS2 LV00 and NUTS3.
