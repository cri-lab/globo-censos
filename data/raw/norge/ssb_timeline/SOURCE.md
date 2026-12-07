# SSB (Statistics Norway) — population by citizenship, older years

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank and KLASS.
- **Tables** (PxWeb v0, https://data.ssb.no/api/v0/en/table/<table>, POST query, json-stat2, English edition):
  - 11366 — Population, by citizenship (M) (https://www.ssb.no/en/statbank/table/11366/): every region (country,
    counties, municipalities, historical codes included), every citizenship, contents "Persons", years 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025.
  - 05196 — Population, by sex, age and citizenship (https://www.ssb.no/en/statbank/table/05196/): whole country,
    every citizenship (the total "999" included), sex and age eliminated (both sexes, all ages), years 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015.
- **KLASS** (https://www.ssb.no/en/klass/): code changes of the classification of municipalities (131) from 2 January
  of each year of 11366 to 2024-01-01 (`klass_131_changes_<year>.json`, raw answer of
  https://data.ssb.no/api/klass/v1/classifications/131/changes?from=<year>-01-02&to=2024-01-02; "to" is exclusive).
- **Download date**: 2026-12-07
- **Reference date**: 1 January of each year (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 2000 = its first position, Q125); the newest year comes
  from `../ssb/`.
- **Files** (SHA-256):
  - `11366.meta.json` — b204b89eed1b504119b0c4dd50993c0c83401d2318f291930e2370689cd4389d
  - `05196.meta.json` — 3bb9460125e44e0f1f687cd3296870587f07ffc354f9c2f61961f90da04289cb
  - `11366_2016.json` — 6afdd7d994289aefc35da0b8c2b847ed32e8e28cdd87099726c6f782a5bf8638
  - `11366_2017.json` — 9d75f78c9f829cbec483af5456cc4be6798d83f3dfb0d3a84832eb7561064bb7
  - `11366_2018.json` — 8ea974134ccfdc2bda8c120fd843edfb59dbcfdd85bd54b16b2bdb202a886723
  - `11366_2019.json` — 0f379925794a88967cc4b5abe3cf62100e0a949a7968bfe0a9d6db22f31ab64b
  - `11366_2020.json` — 7f826d3996a8711042af0d574f3df77724be596d1dc293d25e77a5f88fcdd481
  - `11366_2021.json` — 50a0be2a1481460a5288e31cc4f17192384580cb90f02766f662b2578e96924a
  - `11366_2022.json` — d8aa7546bad71bd6b246fdaca25e1dfeb4f2b26100e129ba5679bae0a4ac7e6f
  - `11366_2023.json` — aeae3744cbb5f7a1645f6c7be44332bd3f74075f23fa005398a9f52de62d4916
  - `11366_2024.json` — 9a86dddd33b346ca487f89e161df41af8d82b3d3e8deebca551d1ec595f181b2
  - `11366_2025.json` — c45388fb3e56d0961096d473b518d17100959ddfd0b816b76a0d4d99857296fb
  - `05196_2000.json` — a583c7446105a062aa546c8358781babb904ed3a7dfc9ebe68a45a796434f509
  - `05196_2001.json` — 124da0665c892825dbbaa4d804280bfb63d8f9d774cac8288e439f327fbd83cf
  - `05196_2002.json` — c500c2cec8a38cbcebe94494604d4be56b974c1e824a1fa38907b56027976c6f
  - `05196_2003.json` — a8e3f48a46093b251379a7c1af495dabf707eadfb03211b631384257b33f9706
  - `05196_2004.json` — 83859654b36ec2732b3cc4d4742adacbc3003b8b518698d35691e062714688a5
  - `05196_2005.json` — b50170ca8d0640ee7e6ee458ad950a31197e9fe60c750f4d4414afe363a79e11
  - `05196_2006.json` — 71d63b2a2a4ea8bc5847f864dd9e88466cde0eb9bdda9f0b0ce2a413a4ef5d02
  - `05196_2007.json` — e756648732ee2c24e0226380ec4af698854561fb24337d36e0045fd87b5124a5
  - `05196_2008.json` — 93e2d284392fde9119e1d4a5c44ea338139e1eb2f47b54c220e8c6f9021c8f4c
  - `05196_2009.json` — bf9c36496c4dc5e67b43a13619c3a2f413e85446523c76b9dc0171705e4ef43d
  - `05196_2010.json` — 339e40036ae6d1b7ed42eb8c86d9f7301c920a11ec3c0fbdf46a1203fed9af4a
  - `05196_2011.json` — 16376725d4096dd85dee421fe926d043635feaf853117c20a139aead4cbbad48
  - `05196_2012.json` — 8a3e89f64e06083918a6861b1d0bcf56dcfcbf39e6d4d3b8ab689b09bc6c09c8
  - `05196_2013.json` — d61b8b6fc0b8528906057777bd4281d2eb1f783da87d5aa2bd88cf61d484caf8
  - `05196_2014.json` — 409e45236b562bda3afb1e5b95bc9b1bee84d53233ad9a4dc8b30884d4ed8245
  - `05196_2015.json` — 8c3dae6242da0984398271ae499dae761c7638a869a3093b3562929fa097baeb
  - `klass_131_changes_2016.json` — d724e624c8561fdb88d929298a52ee39f42c3039efe44b0adec4747c7ad3bb1c
  - `klass_131_changes_2017.json` — d3b385420f3bbddf5813b691b4a5d82c65b30768d1b6f42e886e1fd20f1faaac
  - `klass_131_changes_2018.json` — f140c11d23f0b3f940610178e0131906ccb91b334aeb476cdc776c5a3bf004cc
  - `klass_131_changes_2019.json` — 767699754134e126ed6974475ecbf34a3ea1af4f72a120508d14e08c07c1dfb1
  - `klass_131_changes_2020.json` — d2fcc0c16748671b0a2c6ca9f8a9e24a2d9a8b95656b70cbdf34d57c3810884c
  - `klass_131_changes_2021.json` — d2fcc0c16748671b0a2c6ca9f8a9e24a2d9a8b95656b70cbdf34d57c3810884c
  - `klass_131_changes_2022.json` — 091d1d30941d8b6ce56f6f757a4ab45cb50bad52a813d9aca3e74c77e011b587
  - `klass_131_changes_2023.json` — 848c2f4a6c75a62d698f8bf3b91fd35d014caa8f068f2cb003b917bf38d46bdb
  - `klass_131_changes_2024.json` — 96e362514925dcbeda154c71dda877033ed1cccca0506d6bb8b311b308071532
  - `klass_131_changes_2025.json` — ce94b85ea2cf4fe8590f45df52d1b6051a4cef8ef54c0524c34aa8a1bd95ff9c
- **Reproduce**: `pipeline/download_ssb_norway_timeline.py` + `pipeline/transform_ssb_norway_timeline.py`.
