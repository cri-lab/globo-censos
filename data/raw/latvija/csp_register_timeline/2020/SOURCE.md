# Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — population register statistics

- **API**: PxWeb, https://data.stat.gov.lv/api/v1/{en|lv}/OSP_PUB/POP/IR/<folder>/<table>; English (`en`) and Latvian (`lv`).
- **Download date**: 2026-12-07
- **Reference date**: 1 January 2020 (population at the beginning of the year; statistics based on the population
  register). Shown as "population register, 1 Jan 2020" (QUESTIONS.md Q11), never as a census.
- **Licence**: no reuse licence found on the portal (the terms page is rendered client-side and no licence statement
  could be retrieved; QUESTIONS.md Q17). Figures are shown citing the source: Official Statistics Portal of Latvia,
  Central Statistical Bureau. **Raw files not versioned** (CLAUDE.md): regenerate with
  `pipeline/download_csp_latvia.py`.
- **Tables** (for each: `<id>.meta.<lang>.json` = table metadata, `<id>.<lang>.json` = JSON-stat 2 extract with every
  territorial unit, year 2020, sex = total, unit = number):
  - `IRE031.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRE/IRE031 (3087 bytes, SHA-256 01b6b9fbdb0fcf5d495f23fd60e3677fa77ce39485db39c2f30622d7919dfb64)
  - `IRE031.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRE/IRE031 (POST, json-stat2) (9308 bytes, SHA-256 99773a7ab3b53f32f7d69a81d5d6bb34f7555ac91ddb266f37caeb12e38f218e)
  - `IRE031.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRE/IRE031 (2978 bytes, SHA-256 e67accaf7697fb4e65feeec8aae98758d1995849411970c2ac41d4b28888cfd3)
  - `IRE031.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRE/IRE031 (POST, json-stat2) (9284 bytes, SHA-256 179b7badb992765023e4bb526abcac30072908063fca6958760544a207013802)
  - `IRV031.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/IRV031 (66520 bytes, SHA-256 9160d6336593f4b01fae4ea5ba17b01000f028a67d12a7283bf44f826b5c3cb5)
  - `IRV031.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/IRV031 (POST, json-stat2) (196020 bytes, SHA-256 f248a5424e74e040a570036a89beca666917c9bffacc1ef3c8054de246a04e00)
  - `IRV031.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/IRV031 (62575 bytes, SHA-256 1b2aedc66c549782c04605195bef17e8430c130c04c8f4446f365b7da3299671)
  - `IRV031.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/IRV031 (POST, json-stat2) (192248 bytes, SHA-256 bb23ccb3d97e65c29e1b1d37890f67776a189982d672409c0ff6e159a654d4a8)
  - `IRV071.meta.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/IRV071 (66630 bytes, SHA-256 4f56a03fee9b2c0f328ca1faf6675028b50ec238a84aa04a87f949caeb3afe79)
  - `IRV071.en.json` — https://data.stat.gov.lv/api/v1/en/OSP_PUB/POP/IR/IRV/IRV071 (POST, json-stat2) (550085 bytes, SHA-256 936c73a5f70fe0d5968bfe29997da72d98bfa784ba696e8975c31475a09219a0)
  - `IRV071.meta.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/IRV071 (62656 bytes, SHA-256 f022b5f294a9712de7018f9de6bac160d542cda6ef78dffae646100958554b54)
  - `IRV071.lv.json` — https://data.stat.gov.lv/api/v1/lv/OSP_PUB/POP/IR/IRV/IRV071 (POST, json-stat2) (546231 bytes, SHA-256 419ee9ddedc9685eb9c6f024844f595f608a25253b019771c471b03ea2b1db44)
- **Variables used** (transform: `pipeline/transform_csp_latvia.py`):
  - IRE031 ethnicity -> `ethnicity` (9 named ethnicities + "Other ethnicities, including not selected and not
    indicated ethnicity", as published)
  - IRV031 citizenship -> `citizenship` (citizens of Latvia / non-citizens of Latvia / citizens of EU-27 countries
    excluding Latvia / other citizenship)
  - IRV071 country of birth -> `country_of_birth`. The published items are nested: Latvia + born abroad; born abroad =
    EU-27 (excl. Latvia) + other countries (excl. EU-27); the latter = United Kingdom + CIS + other countries; the
    remaining items (Lithuania, Estonia, Germany within the EU; Russia, Belarus within the CIS; Ukraine within "other
    countries") are partial breakdowns, not a partition, and are not used. Each region uses the finest complete
    partition published for it: Latvia, EU-27 excl. Latvia, United Kingdom, CIS, other countries; where any of the
    last three is suppressed ("…"), Latvia, EU-27 excl. Latvia, other countries (excl. EU-27).
- **Geography**: Latvia -> NUTS0 LV and NUTS2 LV00 (same territory); the statistical regions valid from 1 January
  2024 (LV00A Riga, LV00B Kurzeme, LV00C Vidzeme, LV009 Zemgale, LV005 Latgale = NUTS 2024 NUTS3 codes); the 7 State
  cities and the municipalities -> GISCO LAU 2024 (`LV_<code>`). Madona municipality was merged with Varakļāni
  municipality on 1 July 2025 (the 2020 table gives "Madona municipality (from 01.07.2025.)"); LAU 2024 still has
  both units, so they are 'no data' at municipality level (QUESTIONS.md Q17). Towns, neighbourhoods and the
  State cities inside municipalities (Jēkabpils, Ogre, Valmiera) are not used.
