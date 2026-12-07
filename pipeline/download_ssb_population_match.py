"""Download Norway's total population on 1 January 2000-2025 (SSB StatBank table 07459, whole country), the dates
of the older years of the foreign-born table in the timeline (norge/ssb_05185_timeline, 1 January).

Used only as the same-date population of that foreign-only table (user decision 2026-12-07,
population_match_ssb_norway.py). Same table and API as download_ssb_population.py (sex and age eliminated -> totals),
region "0" (the whole country), years 2000-2025.

Writes data/raw/norge/ssb_population_match/07459.json (json-stat2 answer) + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import download_ssb_norway as ssb  # noqa: E402  (same API)
import schema  # noqa: E402

OUT = schema.RAW_DIR / "norge" / "ssb_population_match"
TABLE = "07459"
YEARS = [str(y) for y in range(2000, 2026)]

SOURCE_MD = """# SSB (Statistics Norway) — total population of Norway, 1 January 2000-2025

- **Publisher**: Statistisk sentralbyrå (SSB, Statistics Norway), StatBank table {table} "Population, by sex and
  one-year age groups (M)", population register.
- **API**: PxWeb v0, {api}/{table} (POST query, json-stat2), English edition. Query: Region "0" (The whole country),
  ContentsCode Personer1, Tid 2000-2025; sex and age left out of the query (eliminated -> totals).
- **Reference date**: 1 January of each year.
- **Download date**: {today}
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens), as `data/raw/norge/ssb_population/SOURCE.md`.
- **File**: `07459.json` ({size} bytes, SHA-256 {sha})
- **Use**: same-date population of the foreign-born table's older years (norge/ssb_05185_timeline), read by
  `pipeline/population_match_ssb_norway.py` (user decision 2026-12-07).
"""


def main() -> int:
    query = [{"code": "Region", "selection": {"filter": "item", "values": ["0"]}},
             {"code": "ContentsCode", "selection": {"filter": "item", "values": ["Personer1"]}},
             {"code": "Tid", "selection": {"filter": "item", "values": YEARS}}]
    r = requests.post(f"{ssb.API}/{TABLE}", json={"query": query, "response": {"format": "json-stat2"}},
                      headers={"User-Agent": "census-globe-pipeline"}, timeout=120)
    r.raise_for_status()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "07459.json").write_bytes(r.content)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(table=TABLE, api=ssb.API, today=date.today().isoformat(),
                                                    size=len(r.content), sha=hashlib.sha256(r.content).hexdigest()),
                                   encoding="utf-8")
    print(OUT / "07459.json", len(r.content), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
