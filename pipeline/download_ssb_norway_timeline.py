"""Download older years of Norway's population by citizenship and of the foreign-born by country of birth (SSB), for
the timeline (QUESTIONS.md Q84, Q125).

Same tables as the newest figures, for every year of config/timeline.yaml (`annual_years`) that StatBank publishes, plus BASELINE_YEAR
(2000, i.e. 1 January 2000: what Norway shows at the first position of the timeline, Q125):
- 11366 "Population, by citizenship (M)" (country, counties, municipalities, historical codes included): the table
  starts in 2016, so 2016-2025;
- 05196 "Population, by sex, age and citizenship" (whole country only): 2000-2015, the years before 11366 starts
  (sex and age eliminated, i.e. both sexes, all ages);
- 05185 "Foreign-born, by sex, country background" (whole country, foreign-born only): every timeline year, 2000 included.
- SSB KLASS, the official classification of municipalities (131): the code changes between each year of 11366 and
  1 January 2024 (the LAU 2024 division used by the map), to tell which municipalities kept their territory.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ssb_norway_timeline.py
Writes data/raw/norge/ssb_timeline/ (11366, 05196, KLASS; source norge/ssb_timeline) and
data/raw/norge/ssb_05185_timeline/ (05185; source norge/ssb_05185_timeline), each with its SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests
import time
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "norge" / "ssb_timeline"
OUT_FB = schema.RAW_DIR / "norge" / "ssb_05185_timeline"
API = "https://data.ssb.no/api/v0/en/table"
KLASS = "https://data.ssb.no/api/klass/v1/classifications"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; open-data-research-client)"}
BASELINE_YEAR = 2000        # Q125: the newest register figures with a reference date up to 31 December 2000
DIVISION = "2024-01-01"     # LAU 2024 = the municipalities of 1 January 2024 (unchanged up to 2026)
KLASS_TO = "2024-01-02"     # KLASS "to" is exclusive: changes in force on 1 January 2024 included

SOURCE_MD = """# SSB (Statistics Norway) — population by citizenship, older years

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank and KLASS.
- **Tables** (PxWeb v0, {api}/<table>, POST query, json-stat2, English edition):
  - 11366 — Population, by citizenship (M) (https://www.ssb.no/en/statbank/table/11366/): every region (country,
    counties, municipalities, historical codes included), every citizenship, contents "Persons", years {y11366}.
  - 05196 — Population, by sex, age and citizenship (https://www.ssb.no/en/statbank/table/05196/): whole country,
    every citizenship (the total "999" included), sex and age eliminated (both sexes, all ages), years {y05196}.
- **KLASS** (https://www.ssb.no/en/klass/): code changes of the classification of municipalities (131) from 2 January
  of each year of 11366 to {division} (`klass_131_changes_<year>.json`, raw answer of
  {klass}/131/changes?from=<year>-01-02&to={klass_to}; "to" is exclusive).
- **Download date**: {today}
- **Reference date**: 1 January of each year (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 2000 = its first position, Q125); the newest year comes
  from `../ssb/`.
- **Files** (SHA-256):
{files}
- **Reproduce**: `pipeline/download_ssb_norway_timeline.py` + `pipeline/transform_ssb_norway_timeline.py`.
"""

SOURCE_MD_FB = """# SSB (Statistics Norway) — foreign-born population by country of birth, older years

- **Publisher**: Statistisk sentralbyrå (SSB), StatBank.
- **Table**: 05185 — Foreign-born, by sex, country background (https://www.ssb.no/en/statbank/table/05185/)
- **API**: PxWeb v0, {api}/05185 (POST query, json-stat2), English edition.
- **Selection**: `05185_<year>.json` every country background, sex eliminated (both sexes), contents
  "Foreign-born"; `05185_total_<year>.json` the same with the country eliminated (published total of the
  foreign-born); years {y05185}.
- **Coverage**: Norway as a whole only; foreign-born residents only (persons born in Norway are not in the table).
- **Download date**: {today}
- **Reference date**: 1 January of each year (persons registered as residents in Norway).
- **Licence**: CC BY 4.0 (SSB, https://www.ssb.no/en/diverse/lisens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 2000 = its first position, Q125); the newest year comes
  from `../ssb_05185/`.
- **Files** (SHA-256):
{files}
- **Reproduce**: `pipeline/download_ssb_norway_timeline.py` + `pipeline/transform_ssb_norway_timeline.py`.
"""


def digest(path: Path) -> str:
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return digest(path)


# SSB's API answers at most 30 queries a minute per user (HTTP 429 beyond): one query every 2.5 s.
PAUSE = 2.5


def meta(table: str) -> dict:
    time.sleep(PAUSE)
    r = requests.get(f"{API}/{table}", headers=HEADERS, timeout=120)
    r.raise_for_status()
    return r.json()


def post(table: str, query: list) -> dict:
    time.sleep(PAUSE)
    r = requests.post(f"{API}/{table}", json={"query": query, "response": {"format": "json-stat2"}},
                      headers=HEADERS, timeout=600)
    r.raise_for_status()
    return r.json()


def item(code: str, values: list[str]) -> dict:
    return {"code": code, "selection": {"filter": "item", "values": values}}


def everything(code: str) -> dict:
    return {"code": code, "selection": {"filter": "all", "values": ["*"]}}


def main() -> int:
    cfg = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))
    years = [str(y) for y in sorted({BASELINE_YEAR, *cfg["annual_years"]})]
    OUT.mkdir(parents=True, exist_ok=True)
    OUT_FB.mkdir(parents=True, exist_ok=True)
    files, files_fb, got = [], [], {}
    for table in ("11366", "05196", "05185"):
        m = meta(table)
        if table == "05185":
            files_fb.append(write(OUT_FB / f"{table}.meta.json", m))
        else:
            files.append(write(OUT / f"{table}.meta.json", m))
        have = set(next(v for v in m["variables"] if v["code"] == "Tid")["values"])
        got[table] = [y for y in years if y in have]
    got["05196"] = [y for y in got["05196"] if y not in got["11366"]]
    for y in got["11366"]:
        files.append(write(OUT / f"11366_{y}.json", post("11366", [everything("Region"), everything("Statsborg"),
                                                                     item("ContentsCode", ["Personer1"]), item("Tid", [y])])))
        print("11366", y)
    for y in got["05196"]:
        files.append(write(OUT / f"05196_{y}.json", post("05196", [everything("Statsbrgskap"),
                                                                     item("ContentsCode", ["Personer"]), item("Tid", [y])])))
        print("05196", y)
    for y in got["05185"]:
        base = [item("ContentsCode", ["Personer"]), item("Tid", [y])]
        files_fb.append(write(OUT_FB / f"05185_{y}.json", post("05185", [everything("Landbakgrunn"), *base])))
        files_fb.append(write(OUT_FB / f"05185_total_{y}.json", post("05185", base)))
        print("05185", y)
    for y in got["11366"]:
        path = OUT / f"klass_131_changes_{y}.json"
        if y == KLASS_TO[:4]:          # the LAU 2024 division itself: no change to apply
            path.write_text(json.dumps({"codeChanges": []}), encoding="utf-8")
            files.append(digest(path))
            continue
        # Before 2024: changes from that year up to 1 January 2024; after: from 2024 up to that year (KLASS links
        # the codes either way; the transform only groups linked codes).
        span = {"from": f"{y}-01-02", "to": KLASS_TO} if y < KLASS_TO[:4] else {"from": KLASS_TO, "to": f"{y}-01-02"}
        time.sleep(PAUSE)
        r = requests.get(f"{KLASS}/131/changes", params=span, headers={**HEADERS, "Accept": "application/json"},
                         timeout=120)
        r.raise_for_status()
        path.write_bytes(r.content)
        files.append(digest(path))
    fmt = dict(api=API, klass=KLASS, division=DIVISION, klass_to=KLASS_TO, today=date.today().isoformat(),
               **{f"y{t}": ", ".join(v) for t, v in got.items()})
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(files="\n".join(files), **fmt), encoding="utf-8")
    (OUT_FB / "SOURCE.md").write_text(SOURCE_MD_FB.format(files="\n".join(files_fb), **fmt), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
