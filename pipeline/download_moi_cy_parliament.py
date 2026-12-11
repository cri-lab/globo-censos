"""Download the official result of the parliamentary election of 24 May 2026 in Cyprus (Ministry of Interior, Elections
Service), election mode (QUESTIONS.md Q164).

The results site (https://results.elections.moi.gov.cy/) reads a JSON API; this saves its Greek-language answer for
the whole island and for every pair of electoral district and "area" (480 pairs: the municipality or community
where the polling stations are, 322 in all, and the electoral district of the voters who vote there; the area id is
the official community code, the GISCO LAU code `CY_<code>`). Every answer is kept as published, one per line.
No licence is stated on the site: the files are not versioned (.gitignore), regenerate them here.

Writes  data/raw/cyprus/moi_parliament/{national.json, areas.jsonl} and SOURCE.md

Usage:  .venv\\Scripts\\python.exe pipeline/download_moi_cy_parliament.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "cyprus" / "moi_parliament"
SITE = "https://results.elections.moi.gov.cy/"
ELECTION = 190   # "Βουλευτικές Εκλογές 2026"
API = SITE + "api/greek/Results?electionId={e}&districtId={d}&areaId={a}&pollingstationId=&ballotboxId="
HEADERS = {"User-Agent": "census-map-pipeline/1.0 (research; official statistics)"}


def get(district="", area="") -> bytes:
    r = requests.get(API.format(e=ELECTION, d=district, a=area), timeout=120, headers=HEADERS)
    r.raise_for_status()
    json.loads(r.content)   # must be JSON
    return r.content


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    nat = get()
    (OUT / "national.json").write_bytes(nat)
    areas = json.loads(nat)["Areas"]
    with open(OUT / "areas.jsonl", "wb") as fh:
        for a in sorted(areas, key=lambda x: (x["Id"], x["VotesArea"]["Id"])):
            body = get(a["VotesArea"]["Id"], a["Id"])
            crumbs = [(n["Type"], n["Id"]) for n in json.loads(body)["Breadcrumb"]]
            if crumbs[1:] != [("District", a["VotesArea"]["Id"]), ("Area", a["Id"])]:
                raise ValueError(f"area {a['Id']}, district {a['VotesArea']['Id']}: the answer is for {crumbs}")
            fh.write(body.replace(b"\n", b"") + b"\n")
            time.sleep(0.2)
    sha = {n: hashlib.sha256((OUT / n).read_bytes()).hexdigest() for n in ("national.json", "areas.jsonl")}
    (OUT / "SOURCE.md").write_text(f"""# Parliamentary election 2026 — official results (Cyprus, Ministry of Interior)

- **Publisher**: Republic of Cyprus, Ministry of Interior, Elections Service; results site {SITE}
  ("Βουλευτικές Εκλογές 2026", election id {ELECTION}; all 1,283 ballot boxes counted).
- **Files** (answers of the site's JSON API, Greek edition, kept as published):
  - `national.json` (SHA-256 {sha['national.json']}): the whole island, with the list of the {len(areas)} pairs of
    area (`Id`, where the votes are cast; `District` = its district) and electoral district (`VotesArea`);
    URL {API.format(e=ELECTION, d='', a='')}
  - `areas.jsonl` (SHA-256 {sha['areas.jsonl']}): one answer per pair (districtId = the electoral district,
    areaId = the area; the answer's `Breadcrumb` names both).
- **Content**: valid ballots per party, alliance or independent candidate (`CandidateResults`), with registered
  voters, voters, valid, invalid and blank ballots. An area is the municipality or community where the polling
  stations are; its id is the official community code (GISCO LAU 2024 `CY_<code>`). Voters of the electoral districts
  of Kyrenia and (most of) Famagusta, displaced in 1974, vote at polling stations in the government-controlled
  area, so one area can hold the votes of several electoral districts.
- **Kind of source**: official election result.
- **Reference date**: election of 24 May 2026.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: none stated on the results site. Shown with citation ("Υπουργείο Εσωτερικών — Υπηρεσία Εκλογών,
  results.elections.moi.gov.cy"); the files are not versioned.
- **Reproduce**: `pipeline/download_moi_cy_parliament.py`, then `pipeline/transform_moi_cy_parliament.py`.
""", encoding="utf-8")
    print(OUT, len(areas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
