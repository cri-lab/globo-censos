r"""Download Statistics Jersey's "Population and migration 2025" datasheets (adult population by nationality).

QUESTIONS.md Q155 (answer A, 2026-12-09): Jersey's nationality mode uses the "Population and migration 2025:
nationalities and work permits" report (published 23 September 2026). Its figures are in the series' datasheet
workbook: sheets "Nationality categories" (Jersey or British / European / Non-European), "European nationalities"
and "Non-European nationalities" (the ten largest of each at the end of 2025), adults aged 16 or over, end of each
year 2016-2025, from linked administrative data (experimental statistics).

The datasheet page (DATASHEET) redirects to the workbook in stats.je's uploads folder; the workbook is saved as
served. Next edition: 22 September 2027 (the URL then changes; update DATASHEET and PUBLICATION).

Licence: Creative Commons Attribution 4.0 International (https://stats.je/copyright-and-disclaimer/), attribution
to Statistics Jersey. The workbook (~230 KB) is versioned.

Writes  data/raw/jersey/statsjersey_nationalities/D-Population-and-migration-2025-datasheets.xlsx + SOURCE.md

Usage:
  .venv\Scripts\python.exe pipeline/download_statsjersey_nationalities.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PUBLICATION = "https://stats.je/publication/population-and-migration-2025-nationalities-and-work-permits/"
DATASHEET = "https://stats.je/d-population-and-migration-2025-datasheets-20260923/"
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "jersey" / "statsjersey_nationalities"
FILE = "D-Population-and-migration-2025-datasheets.xlsx"

SOURCE_MD = """# Statistics Jersey — adult population by nationality, end of 2016-2025 (experimental statistics)

- **Publisher**: Statistics Jersey (Government of Jersey).
- **Report**: "Population and migration 2025: nationalities and work permits", published 2026-09-23:
  {publication} (next edition 2027-09-22).
- **File**: `{name}` — the series' datasheet workbook, from {datasheet} (redirects to
  {final}); {size} bytes, SHA-256 {sha}. Produced 2026-09-23.
- **Sheets used**: "Nationality categories" (Table 6: adult population by nationality category: Jersey or British,
  European, Non-European), "European nationalities" (Table 7) and "Non-European nationalities" (Table 8): the ten
  largest nationalities of each group at the end of 2025, for every year 2016-2025.
- **Reference date**: end of each year (31 December) 2016-2025; the newest is the end of 2025.
- **Universe**: **adults aged 16 or over** resident in Jersey, estimated from linked administrative data. The
  series is published as **experimental statistics** (not accredited official statistics). "Jersey or British" is a
  single category as published. Counts below 10 are suppressed in the workbook (blank cells).
- **Download date**: {date}
- **Licence**: Creative Commons Attribution 4.0 International (https://stats.je/copyright-and-disclaimer/);
  attribution to Statistics Jersey. File versioned.
- **Geography**: the whole island as one unit (JENE511 `JE`).
- **Reproduce**: `pipeline/download_statsjersey_nationalities.py`, then `pipeline/transform_statsjersey_nationalities.py` →
  `data/processed/jersey_statsjersey_nationalities.csv` (end of 2025) and
  `data/processed/jersey_statsjersey_nationalities_timeline.csv` (end of 2016-2024).
"""


def main() -> int:
    r = requests.get(DATASHEET, headers=HEADERS, timeout=120)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise SystemExit(f"not an xlsx workbook: {r.url}")
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / FILE).write_bytes(r.content)
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        publication=PUBLICATION, datasheet=DATASHEET, final=r.url, name=FILE, size=len(r.content),
        sha=hashlib.sha256(r.content).hexdigest(), date=dt.date.today().isoformat()), encoding="utf-8")
    print(f"saved {RAW / FILE} ({len(r.content)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
