# ČSÚ — municipalities and their kraj on the census days of 2001 and 2011 (iSMS code-list relation)

- **Publisher**: Český statistický úřad (ČSÚ), Statistický metainformační systém (iSMS), relation between code list 43
  "Obec a vojenský újezd" (CISOB) and code list 100 "Kraj" (KRAJ_NUTS), relation id 100_1250
  (page https://apl2.czso.cz/iSMS/cisdata.jsp?kodcis=43).
- **URLs** (CSV export, the relation valid on the given day):
  - `obec_kraj_01-03-2001.csv`: https://apl.czso.cz/iSMS/do_cis_export?kodcis=43&typdat=1&cisvaz=100_1250&datpohl=01.03.2001&cisjaz=203&format=2&separator=,
  - `obec_kraj_26-03-2011.csv`: https://apl.czso.cz/iSMS/do_cis_export?kodcis=43&typdat=1&cisvaz=100_1250&datpohl=26.03.2011&cisjaz=203&format=2&separator=,
- **Download date**: 2026-12-10
- **Licence**: ČSÚ code lists are public classifications published for free reuse with acknowledgement of the source
  (ČSÚ terms of use, https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu).
- **Reference dates**: 1 March 2001 (census 2001: 6 258 municipalities and military areas) and 26 March 2011 (census
  2011: 6 251).
- **Columns**: kodjaz, typvaz, akrcis1, kodcis1, chodnota1 (municipality code = LAU code), text1 (name), akrcis2,
  kodcis2, chodnota2 (kraj code), text2 (kraj name).
- **Use**: `pipeline/historic_members_cz.py` (historic units CZ-HIST-2001-CZ063/CZ064 ->
  `data/boundaries/sources/cz_hist_lau2024.csv`, and the share of people concerned by the later kraj changes, read by
  `pipeline/transform_czso_czechia_census2001_timeline.py` and `pipeline/transform_czso_census2011_timeline.py`).
