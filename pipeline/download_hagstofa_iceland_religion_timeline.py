r"""Download older years of Iceland's population by religious and life stance organisation (Statistics Iceland table
MAN10001) for the timeline (QUESTIONS.md Q84, Q125).

Same table and selection as download_hagstofa_iceland_religion.py (newest year): MAN10001 starts in 1998, figures at
1 January of each year, whole country only. Here 1 January 2000 (first position of the timeline, Q125: the newest
register figures with a reference date up to 31 December 2000) and the years of config/timeline.yaml (`annual_years`), every
organisation, item "Total" (whole population).

Licence: CC BY 4.0 (Statistics Iceland): raw files versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_hagstofa_iceland_religion_timeline.py
Writes data/raw/island/hagstofa_religion_timeline/MAN10001.json (json-stat2) + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_hagstofa_iceland_religion import TOTAL_POPULATION, URL  # noqa: E402

OUT = schema.RAW_DIR / "island" / "hagstofa_religion_timeline"
BASELINE_YEAR = 2000
HEADERS = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}

SOURCE_MD = """# Statistics Iceland — MAN10001: population by religious and life stance organisations, older years

- **Publisher**: Hagstofa Íslands (Statistics Iceland), PxWeb database, English edition.
- **Table**: {title}
  (https://px.hagstofa.is/pxen/pxweb/en/Samfelag/Samfelag__menning__5_trufelog__trufelog/MAN10001.px)
- **API**: {url} (POST query, json-stat2).
- **Selection**: years {years}, every organisation, item "Total" (whole population).
- **Download date**: {today}
- **Reference date**: 1 January of each year (registration in religious and life stance organisations recorded in
  the National Registry; table note: "Tölur miðast við 1. janúar ár hvert"); whole country only. 1 January
  {baseline} is the first position of the timeline (QUESTIONS.md Q125).
- **Licence**: CC BY 4.0 (Statistics Iceland, https://www.statice.is/about-statistics-iceland/terms-of-use/).
- **Use**: older figures for the timeline (QUESTIONS.md Q84, Q125); the newest year comes from
  `../hagstofa_religion/`; transform: `pipeline/transform_hagstofa_iceland_religion_timeline.py`.
- **File** (SHA-256): `MAN10001.json` — {sha}
"""


def main() -> int:
    years = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["annual_years"]
    OUT.mkdir(parents=True, exist_ok=True)
    meta = json.loads(requests.get(URL, timeout=120, headers=HEADERS).content.decode("utf-8"))
    year_var, org_var, item_var = meta["variables"]
    wanted = [str(y) for y in sorted({BASELINE_YEAR, *years}) if str(y) in year_var["values"]]
    if str(BASELINE_YEAR) not in wanted:
        raise ValueError(f"MAN10001 has no year {BASELINE_YEAR}")
    query = [{"code": year_var["code"], "selection": {"filter": "item", "values": wanted}},
             {"code": org_var["code"], "selection": {"filter": "all", "values": ["*"]}},
             {"code": item_var["code"], "selection": {"filter": "item", "values": [TOTAL_POPULATION]}}]
    r = requests.post(URL, json={"query": query, "response": {"format": "json-stat2"}}, timeout=300,
                      headers=HEADERS)
    r.raise_for_status()
    data = json.loads(r.content.decode("utf-8"))
    path = OUT / "MAN10001.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        title=meta["title"], url=URL, years=", ".join(wanted), today=date.today().isoformat(),
        baseline=BASELINE_YEAR, sha=hashlib.sha256(path.read_bytes()).hexdigest()), encoding="utf-8")
    print(path, wanted, len(data["value"]), "cells")
    return 0


if __name__ == "__main__":
    sys.exit(main())
