"""Download Poland's population at 31 December by gmina (GUS Local Data Bank, BDL API) for the F2 population field.

Phase 0c, F2 (QUESTIONS.md Q58.3): the total population of each region, from the most recent official population
statistic. Statistics Poland (GUS), Bank Danych Lokalnych, subject P1336 "Population by place of residence and sex
divided into urban and rural areas", variable 60641 = total, actual place of residence, as of 31 December, total sex
(the official population estimate; the "domicile" variables are the registered residence). BDL REST API v1 (no key;
anonymous use is rate-limited, so pages are fetched slowly), Polish edition (unit names as published).

Fetched: the newest year and the year before (the previous year lets population_gus_poland.py detect gminas whose
territory changed), for Poland (unit level 0), the voivodeships (level 2:
Mazowieckie, published whole, is drawn as one historic unit), the regions (level 3 = NUTS 2), the subregions (level 4 = NUTS 3) and every
gmina-level unit (level 6: urban, rural and urban-rural gminas, the urban and rural parts of the latter, and the Warsaw districts), plus the variable's own metadata.

Usage:  .venv\\Scripts\\python.exe pipeline/download_gus_bdl_population.py
Writes data/raw/polska/gus_bdl_population/60641.variable.json, 60641.level{0,2,3,4,6}.json + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "polska" / "gus_bdl_population"
API = "https://bdl.stat.gov.pl/api/v1"
VARIABLE = 60641
EXPECTED = {"n1": "total", "n2": "place of residence", "n3": "as of 31 December", "n4": "total"}
HEADERS = {"User-Agent": "census-globe-pipeline"}
PAUSE = 0.6   # seconds between requests (anonymous BDL limit)

SOURCE_MD = """# GUS — Population at 31 December by gmina (Local Data Bank, variable 60641), {year}

- **Publisher**: Główny Urząd Statystyczny (GUS, Statistics Poland), Bank Danych Lokalnych (BDL, Local Data Bank),
  https://bdl.stat.gov.pl/
- **Variable**: {var} — subject P1336 "Population by place of residence and sex divided into urban and rural
  areas"; dimensions "{n1} | {n2} | {n3} | {n4}" (unit: person). "Place of residence" = actual place of residence
  (official population estimate), not the registered residence ("domicile").
- **API**: BDL REST API v1, {api}/data/by-variable/{var}?unit-level=<0|2|3|4|6>&year=<y>&lang=pl (JSON, paged, no key);
  variable metadata {api}/variables/{var}?lang=en.
- **Selection**: years {prev} and {year} (newest on the download date); Poland (unit level 0), voivodeships (level 2), regions (level 3) and
  subregions (level 4), every gmina-level unit (level 6: urban, rural and urban-rural gminas, the town and rural parts of urban-rural gminas, Warsaw districts),
  unit ids and names as published (Polish).
- **Download date**: {today}
- **Reference date**: 31 December {year}.
- **Licence**: GUS copyright notice (https://stat.gov.pl/copyright): no objection to copying files and pages,
  including into own works, on condition that the source is given. Source to cite: Statistics Poland (GUS), Local Data
  Bank. Raw files versioned.
- **Files** (SHA-256):
{files}
- **Used for** (`pipeline/population_gus_poland.py`): total population of Poland (NUTS 0), of Mazowieckie voivodeship
  (historic unit PL-HIST-14) and of each gmina (LAU 2024),
  shown in the tooltip and panel (Phase 0c F2), never mixed with the map shares.
"""


def get(url: str, params: dict) -> dict:
    time.sleep(PAUSE)
    r = requests.get(url, params=params, headers=HEADERS, timeout=120)
    r.raise_for_status()
    return r.json()


def by_variable(level: int, years: list[int]) -> list[dict]:
    rows: list[dict] = []
    params = {"unit-level": level, "year": years, "page-size": 100, "lang": "pl", "format": "json", "page": 0}
    while True:
        j = get(f"{API}/data/by-variable/{VARIABLE}", params)
        rows += j["results"]
        if not j.get("links", {}).get("next"):
            return rows
        params["page"] += 1


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = get(f"{API}/variables/{VARIABLE}", {"lang": "en", "format": "json"})
    if any(meta.get(k) != v for k, v in EXPECTED.items()):
        raise SystemExit(f"variable {VARIABLE} changed: {meta}")
    year = max(meta["years"])
    years = [year - 1, year]
    files = [write(OUT / f"{VARIABLE}.variable.json", meta)]
    for level in (0, 2, 3, 4, 6):
        rows = by_variable(level, years)
        files.append(write(OUT / f"{VARIABLE}.level{level}.json", rows))
        print(f"level {level}: {len(rows)} units")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        year=year, prev=year - 1, var=VARIABLE, api=API, today=date.today().isoformat(), files="\n".join(files),
        **{k: meta[k] for k in EXPECTED}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
