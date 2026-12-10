"""Download Parliamentary election results by party and municipality (Statistics Finland, StatFin table 13sw).

Votes per party for the whole country, the constituencies and the municipalities (municipal division of each
election year), both sexes, elections 1999-2023 (json-stat2, Finnish labels; English labels in a second answer).

Writes  data/raw/suomi/statfi_evaa/{13sw_1999-2023.json, 13sw_meta_en.json, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_statfi_evaa.py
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

OUT = schema.RAW_DIR / "suomi" / "statfi_evaa"
URL = "https://pxdata.stat.fi/PxWeb/api/v1/fi/StatFin/evaa/13sw.px"
URL_EN = "https://pxdata.stat.fi/PxWeb/api/v1/en/StatFin/evaa/13sw.px"
YEARS = ["1999", "2003", "2007", "2011", "2015", "2019", "2023"]
NAME = "13sw_{year}.json"


def query(year: str) -> dict:
    return {"query": [{"code": "timeperiod_y", "selection": {"filter": "item", "values": [year]}},
                   {"code": "sukupuoli_9_20180101", "selection": {"filter": "item", "values": ["SSS"]}},
                   {"code": "puolue_19_20230101", "selection": {"filter": "all", "values": ["*"]}},
                   {"code": "kunta_109_20230101", "selection": {"filter": "all", "values": ["*"]}},
                   {"code": "contentscode", "selection": {"filter": "item", "values": ["evaa_aanet"]}}],
         "response": {"format": "json-stat2"}}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    bodies = {}
    for year in YEARS:   # one request per election: the API refuses answers over its cell limit
        r = requests.post(URL, json=query(year), timeout=180)
        r.raise_for_status()
        json.loads(r.content)
        bodies[NAME.format(year=year)] = r.content
    bodies["13sw_meta_en.json"] = requests.get(URL_EN, timeout=60).content
    files = []
    for name, body in bodies.items():
        (OUT / name).write_bytes(body)
        files.append(f"  - `{name}`: {len(body)} bytes, SHA-256 {hashlib.sha256(body).hexdigest()}")
    (OUT / "SOURCE.md").write_text(f"""# Parliamentary elections 1999-2023 — votes by party and municipality (Statistics Finland)

- **Publisher**: Statistics Finland, StatFin table 13sw "Support for parties and votes cast according to the
  municipal division of each election year in Parliamentary elections, 1983-2023"
  (https://pxdata.stat.fi/PxWeb/pxweb/en/StatFin/StatFin__evaa/statfin_evaa_pxt_13sw.px/).
- **Files**:
{chr(10).join(files)}
  `13sw_<year>.json` are the json-stat2 answers of POSTs to {URL} (one per election, both sexes, all parties, whole
  country, constituencies and municipalities, "evaa_aanet" = votes cast); `13sw_meta_en.json` is the English table
  description.
- **Content**: votes cast per party (party abbreviations as published) in each Parliamentary election, in the
  municipal division of the election year. Votes cast abroad are counted in the voter's municipality.
- **Kind of source**: official election statistics.
- **Reference date**: elections of 1999, 2003, 2007, 2011, 2015, 2019 and 2023.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0), per Statistics Finland's terms of use; source "Statistics Finland".
- **Reproduce**: `pipeline/download_statfi_evaa.py`, then `pipeline/transform_statfi_evaa.py`.
""", encoding="utf-8")
    print(OUT, len(bodies), "files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
