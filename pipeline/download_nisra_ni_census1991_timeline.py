"""Download two Northern Ireland 1991 Census tables (NISRA) for the first position of the timeline (QUESTIONS.md Q125):
religion and country of birth.

  1991-census-table-religion-and-gender-by-area.csv
      "Religion and Gender by Geographic Area": Roman Catholic, Presbyterian, Church of Ireland, Methodist, Other
      Denomination, None, Not Stated, by ward, Local Government District (26 districts of 1973-2015) and Northern
      Ireland.
  1991-census-table-visitors-and-country-of-birth-by-sex-and-marital-status.csv
      "Population by sex, marital status, country of birth and whether visitor to Northern Ireland": residents and
      visitors by Northern Ireland, Great Britain, Republic of Ireland, Commonwealth countries, Other countries and at
      sea, Birthplace not stated; District Council to Northern Ireland.

Great Britain asked no religion question in 1991, and its country of birth is already in uk/nomis_census1991_timeline.
Open Government Licence v3.0 (NISRA); small files, versioned.

Usage: python download_nisra_ni_census1991_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.nisra.gov.uk/publications/1991-census-tables"
BASE = "https://www.nisra.gov.uk/files/nisra/publications"
OUT_DIR = schema.RAW_DIR / "uk" / "nisra_census1991_timeline"
HEADERS = {"User-Agent": "census-globe-pipeline"}
FILES = ["1991-census-table-religion-and-gender-by-area.csv",
         "1991-census-table-visitors-and-country-of-birth-by-sex-and-marital-status.csv"]

SOURCE_MD = """# NISRA — 1991 Census (Northern Ireland): religion, country of birth

- **Publisher**: Northern Ireland Statistics and Research Agency (NISRA), Census Office; 1991 Census tables
  republished as CSV on the NISRA website.
- **Page**: {page}
- **Download date**: {date}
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
{files}
- **Transform**: `pipeline/transform_nisra_ni_census1991_timeline.py` ->
  `data/processed/uk_nisra_census1991_timeline.csv`.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FILES:
        url = f"{BASE}/{name}"
        r = requests.get(url, headers=HEADERS, timeout=120)
        r.raise_for_status()
        if not r.content.startswith((b"Northern Ireland", b'"Population')):
            raise ValueError(f"{name}: unexpected content")
        (OUT_DIR / name).write_bytes(r.content)
        lines.append(f"  - `{name}` — {url} ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(name, len(r.content), "bytes")
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(page=PAGE, date=dt.date.today().isoformat(),
                                                        files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
