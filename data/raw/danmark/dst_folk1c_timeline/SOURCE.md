# DST (Statistics Denmark) — FOLK1C: Population at the first day of the quarter by region, sex, age (5 years age groups), ancestry and country of origin, older years

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: FOLK1C — Population at the first day of the quarter by region, sex, age (5 years age groups), ancestry and country of origin (https://www.statbank.dk/FOLK1C)
- **API**: https://api.statbank.dk/v1/data (POST, CSV with codes and labels, lang=en).
- **Selection**: periods 2008K1, 2009K1, 2010K1, 2011K1, 2012K1, 2013K1, 2014K1, 2015K1, 2016K1, 2017K1, 2018K1, 2019K1, 2020K1, 2021K1, 2022K1, 2023K1, 2024K1, 2025K1 (first quarter: 1 January), both sexes, all ages, all ancestries, every region (Denmark, regions, municipalities) and every country of origin.
- **1 January 2000** (first position of the timeline, QUESTIONS.md Q125; FOLK1C starts in 2008): discontinued
  table BEF3 — Population 1 January by region, age, sex, ancestry, citizenship and country of origin, 1979/1980-2006 (https://www.statbank.dk/BEF3), periods 2000, 2001, 2002, 2003, 2004, 2005, 2006 (the baseline and the
  timeline years before 2008), region "000 All Denmark" only (its other regions are the counties and municipalities of
  before the 2007 reform), every category of IELAND, every other variable eliminated (totals): `BEF3_<year>.csv`;
  the same with IELAND eliminated too (published total): `BEF3_<year>_total.csv`.
- **Download date**: 2026-12-07
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest quarter comes from `../dst_folk1c/`.
- **Files** (SHA-256):
  - `FOLK1C_2008.csv` — 63b8d47531ae33e4f04c154109e55a4df4b779cd4b7cb9cad97974dc6e542d3f
  - `FOLK1C_2009.csv` — c177233b07a7d45f456e58b205127c799f72fb86e92b4aaefdd1700882cb9c21
  - `FOLK1C_2010.csv` — f4a7936bb83cb260b945e992a3f0121abc8bf1d5ead7d57477185911918755e6
  - `FOLK1C_2011.csv` — 50008ec364551e2d67beb0fda80e5489c51a275e6ca852263bcffd647bb943d0
  - `FOLK1C_2012.csv` — e945eb40a3bcc121808234658c503aaafeccc74ad93a1f8c3da2fcec14dc67e8
  - `FOLK1C_2013.csv` — 6f5e90daf6182ac28be83cd4c9765676529db15f0da309688ec66381c95fed18
  - `FOLK1C_2014.csv` — c4577ae070577e472e0a3152ebabe8e3c83c63275305dd58465c7f14bbef1d12
  - `FOLK1C_2015.csv` — 22e3caedd5793a7ae9489b8f069a37673153dea4d3a73b19d448720963b69d63
  - `FOLK1C_2016.csv` — a99c143facb7edc3a550f155e729400570a0a2f23e03447d2f9e3b955ca8945f
  - `FOLK1C_2017.csv` — 341bf08e370983425daba74fc9ab2abb3336b474fcef2f2478326b53f1efacda
  - `FOLK1C_2018.csv` — dc6e78ec4fb49aa7ed54ace14433021ea1405c68cb384977ca60ffe6da762bc4
  - `FOLK1C_2019.csv` — dbe2f006cdce68e9af1934211b77e6897cb7fe7dc3bc0484b72790a192a44ea3
  - `FOLK1C_2020.csv` — 6da845c6af5d36be4de460262b215d3dc81411f5abbf5893699719f8758555b8
  - `FOLK1C_2021.csv` — 320da62f3f2107a38e482a92c3badf003303b2aa1d16b708e1b6d5278319e829
  - `FOLK1C_2022.csv` — 434b72b1c679f5ffae763bd973c34e4c527f470e10e410acbd68b156da1cec41
  - `FOLK1C_2023.csv` — 0f8660897cd441a0c97e3ab86cf9873cf59239a6144cb6157978174317f0cbcc
  - `FOLK1C_2024.csv` — 93933bc40a3ef5c8f897aa410d26126219ea5c6c2ed84b9567786c3cf29def13
  - `FOLK1C_2025.csv` — 5626f1c3cf35511430b853746898d5491d30d3786544143af7a5716b8124f080
  - `BEF3_2000.csv` — befa7e51583bbbdc68daa5fe7ef09cd89e11807dc54adf207d5954b384f11f1d
  - `BEF3_2000_total.csv` — e5a932d9b72d85d76fb3efeb1242d92f127e31fa281311c0d67ef7879d5c830d
  - `BEF3_2001.csv` — cf688402c37b38668a1457e9d8af85e127514ac71dbbd14dec7508f5e441ee8f
  - `BEF3_2001_total.csv` — 1da77d3f7d0a753cdcbb698e77cf979c944f4abddc5cfb64683c76a485628bfc
  - `BEF3_2002.csv` — 2eeb114de0a68c76eb2a0347b68b24fcd9246b641f0bcb5ce89f3eb875acedcd
  - `BEF3_2002_total.csv` — 3a126b045e6b5482a12dcf5dc39d32ba8515291b09b83866d8996aa6c4276760
  - `BEF3_2003.csv` — 58d67e63a7cd24d0810254e2518e0c1b3e201bb9fe113cfca91aa2bb688358f0
  - `BEF3_2003_total.csv` — 27afeed91a5b4a644c77d94a621fd7655005eddf0bba8945887c0520fc8d1fee
  - `BEF3_2004.csv` — 085ee9cbb6d3585e21a2413e730d3ab2432eaadadeb1e7c8345982cf0a770e8b
  - `BEF3_2004_total.csv` — 2aec94f6bebae1afc9e447f68c53ffab088c5bd49d946701b091d9c80ccdf246
  - `BEF3_2005.csv` — 3334b8990a2847c85ebd2afeb6a47c5b88ff366be1c30bc8fe81d2aa52fa9395
  - `BEF3_2005_total.csv` — e7c7e84b3220388d1c8628b5c8a03d6d8ccf5784c1476db4444da1a3f010b957
  - `BEF3_2006.csv` — 2d84a9a1ac464408f154bf320c078198e6df99768dae7af4e6a822ae3982b0c6
  - `BEF3_2006_total.csv` — a567f62f6edc9668fb3d5dce8bd6e797871ce807a566da4f15d1e029616d4342
