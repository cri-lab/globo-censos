# BHAS — Census of Population, Households and Dwellings in Bosnia and Herzegovina 2013, Book 2 (ethnicity, religion, mother tongue) and Book 8 (migrations)

- **URL**: https://www.popis.gov.ba/popis2013/doc/KnjigaN/BOS/<table>.xlsx, where N is the book (2 or 8) (Bosnian/English edition; listed at https://www.popis.gov.ba/popis2013/knjige.php?id=2)
- **Download date**: 2026-12-06
- **Licence**: not stated on the download page (Agency for Statistics of Bosnia and Herzegovina, BHAS).
  Shown citing the source; permission to be requested before launch (Phase 7).
- **Raw files not versioned** (licence not stated; CLAUDE.md "Año y procedencia"): regenerate with
  `pipeline/download_bhas.py`. Earlier commits of this repository still contain them.
- **Reference year**: 2013 (census reference date 15 October 2013; results published 30 June 2016).
  The Republika Srpska authorities did not accept the methodology used to process the published results.
- **Tables**:
  - `K2_T1_B.xlsx`: ethnicity/national affiliation, detailed classification, BiH (48152 bytes, SHA-256 0cf10169e8c97c1c616a4c51687277adce55bf744cc301732f6b19173b0c3200)
  - `K2_T2_B.xlsx`: ethnicity/national affiliation and sex, by entity and canton (17482 bytes, SHA-256 d9edb14147227bc0470416e3125bdb503033caa210b1855ec0bc2d3f9b4dcf21)
  - `K2_T2-1_B.xlsx`: ethnicity/national affiliation, by municipality (73047 bytes, SHA-256 fe161467759b0993f5505daab38bbffa4eff6c4b914560edfa729b683c0517ec)
  - `K2_T5_B.xlsx`: religion and sex, by entity and canton (16952 bytes, SHA-256 b25b86b916ada4146a2adf64ff515963496641613060c47f39b90d1e4ea42486)
  - `K2_T5-1_B.xlsx`: religion, by municipality (73653 bytes, SHA-256 01b0494eaa9dcd4dac35117138ba1e0d9f54496f4848629c00c384221e8e4733)
  - `K2_T6_B.xlsx`: mother tongue and sex, by entity and canton (15103 bytes, SHA-256 e754637edde99c44f47f0018b402885d0e1a00a1a06142b9eeeec6bfaf2e77f6)
  - `K2_T6-1_B.xlsx`: mother tongue, by municipality (67321 bytes, SHA-256 bdc541c9302ac8152ed5029729bf5df7ac714a213cb1a7f8b8c15e55ea29f3ce)
  - `K8_T5_B.xlsx`: population by mother's residence at the time of the person's birth and sex, by entity (Book 8, Migrations) (16007 bytes, SHA-256 4c9741a559b485056ef72ca2113f6d147e82951c718bdf1b392f13095b65001f)
  - `K8_T10_B.xlsx`: foreign citizens by citizenship and sex, BiH and entities (Book 8, Migrations) (12091 bytes, SHA-256 feebf3a3902a607e5f716257e60d44add7b0b5034b02f72d3cd269c8f0877ed0)
- **Labels**: bilingual as published (Bosnian, then English). The census was also published in Croatian and
  Serbian editions with the same English labels; `category` keeps the Bosnian-edition label (Q13).
- **Geography**: BiH (NUTS0 BA), entities and Brčko District (NUTS2 BA01 Federation of BiH, BA02 Republika Srpska,
  BA03 Brčko District), cantons of the Federation and municipalities (not used yet: no geometry).
- **Use**: `pipeline/transform_bhas_bih.py` -> `data/processed/bih_bhas_census2013.csv` (rows "Total" of the
  entity/canton tables K2_T2, K2_T5, K2_T6 and of the entity table K8_T5).
- **Place of birth (K8_T5)**: the census defines the place of birth as the mother's place of residence at the time
  of the person's birth. Categories as published: Republika Srpska, Brčko District, the ten cantons of the
  Federation (its "Total" column is a subtotal and is not used), "B&H - unknown municipality/settlement", "Other
  country" and "Unknown".
- **Foreign citizens (K8_T10)**: foreign citizens only (30 408 in BiH), by citizenship (ten European countries,
  "other European countries", "countries out of Europe", "unknown"). The census tables give no count of citizens of
  Bosnia and Herzegovina, so it is shown as a "foreign residents only" variant (QUESTIONS.md Q82, answered
  2026-12-06); citizens of BiH are never derived from another table.
