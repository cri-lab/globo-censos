# National Council election 2023 — official results (Statistical Office of the Slovak Republic)

- **Publisher**: Statistical Office of the Slovak Republic (ŠÚ SR), election server volby.statistics.sk, election to
  the National Council of the Slovak Republic of 30 September 2023
  (https://volby.statistics.sk/nrsr/nrsr2023/sk/subory_na_stiahnutie.html).
- **File**: https://volby.statistics.sk/nrsr/nrsr2023/files/NRSR2023_SK_csv.zip (226001043 bytes, SHA-256 c1188fa9ae3117fa608b028d2bbc1838369917fe17551863c83aaf366c98ff74); kept from it:
  - `NRSR2023_SK_tab03a.csv`: 1953 bytes, SHA-256 53a48342f14008941fd06ad7cf70a3de332336b80971841afc01ce92bc03a289
  - `NRSR2023_SK_tab03b.csv`: 18873 bytes, SHA-256 0b7eb63ffbac2c7e3f5c896ce403b3f6a253245e66e4a5ad370c03d55bbc3dac
  - `NRSR2023_SK_tab03e.csv`: 6009826 bytes, SHA-256 f560181346e002fbe287d5a34b5e20db09da85bfa9e93ea04026b1cce13ef887
  (tab03a: votes per party in Slovakia; tab03b: per region (kraj); tab03e: per municipality (obec), with the
  6-digit statistical municipality code, as in GISCO LAU 2024 `SK_<code>`).
- **Content**: final result. Votes cast abroad (postal votes, region 9 / municipality 599999 "Cudzina") are part of
  the national total but of no region or municipality.
- **Kind of source**: official election result.
- **Reference date**: election of 30 September 2023.
- **Download date**: 2026-12-10
- **Licence**: none stated on the election site; shown with citation ("Štatistický úrad Slovenskej republiky,
  volby.statistics.sk"); the CSVs are not versioned.
- **Reproduce**: `pipeline/download_statistics_sk_nrsr.py`, then `pipeline/transform_statistics_sk_nrsr.py`.
