# UK boundaries — ONS Open Geography Portal

- **Publisher**: Office for National Statistics, Open Geography Portal (https://geoportal.statistics.gov.uk/),
  ArcGIS REST feature services of the ONSGeography_data account.
- **Layers**:
  - Local Authority Districts (May 2023) Boundaries UK BGC (V2): https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Local_Authority_Districts_May_2023_UK_BGC_V2/FeatureServer/0 (361 records)
  - International Territorial Level 1 (January 2021) Boundaries UK BGC: https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/International_Territorial_Level_1_January_2021_UK_BGC_2022/FeatureServer/0 (12 records)
  - Countries (December 2023) Boundaries UK BGC: https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Countries_December_2023_Boundaries_UK_BGC/FeatureServer/0 (4 records)
  - Counties and Unitary Authorities (December 2023) Boundaries UK BGC: https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Counties_and_Unitary_Authorities_December_2023_Boundaries_UK_BGC/FeatureServer/0 (218 records)
  - Local Authority District to County (December 2023) Lookup in England: https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/LAD23_CTY23_EN_LU/FeatureServer/0 (233 records)
  - Local Authority District (April 2023) to LAU1 to ITL3 to ITL2 to ITL1 (January 2021) Lookup in the UK: https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/LAD23_LAU121_ITL321_ITL221_ITL121_UK_LU/FeatureServer/0 (388 records)
- **Download date**: 2026-12-06
- **Licence**: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
  Attribution: "Source: Office for National Statistics licensed under the Open Government Licence v.3.0.
  Contains OS data © Crown copyright and database right 2026." (Northern Ireland LGD geometry: also
  © Crown copyright, LPS/OSNI, reproduced by ONS under the same terms.)
- **Why "May 2023"**: QUESTIONS.md Q25 (answered 2026-11-20) chose the local authorities as of April 2023
  (the geography of the Census 2021 tables on Nomis). ONS publishes no "April 2023" boundary file; the May 2023
  release has the same LAD23 code set (checked against the Nomis codes by the transform).
- **Format**: GeoJSON (EPSG:4326) from `query?where=1=1&outFields=*&outSR=4326&f=geojson`, paged by
  `resultOffset`; the lookup is the same query without geometry (JSON attributes).
- **Files** (not versioned, ~32 MB; regenerate with `pipeline/download_boundaries_uk.py`):
  - `LAD_MAY_2023_UK_BGC.geojson` (19227134 bytes, SHA-256 abd8e9528a1e0c81427405b5b5f5663c71924201f4fa10ebecd93b46b301d5a8)
  - `ITL1_JAN_2021_UK_BGC.geojson` (12712548 bytes, SHA-256 8fe59e8dc34f55a948e05eb63c5e7af95eaea58b31fb2135c88316f1385fbd05)
  - `CTRY_DEC_2023_UK_BGC.geojson` (12107084 bytes, SHA-256 3ee32745c7532797d38cc1ed7b251f62d5557f6ff04bccc2842fb7240c9ef1c3)
  - `CTYUA_DEC_2023_UK_BGC.geojson` (17295726 bytes, SHA-256 6a0f2f86a371e82cf01cefb171591f04b5aa1ed2c9320c055896f7083d099a21)
  - `LAD23_CTY23_EN_LU.json` (25163 bytes, SHA-256 8e3a7257b964deb9d0222bb6a626b8ded0fa524ec69d6669c59d4a6d8121b8d5)
  - `LAD23_LAU121_ITL321_ITL221_ITL121_UK_LU.json` (103271 bytes, SHA-256 d32a536b0b95bc4f95bfdacb765636aa191816a259b98bc7f6b64655bbb76f89)
- **Transform**: `pipeline/transform_boundaries_uk.py` -> `data/boundaries/UKLAD2023.*`, `data/boundaries/UKITL2021.*`,
  `data/boundaries/UKCTRY2023.*`; `pipeline/transform_boundaries_uk_counties.py` -> `data/boundaries/UKCTY2023.*`
  (the 21 two-tier counties, QUESTIONS.md Q85).
