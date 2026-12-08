r"""Download the Welsh Government's "Annual Population Survey - Ability to speak Welsh by local authority and year"
from the StatsWales API (no key).

Dataset page: https://stats.gov.wales/en-GB/d11ca4b4-2cc5-4695-924b-54152498e316/start
Release (newest period, July 2025 to June 2026, published 21 October 2026):
  https://www.gov.wales/welsh-language-data-annual-population-survey-july-2025-june-2026

API: https://api.stats.gov.wales/v1/<dataset id> (metadata, JSON) and /v1/<id>/download/csv (data, every rolling
year ending 31/12/2001 onwards, English labels). Counts are weighted survey estimates rounded to the nearest 100 by
the Welsh Government ("rounding_applied"); percentages are published alongside them.

Licence: Open Government Licence v3.0 (GOV.WALES copyright statement, https://www.gov.wales/copyright-statement)
-> files versioned.

Writes:
  data/raw/uk/statswales_aps_welsh/speak_welsh.csv   (as published)
  data/raw/uk/statswales_aps_welsh/metadata.json     (dataset metadata: revision, publication date, rounding flag)
  data/raw/uk/statswales_aps_welsh/SOURCE.md

Usage:
  .venv\Scripts\python.exe pipeline/download_statswales_aps_welsh.py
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

DATASET = "d11ca4b4-2cc5-4695-924b-54152498e316"
API = "https://api.stats.gov.wales/v1/"
PAGE = "https://stats.gov.wales/en-GB/" + DATASET + "/start"
RELEASE = "https://www.gov.wales/welsh-language-data-annual-population-survey-july-2025-june-2026"
OUT = schema.RAW_DIR / "uk" / "statswales_aps_welsh"
HEADERS = {"User-Agent": "census-globe-pipeline", "Accept": "text/csv, application/json"}

SOURCE_MD = """# Welsh Government — Annual Population Survey: ability to speak Welsh by local authority and year

- **Dataset page**: {page}
- **Release**: {release} (period July 2025 to June 2026, published 21 October 2026; next release, October 2025 to
  September 2026, announced for 20 January 2027)
- **API**: {api}{ds} (metadata) and {api}{ds}/download/csv (data); StatsWales, no key.
- **Dataset**: "{title}"; people aged 3 or older who say they can / cannot speak Welsh, all aged 3 or older, as
  numbers and percentages, for the 22 local authorities and Wales, rolling years ending 31/12/2001 to {end};
  designation "{designation}"; revision published {published}; rounding applied: {rounding}.
- **Publisher**: Welsh Government (Welsh language statistics), from the ONS Annual Population Survey.
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (GOV.WALES copyright statement, https://www.gov.wales/copyright-statement)
  — files versioned.
- **Reference period used**: year ending 30/06/2026 (July 2025 to June 2026).
- **Notes**: weighted sample estimates; counts rounded to the nearest 100 (so "can" + "cannot" may differ slightly
  from "All aged 3 or older"); the percentages are published by the Welsh Government. The dataset's quality note says
  the Welsh Government considers the census the key source for the number of Welsh speakers, and that local
  authority estimates are less reliable. See pipeline/transform_statswales_aps_welsh.py.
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
    rev = meta["published_revision"]
    title = next(m["title"] for m in rev["metadata"] if m["language"] == "en-GB")
    data = get(API + DATASET + "/download/csv")
    if not data.lstrip(b"\xef\xbb\xbf").startswith(b"Data values,"):
        raise ValueError("unexpected CSV header")
    files = []
    for name, content in (("speak_welsh.csv", data), ("metadata.json", meta_b)):
        (OUT / name).write_bytes(content)
        files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
        print(OUT / name, len(content), "bytes")
    end = next((r.get("coverage_end_date") for r in meta["revisions"] if r["id"] == rev["id"]), None)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        page=PAGE, release=RELEASE, api=API, ds=DATASET, title=title, end=end,
        designation=next((r.get("designation") for r in meta["revisions"] if r["id"] == rev["id"]), None),
        published=rev.get("publish_at"),
        rounding=next((r.get("rounding_applied") for r in meta["revisions"] if r["id"] == rev["id"]), None),
        date=dt.date.today().isoformat(), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
