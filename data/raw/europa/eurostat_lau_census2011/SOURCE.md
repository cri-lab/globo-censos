# Eurostat — LAU 2 units of the 2011 census round and their NUTS 2010 regions

- **URL**: https://ec.europa.eu/eurostat/documents/345175/501971/EU-28_2011_Census.xlsx
- **Page**: https://ec.europa.eu/eurostat/web/nuts/local-administrative-units
- **Download date**: 2026-12-10
- **Licence**: Eurostat — free reuse with acknowledgement of the source (https://ec.europa.eu/eurostat/about-us/policies/copyright).
- **Reference date**: LAU units of the 2011 population and housing census, matched to NUTS 2010.
- **Content**: one sheet per country (EU-28) with columns `NUTS_3`, `LAU1_CODE`, `LAU2_CODE`, `NAME_1`, `NAME_2_LAT`,
  `DEGURBA`, … (one row per LAU 2 unit).
- **Use**: membership of historic units drawn from today's LAU 2024 polygons —
  `pipeline/historic_members_si.py` (Slovenian statistical regions before 2015 -> `data/boundaries/sources/si_hist_lau2024.csv`).
- **Not versioned** (~8 MB, like the LAU 2024 table): regenerate with `pipeline/historic_members_si.py` (downloads it when missing).
