r"""Download ISTAT "L'uso della lingua italiana, dei dialetti e delle lingue straniere - Anno 2024" (tables).

Survey "I cittadini e il tempo libero" 2024, residents aged 6 and over, published 27 January 2026. Tables 3 (language
usually spoken in the family) and 10 (mother tongue), by region and autonomous province, feed the language mode of
Italy (transform_istat_lingue.py). Licence: CC BY 4.0 (ISTAT legal notes).

Writes  data/raw/italia/istat_lingue2024/Tavole_Report_lingue-e-dialetti.xlsx + SOURCE.md

Usage:
  .venv\Scripts\python.exe pipeline/download_istat_lingue.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "italia" / "istat_lingue2024"
URL = "https://www.istat.it/wp-content/uploads/2026/01/Tavole_Report_lingue-e-dialetti.xlsx"
RELEASE = "https://www.istat.it/comunicato-stampa/luso-della-lingua-italiana-dei-dialetti-e-delle-lingue-straniere-anno-2024/"
FILE = "Tavole_Report_lingue-e-dialetti.xlsx"

SOURCE_MD = """# ISTAT — L'uso della lingua italiana, dei dialetti e delle lingue straniere, anno 2024

- **Publisher**: Istituto Nazionale di Statistica (ISTAT), statistical report published 27 January 2026
  ({release}).
- **File**: `{file}` ({url}); {size} bytes, SHA-256 {sha}.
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
- **Download date**: {date}
- **Licence**: Creative Commons Attribution 4.0 (CC BY 4.0), per ISTAT's legal notes (https://www.istat.it/note-legali/).
- **Reproduce**: `pipeline/download_istat_lingue.py`, then `pipeline/transform_istat_lingue.py` →
  `data/processed/europa_istat_lingue2024.csv`.
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers=HEADERS, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise ValueError("not an xlsx file")
    (RAW / FILE).write_bytes(r.content)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(release=RELEASE, file=FILE, url=URL, size=len(r.content),
                                                    sha=hashlib.sha256(r.content).hexdigest(),
                                                    date=dt.date.today().isoformat()), encoding="utf-8")
    print(f"Saved {RAW / FILE} ({len(r.content)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
