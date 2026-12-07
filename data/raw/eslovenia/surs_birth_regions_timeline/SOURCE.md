# SURS — population by country of birth and statistical region, 2011-2021 (SiStat 05E4021S)

- **Table**: 05E4021S "Population by region/country of birth and sex, statistical regions, Slovenia, multiannually"
  (dimension "Country of first residence"; Slovenian: "država prvega prebivališča").
- **API**: SURS SiStat PxWeb v1, https://pxweb.stat.si/SiStatData/api/v1/{en|sl}/Data/05E4021S.px; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2).
- **Download date**: 2026-12-07
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference dates**: 1 January of each year (table note: "As of 1.1."): the register-based censuses of 2011, 2015,
  2018 and 2021. Shown as "census" with their year (QUESTIONS.md Q11).
- **Definition** (SURS methodological explanations, https://www.stat.si/statweb/File/DocSysFile/8033): "First
  residence is the country (Slovenia or foreign country) in which the mother of the person had her residence when
  the person was born"; this is how SURS publishes the country of birth of the register-based censuses.
- **Extract**: every year, sex = "Sex - TOTAL", every country (group) of first residence, Slovenia and the 12
  statistical regions (NUTS 3, table note).
- **Files** (versioned; regenerate with `pipeline/download_surs_birth_regions_timeline.py`):
  - `05E4021S.meta.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E4021S.px (1121 bytes, SHA-256 d344086c92ff352e2808a657efd91f0d5d277a137871a17ad12ba9344f40c81a)
  - `05E4021S.en.json` — https://pxweb.stat.si/SiStatData/api/v1/en/Data/05E4021S.px (POST, json-stat2) (4879 bytes, SHA-256 0ab0c3d6ec1cc0024825a486c77c5e4b2e01347e8f460cfe3003c73c28d0dc19)
  - `05E4021S.meta.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E4021S.px (1135 bytes, SHA-256 39e07972bc06371c42418518e90142f35c283d3c2531ba73dddb4907b9e06da6)
  - `05E4021S.sl.json` — https://pxweb.stat.si/SiStatData/api/v1/sl/Data/05E4021S.px (POST, json-stat2) (4881 bytes, SHA-256 ada98ecf5327fa2839cec1c887581ffdb12426c6c6a0fa69c823c3798dff58bb)
- **Variable used** (transform: `pipeline/transform_surs_slovenia_birth_regions_timeline.py`): country of first
  residence -> `country_of_birth`, statistical regions (NUTS 3) and Slovenia (NUTS 0), years before 2021 only (2021
  is on the map from the Census 2021 hub, with every country). The totals ("TOTAL", "Foreign country of first
  residence - TOTAL", "FORMER YUGOSLAV COUNTRIES") are not categories.
