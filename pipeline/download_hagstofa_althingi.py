"""Download the results of the Althingi (Icelandic parliament) general elections (Statistics Iceland, KOS02121).

Valid votes per party for the whole country, elections 1999-2024 (json-stat2, Icelandic labels; English labels in a
second answer).

Writes  data/raw/island/hagstofa_althingi/{KOS02121_1999-2024.json, KOS02121_meta_en.json, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_hagstofa_althingi.py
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

OUT = schema.RAW_DIR / "island" / "hagstofa_althingi"
URL = "https://px.hagstofa.is/pxis/api/v1/is/Ibuar/kosningar/althingi/althurslit/KOS02121.px"
URL_EN = "https://px.hagstofa.is/pxen/api/v1/en/Ibuar/kosningar/althingi/althurslit/KOS02121.px"
YEARS = ["1999", "2003", "2007", "2009", "2013", "2016", "2017", "2021", "2024"]
NAME = f"KOS02121_{YEARS[0]}-{YEARS[-1]}.json"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = requests.get(URL, timeout=60).json()
    years = dict(zip(meta["variables"][2]["valueTexts"], meta["variables"][2]["values"]))
    query = {"query": [{"code": "Atriði", "selection": {"filter": "item", "values": ["0"]}},
                       {"code": "Flokkur", "selection": {"filter": "all", "values": ["*"]}},
                       {"code": "Ár", "selection": {"filter": "item", "values": [years[y] for y in YEARS]}}],
             "response": {"format": "json-stat2"}}
    r = requests.post(URL, json=query, timeout=120)
    r.raise_for_status()
    json.loads(r.content)
    en = requests.get(URL_EN, timeout=60).content
    files = []
    for name, body in ((NAME, r.content), ("KOS02121_meta_en.json", en)):
        (OUT / name).write_bytes(body)
        files.append(f"  - `{name}`: {len(body)} bytes, SHA-256 {hashlib.sha256(body).hexdigest()}")
    (OUT / "SOURCE.md").write_text(f"""# Althingi general elections 1999-2024 — valid votes by party (Statistics Iceland)

- **Publisher**: Statistics Iceland (Hagstofa Íslands), PX table KOS02121 "Results of general elections to the
  Althingi 1963-2024" (https://px.hagstofa.is/pxen/pxweb/en/Ibuar/Ibuar__kosningar__althingi__althurslit/KOS02121.px).
- **Files**:
{chr(10).join(files)}
  `{NAME}` is the json-stat2 answer of a POST to {URL} ("Gild atkvæði" = valid votes, all parties, elections
  {', '.join(YEARS)}); `KOS02121_meta_en.json` is the English table description.
- **Content**: valid votes per party for the whole country (party names as published; "Aðrir og utan flokka" =
  others and non-party lists, as one published row).
- **Kind of source**: official election statistics.
- **Reference date**: elections of {', '.join(YEARS)}.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: CC BY 4.0 (Statistics Iceland, https://www.statice.is/about-statistics-iceland/terms-of-use/).
- **Reproduce**: `pipeline/download_hagstofa_althingi.py`, then `pipeline/transform_hagstofa_althingi.py`.
""", encoding="utf-8")
    print(OUT, len(r.content))
    return 0


if __name__ == "__main__":
    sys.exit(main())
