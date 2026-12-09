# ISTAT — L'uso della lingua italiana, dei dialetti e delle lingue straniere, anno 2024

- **Publisher**: Istituto Nazionale di Statistica (ISTAT), statistical report published 27 January 2026
  (https://www.istat.it/comunicato-stampa/luso-della-lingua-italiana-dei-dialetti-e-delle-lingue-straniere-anno-2024/).
- **File**: `Tavole_Report_lingue-e-dialetti.xlsx` (https://www.istat.it/wp-content/uploads/2026/01/Tavole_Report_lingue-e-dialetti.xlsx); 269569 bytes, SHA-256 210ca95fd337bb3c5297498e2c3e4aa8ecb091b5770ea014e4ef52500e3d9cd7.
- **Survey**: multipurpose household survey "I cittadini e il tempo libero" 2024 (sample survey; estimates).
  Universe: persons aged 6 and over living in Italy.
- **Tables used**:
  - Tavola 3 / 3 (segue): persons aged 6+ by language usually spoken in the family ("In famiglia"): "Solo o
    prevalentemente italiano", "Solo o prevalentemente dialetto", "Sia italiano che dialetto", "Altra lingua";
    per 100 persons with the same characteristics and in thousands; by region and the autonomous provinces of
    Bolzano/Bozen and Trento, and Italy.
  - Tavola 10 / 10 (segue): persons aged 6+ by mother tongue ("Lingua madre"): "Italiano", "Altra lingua"; same
    geography.
  The published percentages do not add up to 100 (non-response is not published); the remainder is kept as
  "Not stated (100 % minus the published shares)", without a count.
- **Reference year**: 2024.
- **Download date**: 2026-12-09
- **Licence**: Creative Commons Attribution 4.0 (CC BY 4.0), per ISTAT's legal notes (https://www.istat.it/note-legali/).
- **Reproduce**: `pipeline/download_istat_lingue.py`, then `pipeline/transform_istat_lingue.py` →
  `data/processed/europa_istat_lingue2024.csv`.
