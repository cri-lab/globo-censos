# NISRA — 1991 Census (Northern Ireland): religion, country of birth

- **Publisher**: Northern Ireland Statistics and Research Agency (NISRA), Census Office; 1991 Census tables
  republished as CSV on the NISRA website.
- **Page**: https://www.nisra.gov.uk/publications/1991-census-tables
- **Download date**: 2026-12-08
- **Licence**: Open Government Licence v3.0 (https://www.nisra.gov.uk/crown-copyright). Attribution: "Source: NISRA,
  1991 Census". Raw files versioned.
- **Reference date**: census day, 21 April 1991.
- **Tables**:
  - "Religion and Gender by Geographic Area" (ward, Local Government District, Northern Ireland): persons by Roman
    Catholic, Presbyterian, Church of Ireland, Methodist, Other Denomination, None, Not Stated.
  - "Population by sex, marital status, country of birth and whether visitor to Northern Ireland" (District Council to
    Northern Ireland): rows "Resident in Northern Ireland" (used) and "Visitor to Northern Ireland" (not used), by
    Northern Ireland, Great Britain, Republic of Ireland, Commonwealth countries, Other countries and at sea,
    Birthplace not stated.
- **Use**: Northern Ireland as a whole at the first position of the timeline (QUESTIONS.md Q125). The 26 districts
  of 1991 are not today's 11, so they are not used.
- **Files**:
  - `1991-census-table-religion-and-gender-by-area.csv` — https://www.nisra.gov.uk/files/nisra/publications/1991-census-table-religion-and-gender-by-area.csv (66854 bytes, SHA-256 9e5433dce1067da4e84d9fd93ce32835f97af27fa8326f48b34b1d7b1f86527c)
  - `1991-census-table-visitors-and-country-of-birth-by-sex-and-marital-status.csv` — https://www.nisra.gov.uk/files/nisra/publications/1991-census-table-visitors-and-country-of-birth-by-sex-and-marital-status.csv (38511 bytes, SHA-256 49c41efb6359985d0bf380cf9d696bca681bac3c83edd61473777d9337c2de8e)
- **Transform**: `pipeline/transform_nisra_ni_census1991_timeline.py` ->
  `data/processed/uk_nisra_census1991_timeline.csv`.
