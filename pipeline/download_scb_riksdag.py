"""Download the official results of the 2026 Riksdag election by municipality (Statistics Sweden, ME0104T3).

Number of votes per party for Sweden (VR00), the constituencies and every municipality (json-stat2, Swedish labels).

Writes  data/raw/sverige/scb_riksdag/{ME0104T3_2026.json, ME0104T3_meta_en.json, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_scb_riksdag.py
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

OUT = schema.RAW_DIR / "sverige" / "scb_riksdag"
TABLE = "ME0104T3"
YEAR = "2026"
URL = f"https://api.scb.se/OV0104/v1/doris/sv/ssd/ME/ME0104/ME0104C/{TABLE}"
URL_EN = f"https://api.scb.se/OV0104/v1/doris/en/ssd/ME/ME0104/ME0104C/{TABLE}"
QUERY = {"query": [{"code": "Region", "selection": {"filter": "all", "values": ["*"]}},
                   {"code": "Partimm", "selection": {"filter": "all", "values": ["*"]}},
                   {"code": "ContentsCode", "selection": {"filter": "item", "values": ["ME0104B6"]}},
                   {"code": "Tid", "selection": {"filter": "item", "values": [YEAR]}}],
         "response": {"format": "json-stat2"}}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.post(URL, json=QUERY, timeout=120)
    r.raise_for_status()
    data = r.content
    meta = requests.get(URL_EN, timeout=60).content
    json.loads(data), json.loads(meta)
    files = []
    for name, body in ((f"{TABLE}_{YEAR}.json", data), (f"{TABLE}_meta_en.json", meta)):
        (OUT / name).write_bytes(body)
        files.append(f"  - `{name}`: {len(body)} bytes, SHA-256 {hashlib.sha256(body).hexdigest()}")
    updated = json.loads(data).get("updated", "")
    (OUT / "SOURCE.md").write_text(f"""# Riksdag election {YEAR} — votes by party and municipality (Statistics Sweden)

- **Publisher**: Statistics Sweden (SCB), Statistical Database table {TABLE} "Riksdagsval - valresultat efter region
  och parti mm" (https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__ME__ME0104__ME0104C/{TABLE}/); table
  updated {updated}.
- **Files**:
{chr(10).join(files)}
  `{TABLE}_{YEAR}.json` is the json-stat2 answer of a POST to {URL} (all regions, all parties, ME0104B6 = number of
  votes, election year {YEAR}); `{TABLE}_meta_en.json` is the English table description, for the party names in
  English.
- **Content**: votes per party in the Riksdag election of 13 September {YEAR} for Sweden (VR00), the constituencies
  and every municipality; also invalid ballots and non-voters (not used). Votes of Swedes abroad are counted in their
  municipality of registration, so the municipalities add up to the national figures.
- **Kind of source**: official election statistics.
- **Reference date**: election of 13 September {YEAR}.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: CC0 (SCB open data, https://www.scb.se/en/services/open-data-api/).
- **Reproduce**: `pipeline/download_scb_riksdag.py`, then `pipeline/transform_scb_riksdag.py`.
""", encoding="utf-8")
    print(f"{OUT}: {len(data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
