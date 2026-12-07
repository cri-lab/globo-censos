"""Download older years of Slovenia's foreigners by group of citizenship per region (SiStat 05E1018S, statistical
regions, and 05E1014S, cohesion regions; Central Population Register, 1 January) from the SURS PxWeb API, for the
timeline (QUESTIONS.md Q84).

Same tables and selection as download_surs_foreigners.py (newest year), for the years of config/timeline.yaml (`annual_years`) that
the tables publish (they start in 2011): measure = number, sex = total, every region and group of citizenship with
the totals; JSON-stat 2 in English and in Slovenian, one file per table, language and year. The table notes (PC-Axis
answer of the same selection for the first year, in both languages) are kept too: they document the changes in the
composition of the groups (Croatia, United Kingdom) and the 2015 changes of the statistical regions.

The country-of-citizenship table of the newest figures (05E1008S, whole country only) is not downloaded: it starts in
2011 and Slovenia's NUTS 0 in 2011, 2016 and 2021 is already given by the Eurostat national series
(europa/eurostat_migr_pop_timeline).

Usage: .venv\\Scripts\\python.exe pipeline/download_surs_slovenia_timeline.py
Writes data/raw/eslovenia/surs_foreigners_timeline/ + SOURCE.md (SHA-256 of every file).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_surs_register import API, call  # noqa: E402

OUT_DIR = schema.RAW_DIR / "eslovenia" / "surs_foreigners_timeline"
TABLES = {
    "05E1018S": "Foreigners by groups of citizenship, statistical regions, Slovenia, annually",
    "05E1014S": "Foreigners by groups of citizenship, cohesion regions, Slovenia, annually",
}
YEAR_DIM = "LETO"
FIXED = {"MERITVE": "1", "SPOL": "0"}   # measure = Number, sex = total
# Region check (transform): whole population by statistical region (05C2002S, 1 January) and by municipality
# (05C4004S, first half-year = 1 January), sex and age total, for the same years.
CHECK_TABLES = {
    "05C2002S": ("Population by sex and age, statistical regions, Slovenia, annually", "LETO", "{y}"),
    "05C4004S": ("Population by large and 5-year age groups and sex, municipalities, Slovenia, half-yearly",
                 "POLLETJE", "{y}H1"),
}
CHECK_FIXED = {"SPOL": "0", "STAROST": "0"}

SOURCE_MD = """# SURS — foreigners by groups of citizenship, statistical and cohesion regions, older years

- **Tables**: 05E1018S "Foreigners by groups of citizenship, statistical regions, Slovenia, annually"
  (Slovenian: "Tujci po skupinah državljanstev, statistične regije, Slovenija, letno") and 05E1014S "Foreigners by
  groups of citizenship, cohesion regions, Slovenia, annually" ("Tujci po skupinah državljanstev, kohezijske
  regije, Slovenija, letno").
- **API**: SURS SiStat PxWeb v1, {api}; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2; `<table>.notes.<lang>.px` = PC-Axis answer of the same selection for {first}, kept for the
  table notes).
- **Years**: {years} (1 January; the tables start in 2011).
- **Download date**: {date}
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Coverage**: FOREIGN RESIDENTS ONLY (persons without Slovenian citizenship); Slovenian citizens are not in these
  tables and are never derived from another source (Q58.3).
- **Table notes** (in the .px files): citizens of Croatia are counted in "Former Yugoslavia" until 2013 and in
  "European Union" from 2014; citizens of the United Kingdom in "European Union" until 2020 and in "Other countries"
  from 2021. Statistical regions follow NUTS 3; "data on changes of individual statistical regions" are linked by
  SURS (https://www.stat.si/StatWeb/File/DocSysFile/9431/).
- **Region check tables** (same API, Slovenian `sl` edition, json-stat2, sex = total, age = total, every region):
  05C2002S "Population by sex and age, statistical regions, Slovenia, annually" (1 January of each year) and
  05C4004S "Population by large and 5-year age groups and sex, municipalities, Slovenia, half-yearly" (first
  half-year = 1 January): a statistical region of the year is today's region when its population equals the sum of
  the population of today's municipalities of that NUTS 3 unit (`<table>.<year>.sl.json`).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest year comes from `../surs_foreigners/`.
- **Files** (versioned; regenerate with `pipeline/download_surs_slovenia_timeline.py`):
{files}
"""


def query_for(meta: dict, year: str, fmt: str) -> dict:
    q = []
    for v in meta["variables"]:
        if v["code"] == YEAR_DIM:
            if year not in v["values"]:
                raise ValueError(f"year {year} missing")
            values = [year]
        elif v["code"] in FIXED:
            if FIXED[v["code"]] not in v["values"]:
                raise ValueError(f"{v['code']}: value {FIXED[v['code']]} missing")
            values = [FIXED[v["code"]]]
        else:
            values = v["values"]
        q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
    return {"query": q, "response": {"format": fmt}}


def save(path: Path, content: bytes, lines: list[str], url: str) -> None:
    path.write_bytes(content)
    sha = hashlib.sha256(content).hexdigest()
    lines.append(f"  - `{path.name}` — {url} ({len(content)} bytes, SHA-256 {sha})")
    print(path.name, len(content), "bytes")


def main() -> int:
    wanted = [str(y) for y in yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["annual_years"]]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    got = set()
    for table in TABLES:
        for lang in ("en", "sl"):
            url = API.format(lang=lang, table=table)
            r = call("GET", url)
            save(OUT_DIR / f"{table}.meta.{lang}.json", r.content, lines, url)
            meta = json.loads(r.content.decode("utf-8-sig"))
            have = next(v for v in meta["variables"] if v["code"] == YEAR_DIM)["values"]
            years = [y for y in wanted if y in have]
            got.add(tuple(years))
            for y in years:
                r = call("POST", url, json=query_for(meta, y, "json-stat2"))
                save(OUT_DIR / f"{table}.{y}.{lang}.json", r.content, lines, url + f" (POST, json-stat2, {y})")
            r = call("POST", url, json=query_for(meta, years[0], "px"))
            save(OUT_DIR / f"{table}.notes.{lang}.px", r.content, lines, url + f" (POST, px, {years[0]})")
    for table, (_, dim, period) in CHECK_TABLES.items():
        url = API.format(lang="sl", table=table)
        meta = json.loads(call("GET", url).content.decode("utf-8-sig"))
        for y in sorted({y for ys in got for y in ys}):
            q = []
            for v in meta["variables"]:
                if v["code"] == dim:
                    values = [period.format(y=y)]
                elif v["code"] in CHECK_FIXED:
                    values = [CHECK_FIXED[v["code"]]]
                else:
                    values = v["values"]
                if not set(values) <= set(v["values"]):
                    raise ValueError(f"{table}: {v['code']} {values} missing")
                q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
            r = call("POST", url, json={"query": q, "response": {"format": "json-stat2"}})
            save(OUT_DIR / f"{table}.{y}.sl.json", r.content, lines, url + f" (POST, json-stat2, {period.format(y=y)})")
    if len(got) != 1:
        raise ValueError(f"tables or languages give different years: {got}")
    years = got.pop()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|sl}", table="{05E1018S|05E1014S}"), years=", ".join(years),
                         first=years[0], date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
