r"""Download the Welsh Government's Pupil Level Annual School Census (PLASC) table "pupils aged 5 and over by
ethnic background and local authority" from the StatsWales API (no key).

QUESTIONS.md Q83 (school censuses as a "pupils only" variant of the UK ethnicity mode) and Q86 (answered 2026-12-06:
option A, shares over the sum of the published counts of each area, confidential cells left out of the base).

API: https://api.stats.gov.wales/v1/<dataset id> (metadata, JSON) and /v1/<id>/download/csv (data, every year
2008/09 onwards, English labels). Dataset fa791fd7-c5d5-4e70-b8ae-7dd9c049d2e8; counts rounded to 5 by the Welsh
Government ("rounding_applied") and small groups marked "Confidential" without a figure.

Licence: Open Government Licence v3.0 (StatsWales / Welsh Government official statistics) -> files versioned.

Writes:
  data/raw/uk/statswales_plasc/ethnicity.csv     (as published)
  data/raw/uk/statswales_plasc/metadata.json     (dataset metadata: revision, publication date, rounding flag)
  data/raw/uk/statswales_plasc/SOURCE.md

Usage:
  .venv\Scripts\python.exe pipeline/download_statswales_plasc.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

DATASET = "fa791fd7-c5d5-4e70-b8ae-7dd9c049d2e8"
API = "https://api.stats.gov.wales/v1/"
OUT = schema.RAW_DIR / "uk" / "statswales_plasc"
HEADERS = {"User-Agent": "census-globe-pipeline", "Accept": "text/csv, application/json"}

SOURCE_MD = """# Welsh Government — Pupil Level Annual School Census (PLASC): pupils aged 5 and over by ethnic background

- **API**: {api}{ds} (metadata) and {api}{ds}/download/csv (data); StatsWales, no key.
- **Dataset**: pupils aged 5 and over in maintained schools by ethnic background and local authority, academic years
  2008/09 onwards; designation "{designation}"; revision published {published}; rounding applied: {rounding}.
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (Welsh Government official statistics) — files versioned.
- **Reference**: census day in January of each academic year (the newest, 2025/26 = January 2026).
- **Notes**: counts are rounded to the nearest 5; small groups are "Confidential" (no figure). There is no total row
  per local authority. Use: QUESTIONS.md Q83 / Q86 (option A), see pipeline/transform_statswales_plasc.py.
- **Files**:
{files}
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=120)
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta_b = get(API + DATASET)
    meta = json.loads(meta_b)
    rev = meta["revisions"][0]
    data = get(API + DATASET + "/download/csv")
    if not data.lstrip(b"\xef\xbb\xbf").startswith(b"Data values,"):
        raise ValueError("unexpected CSV header")
    files = []
    for name, content in (("ethnicity.csv", data), ("metadata.json", meta_b)):
        (OUT / name).write_bytes(content)
        files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
        print(OUT / name, len(content), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        api=API, ds=DATASET, designation=rev.get("designation"), published=rev.get("publish_at"),
        rounding=rev.get("rounding_applied"), date=dt.date.today().isoformat(), files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
