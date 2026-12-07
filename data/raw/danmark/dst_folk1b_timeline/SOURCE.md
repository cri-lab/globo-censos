# DST (Statistics Denmark) — FOLK1B: Population at the first day of the quarter by region, sex, age and citizenship, older years

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: FOLK1B — Population at the first day of the quarter by region, sex, age and citizenship (https://www.statbank.dk/FOLK1B)
- **API**: https://api.statbank.dk/v1/data (POST, CSV with codes and labels, lang=en).
- **Selection**: periods 2008K1, 2009K1, 2010K1, 2011K1, 2012K1, 2013K1, 2014K1, 2015K1, 2016K1, 2017K1, 2018K1, 2019K1, 2020K1, 2021K1, 2022K1, 2023K1, 2024K1, 2025K1 (first quarter: 1 January), both sexes, all ages, every region (Denmark, regions, municipalities) and every citizenship.
- **1 January 2000** (first position of the timeline, QUESTIONS.md Q125; FOLK1B starts in 2008): discontinued
  table BEF2A — Population 1 January by region, sex, marital status, age and citizenship, 1979/1980-2006 (https://www.statbank.dk/BEF2A), periods 2000, 2001, 2002, 2003, 2004, 2005, 2006 (the baseline and the
  timeline years before 2008), region "000 All Denmark" only (its other regions are the counties and municipalities of
  before the 2007 reform), every category of STATSB, every other variable eliminated (totals): `BEF2A_<year>.csv`;
  the same with STATSB eliminated too (published total): `BEF2A_<year>_total.csv`.
- **Download date**: 2026-12-07
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest quarter comes from `../dst_folk1b/`.
- **Files** (SHA-256):
  - `FOLK1B_2008.csv` — 6899d4658aca94a832124e58097d4dd1feed1d9bc9c959fa61b9505f00153b22
  - `FOLK1B_2009.csv` — 841352f8487698dad2bc6f4866d783b67de62960fffe67a94b553e13aefa302b
  - `FOLK1B_2010.csv` — 9112da4c4b7b6ee987f30d0a12dcfe944cea508b9028dc2c99fb38a36c11521e
  - `FOLK1B_2011.csv` — ea2ea84b8203ee381176e89c4b311fffacd0684b005d03e25c52040e646e452c
  - `FOLK1B_2012.csv` — 78cf5585c8511c707bed024db0ee66f451a3b30b3fe1d37d598fc0c79a496d67
  - `FOLK1B_2013.csv` — 4ef716213853ebe1f764f204583c127883aee3c3fda64e0812efe9a9ba3aaf66
  - `FOLK1B_2014.csv` — 5a468e6136f07af0a4971ad53e40d59b629ebf19652d8a4c95032c3ba0500841
  - `FOLK1B_2015.csv` — 1f7d9220b3a777df2e2bdbccb01e448f4f248e787b3ae8da8052b9773077ab4b
  - `FOLK1B_2016.csv` — 9284500e869e83f1243b47ea434f6d3ffdb378cfea9bfab124763911726f5596
  - `FOLK1B_2017.csv` — 5b7173844457b9bb991f2c4e0489b6c576369ee2088a81b33e261c6879ffa011
  - `FOLK1B_2018.csv` — 084fca24129761502d326e3159b664752a65c74cd6063dc0772a12541c442563
  - `FOLK1B_2019.csv` — be70fb21ea3d24c64ea775b2366f37543af75f981c16340bf68e0b61f56a75ef
  - `FOLK1B_2020.csv` — 14512196fca558af46f71aba6c2521b0fa177faea8c04fdb37414f5c10c2eeb6
  - `FOLK1B_2021.csv` — ffea2c0a6965ece037f9817f6ff51f981d2198142b85606967be6f738c1b57b0
  - `FOLK1B_2022.csv` — 58523d3e7dcddc9eb13fe84d1f13b762f1a87c33624e6f6ee23073db9d6c279b
  - `FOLK1B_2023.csv` — acdbcd469d591183b2319af0ed0c3f58459d330dae8d98928e5c9cc502cff418
  - `FOLK1B_2024.csv` — 9fdbce0440f96a415749a0718496343f1f2ebeac2b91da6e1d8bf1f25bcfd3f2
  - `FOLK1B_2025.csv` — c81ebdc03b3cc2290c8632d69a91a5a1af3d1ef8b03c08cbc4f108175df08250
  - `BEF2A_2000.csv` — 5482bce6018308899febabde12c299d559f8dbe4c707b611a1eedc9bdc28af27
  - `BEF2A_2000_total.csv` — e5a932d9b72d85d76fb3efeb1242d92f127e31fa281311c0d67ef7879d5c830d
  - `BEF2A_2001.csv` — 91b4fa80479abe6956f9a88c5ed905be24cee9ed731bfc910520e7568a51dc4d
  - `BEF2A_2001_total.csv` — 1da77d3f7d0a753cdcbb698e77cf979c944f4abddc5cfb64683c76a485628bfc
  - `BEF2A_2002.csv` — 11dbdda9d635c1a53c30b64c9adb3111ab99a9c93091439d2c59c88ee99380c5
  - `BEF2A_2002_total.csv` — 3a126b045e6b5482a12dcf5dc39d32ba8515291b09b83866d8996aa6c4276760
  - `BEF2A_2003.csv` — 968d021b31f83ceffcc316310de090451a6eabe775325cab962a9731e561cc0f
  - `BEF2A_2003_total.csv` — 27afeed91a5b4a644c77d94a621fd7655005eddf0bba8945887c0520fc8d1fee
  - `BEF2A_2004.csv` — 6058a56525b4719592a407d5f6e7242d5beeb98a32909b8e4705f9a9bdbd1221
  - `BEF2A_2004_total.csv` — 2aec94f6bebae1afc9e447f68c53ffab088c5bd49d946701b091d9c80ccdf246
  - `BEF2A_2005.csv` — e92e388384654358d7affccdbe5c4aa18c60eed499253e8013284523f92a38bb
  - `BEF2A_2005_total.csv` — e7c7e84b3220388d1c8628b5c8a03d6d8ccf5784c1476db4444da1a3f010b957
  - `BEF2A_2006.csv` — 39b5c38ee966dbb44e47e1504a65da0d84b6fe8d0b08e2ef8fdf7a0e6ffcae01
  - `BEF2A_2006_total.csv` — a567f62f6edc9668fb3d5dce8bd6e797871ce807a566da4f15d1e029616d4342
