r"""Download older years of Sweden's population by country of birth and by foreign/Swedish background (SCB), for the
timeline (QUESTIONS.md Q84, Q125).

The newest year comes from download_scb_sweden.py (the "CKM" tables, 2025 on). The same variables before 2025 are
published in SCB's earlier tables, PxWeb API v1 (no key), English edition:
  BE0101E/FolkmRegFlandK  Population by region, country of birth and sex. Year 2000 - 2024 (counties, municipalities)
  BE0101Q/UtlSvBakgFin    Number of persons with foreign or Swedish background (detailed division) by region, age and
                          sex. Year 2002 - 2024 (country, counties, municipalities; one cell per age and sex)
  BE0101A/BefolkningNy    Population by region, marital status, age and sex. Year 1968 - 2024: only Sweden's total
                          (region 00, other variables eliminated), to check the national sum of the counties in tests.
Years: every year of config/timeline.yaml (`annual_years`) that a table publishes, plus BASELINE_YEAR (2000, i.e. 31 December 2000:
what Sweden shows at the first position of the timeline, Q125). UtlSvBakgFin starts in 2002, so it has no 2000 or
2001; SCB publishes no older table of foreign/Swedish background. Knivsta was split from Uppsala municipality on 1 January 2003 and Heby moved from Västmanland to Uppsala county
on 1 January 2007: the transform leaves the affected regions of the earlier years as 'no data'.

Usage:  .venv\Scripts\python.exe pipeline/download_scb_sweden_timeline.py
Writes data/raw/sverige/scb_timeline/<table>_<year>[_<sex>].json (json-stat2) + SOURCE.md.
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

OUT = schema.RAW_DIR / "sverige" / "scb_timeline"
API = "https://api.scb.se/OV0104/v1/doris/en/ssd/BE/BE0101"
BASELINE_YEAR = 2000     # Q125: the newest register figures with a reference date up to 31 December 2000
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
# table -> (selection, split): None = every value; `split` = a variable queried one value at a time (SCB answers at
# most 150 000 cells per query).
TABLES = {
    "BE0101E/FolkmRegFlandK": ({"Region": None, "Fodelseregion": None, "Kon": ["1+2"]}, None),
    "BE0101Q/UtlSvBakgFin": ({"Region": None, "UtlBakgrund": None, "Alder": None, "Kon": None}, "Kon"),
}
# Sweden's published total population (every other variable eliminated), one file with every year
TOTAL_TABLE = ("BE0101A/BefolkningNy", {"Region": ["00"], "ContentsCode": ["BE0101N1"]})

SOURCE_MD = """# SCB (Statistics Sweden) — population by country of birth and by foreign/Swedish background, 31 December, older years

- **API**: PxWeb v1, {api}/<table> (POST query, json-stat2), English edition.
- **Tables**: `BE0101E/FolkmRegFlandK` (population by region, country of birth and sex, 2000-2024),
  `BE0101Q/UtlSvBakgFin` (foreign/Swedish background, detailed division, by region, age and sex, 2002-2024: no 2000 or 2001)
  and `BE0101A/BefolkningNy` (population by region, marital status, age and sex, 1968-2024; only Sweden's total,
  region 00 with the other variables eliminated, used to check the national sum of the counties).
- **Selection**: both sexes, every age (summed in the transform), every region; years {years} (each table only the
  years it publishes).
- **Regional division**: each year as of 1 January of the following year (SCB table note). 2000 and 2001: Knivsta (0330) is
  empty and included in Uppsala (0380); Heby (0331) is counted in Västmanland county (19), not Uppsala county (03).
- **Download date**: {today}
- **Licence**: CC0 (SCB open data).
- **Reference dates**: 31 December of each year (population register).
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 2000 = its first position, Q125); the newest year comes from `../scb/`.
- **Files** (sha256):
{files}
"""


def years() -> list[int]:
    cfg = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))
    return sorted({BASELINE_YEAR, *cfg["annual_years"]})


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files, wanted = [], years()
    for table, (sel, split) in TABLES.items():
        name = table.split("/")[1]
        meta = requests.get(f"{API}/{table}", headers=HEADERS, timeout=120).json()
        var = {v["code"]: v["values"] for v in meta["variables"]}
        for year in [y for y in wanted if str(y) in var["Tid"]]:
            for part in (var[split] if split else [None]):
                query = [{"code": c, "selection": {"filter": "all", "values": ["*"]} if v is None
                          else {"filter": "item", "values": v}} for c, v in sel.items() if c != split]
                if split:
                    query.append({"code": split, "selection": {"filter": "item", "values": [part]}})
                query.append({"code": "Tid", "selection": {"filter": "item", "values": [str(year)]}})
                r = requests.post(f"{API}/{table}", json={"query": query, "response": {"format": "json-stat2"}},
                                  headers=HEADERS, timeout=300)
                r.raise_for_status()
                path = OUT / (f"{name}_{year}" + (f"_{part}" if split else "") + ".json")
                path.write_text(json.dumps(r.json(), ensure_ascii=False), encoding="utf-8")
                files.append(f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}")
                print(path.name, len(r.json()["value"]), "cells")
    table, sel = TOTAL_TABLE
    tid = {v["code"]: v["values"] for v in requests.get(f"{API}/{table}", headers=HEADERS, timeout=120).json()["variables"]}["Tid"]
    query = [{"code": c, "selection": {"filter": "item", "values": v}} for c, v in sel.items()]
    query.append({"code": "Tid", "selection": {"filter": "item", "values": [str(y) for y in wanted if str(y) in tid]}})
    r = requests.post(f"{API}/{table}", json={"query": query, "response": {"format": "json-stat2"}},
                      headers=HEADERS, timeout=300)
    r.raise_for_status()
    path = OUT / f"{table.split('/')[1]}_total.json"
    path.write_text(json.dumps(r.json(), ensure_ascii=False), encoding="utf-8")
    files.append(f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}")
    print(path.name, len(r.json()["value"]), "cells")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(api=API, years=", ".join(map(str, wanted)),
                                                    today=date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
