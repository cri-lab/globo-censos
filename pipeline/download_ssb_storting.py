"""Download the official results of the 2025 Storting election by municipality (Statistics Norway, table 08092).

Valid votes per party for the whole country and every municipality (json-stat2, Norwegian and English labels).

Writes  data/raw/norge/ssb_storting/{08092_2025.json, 08092_meta_en.json, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_ssb_storting.py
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

OUT = schema.RAW_DIR / "norge" / "ssb_storting"
TABLE = "08092"
YEAR = "2025"
URL = f"https://data.ssb.no/api/v0/no/table/{TABLE}"
URL_EN = f"https://data.ssb.no/api/v0/en/table/{TABLE}"
QUERY = {"query": [{"code": "Region", "selection": {"filter": "all", "values": ["*"]}},
                   {"code": "PolitParti", "selection": {"filter": "all", "values": ["*"]}},
                   {"code": "ContentsCode", "selection": {"filter": "item", "values": ["Godkjente1"]}},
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
    (OUT / "SOURCE.md").write_text(f"""# Storting election {YEAR} — valid votes by party and municipality (Statistics Norway)

- **Publisher**: Statistics Norway (SSB), StatBank table {TABLE} "Stortingsvalet. Godkjende røyster, etter region,
  politisk parti" (https://www.ssb.no/en/statbank/table/{TABLE}); table updated {updated}.
- **Files**:
{chr(10).join(files)}
  `{TABLE}_{YEAR}.json` is the json-stat2 answer of a POST to {URL} (all regions, all parties, "Godkjente1" = valid
  votes, year {YEAR}); `{TABLE}_meta_en.json` is the English table description ({URL_EN}), for the party names in
  English.
- **Content**: approved (valid) votes per party list in the Storting election of 8 September {YEAR}, for the whole
  country, the 19 electoral districts and every municipality (2024 municipal codes). Advance votes and votes cast
  abroad are counted in the voter's municipality, so the municipalities add up to the national total.
- **Kind of source**: official election statistics.
- **Reference date**: election of 8 September {YEAR}.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens); source "Statistics Norway".
- **Reproduce**: `pipeline/download_ssb_storting.py`, then `pipeline/transform_ssb_storting.py`.
""", encoding="utf-8")
    print(f"{OUT}: {len(data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
