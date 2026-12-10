"""Download the official results of the 2024 Belgian Chamber of Representatives election (FPS Home Affairs, IBZ).

From the open election-results API (https://api.electionresults.belgium.be, site resultatselection.belgium.be):
the Kingdom level and every municipality, each with its votes per list. The answers are stored as one JSON file.

The site offers the results as open data but names no licence; the raw file is therefore not versioned (.gitignore)
and is regenerated with this script.

Writes  data/raw/belgie/ibz_chamber/{chamber2024_levels.json, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_ibz_chamber.py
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

OUT = schema.RAW_DIR / "belgie" / "ibz_chamber"
API = "https://api.electionresults.belgium.be"
DATE = "2024-06-09"
NAME = "chamber2024_levels.json"


def get(path: str, **params):
    r = requests.get(f"{API}/{path}", params=params, timeout=120)
    r.raise_for_status()
    return r.json()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    levels = []
    for desc in ("Country", "Municipality"):
        listing = get("election-level", ElectionDates=DATE, Types="Chamber", Descriptions=desc, PageSize=2000)
        levels += [get(f"election-level/{x['id']}") for x in listing]
    body = json.dumps(levels, ensure_ascii=False, indent=0).encode("utf-8")
    (OUT / NAME).write_bytes(body)
    n_mun = sum(x["description"] == "Municipality" for x in levels)
    (OUT / "SOURCE.md").write_text(f"""# Chamber of Representatives election 2024 — official results (Belgium, FPS Home Affairs)

- **Publisher**: Federal Public Service Home Affairs (IBZ), election results site https://resultatselection.belgium.be
  and its API {API} (swagger: {API}/swagger/index.html).
- **File**: `{NAME}`: the API answers `election-level/<id>` for the Kingdom and the {n_mun} municipalities of the
  Chamber election of {DATE} (listed with `election-level?ElectionDates={DATE}&Types=Chamber&Descriptions=...`), as
  one JSON array; {len(body)} bytes, SHA-256 {hashlib.sha256(body).hexdigest()}.
- **Content**: official results as published by the electoral committees: valid and blank votes and votes per list
  (partyLabel, nrOfVotes) at each level.
- **Kind of source**: official election result.
- **Reference date**: election of 9 June 2024.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: published as open data ("mis à disposition sous forme de données ouvertes",
  https://resultatselection.belgium.be/fr/information) without a named licence; raw file not versioned. Source
  "SPF Intérieur / FOD Binnenlandse Zaken".
- **Reproduce**: `pipeline/download_ibz_chamber.py`, then `pipeline/transform_ibz_chamber.py`.
""", encoding="utf-8")
    print(OUT / NAME, len(levels), "levels")
    return 0


if __name__ == "__main__":
    sys.exit(main())
