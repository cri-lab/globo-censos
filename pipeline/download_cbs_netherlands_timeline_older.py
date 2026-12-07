r"""Download the Netherlands' population by nationality, country of birth and migration background on 1 January
2000 (the first position of the timeline, QUESTIONS.md Q125) and every later year the tables publish: nationality
2000-2022, country of birth 2000-2023, migration background 2000-2020 (CBS StatLine, discontinued long series), for the timeline (QUESTIONS.md Q84, Q108.4, Q112.2).

The current tables (85644NED nationality, 85458NED country of birth / origin) start in 2014 and 2022. Older years
come from CBS's discontinued regional series, which publish every region of their own year (the Netherlands, the
4 parts of the country, the 12 provinces, the 40 COROP regions and every municipality of that year):
  84727NED  Bevolking; geslacht, leeftijd, nationaliteit, regio, 1 januari; 1995-2022
  70648ned  Bevolking op 1 januari; leeftijd, geboorteland en regio; 1996-2023
  37713     Bevolking; leeftijd, migratieachtergrond, geslacht, regio, 1 jan. 1996-2020
Both sexes, all ages. Years per table (TABLES): nationality and country of birth 2000-2021 (84727NED replaces the
provincial 85644NED rows of nederland/cbs_statline_timeline for 2016 and 2021, Q112.2: it publishes every
municipality, so municipal, COROP and provincial figures come from one table with the same categories in every
year); migration background 2000-2016 (37713 ends in 2020;
its successor herkomstland starts in 2022). For the municipal boundary changes since each year (mergers, border changes, name/code
changes, all with their date) the per-municipality notes of
  70739ned  Gebieden; overzicht vanaf 1830
are downloaded (dimension RegioS: Title + Description). English labels: 03743eng (nationality), 37325eng
(migration background) and 03742eng (country of birth), CBS's English editions using the same category codes.

Usage:  .venv\Scripts\python.exe pipeline/download_cbs_netherlands_timeline_older.py
Writes data/raw/nederland/cbs_statline_older_timeline/<table>.<year>.data.json, <table>.<dimension>.json,
<table>.CategoryGroups.json and SOURCE.md (SHA-256 of every file).
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "nederland" / "cbs_statline_older_timeline"
API = "https://opendata.cbs.nl/ODataApi/odata"
FEED = "https://opendata.cbs.nl/ODataFeed/odata"
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}
TOTAL_SEX, TOTAL_AGE = "T001038", "10000"
# table -> (category dimension, extra fixed filter, value column, reference years): 2000 (Q125: the newest register
# figures with a reference date up to 31 December 2000) and every later year the table publishes (user request
# 2026-12-07: as many years as published; nationality 2016 and 2021: Q112.2, no longer taken from 85644NED).
TABLES = {
    "84727NED": ("Nationaliteit", f"Geslacht eq '{TOTAL_SEX}' and Leeftijd eq '{TOTAL_AGE}'", "Bevolking_1",
                 list(range(2000, 2023))),   # 1995-2022
    "70648ned": ("Geboorteland", f"Leeftijd eq '{TOTAL_AGE}'", "MannenEnVrouwen_1", list(range(2000, 2024))),  # 1996-2023
    "37713": ("Migratieachtergrond", f"Leeftijd eq '{TOTAL_AGE}'", "MannenEnVrouwen_1", list(range(2000, 2021))),  # -2020
}
YEARS = sorted({y for *_x, years in TABLES.values() for y in years})
ENGLISH = {"03743eng": "Nationality", "37325eng": "MigrationBackground", "03742eng": "CountryOfBirth"}

SOURCE_MD = """# CBS StatLine — population by nationality, country of birth and migration background, 1 January {years}

- **Publisher**: Centraal Bureau voor de Statistiek (CBS), StatLine (OData API {api}, no key; observations from
  {feed}/<table>/TypedDataSet).
- **Tables** (discontinued long series; each year published in that year's municipalities):
  - 84727NED — Bevolking; geslacht, leeftijd, nationaliteit, regio, 1 januari; 1995-2022
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/84727NED/table).
    Selection: Geslacht = {sex} (men and women), Leeftijd = {age} (all ages), column Bevolking_1.
    Perioden = {p84727}.
  - 70648ned — Bevolking op 1 januari; leeftijd, geboorteland en regio; 1996-2023
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/70648ned/table).
    Selection: Leeftijd = {age} (all ages), column MannenEnVrouwen_1 (men and women).
    Perioden = {p70648}.
  - 37713 — Bevolking; leeftijd, migratieachtergrond, geslacht, regio, 1 jan. 1996-2020
    (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/37713/table).
    Selection: Leeftijd = {age} (all ages), column MannenEnVrouwen_1 (men and women, all generations).
    Perioden = {p37713}.
  - Observations are saved as served with `$select=RegioS,<category dimension>,Perioden,<value column>`.
  - All regions (the Netherlands, parts of the country, provinces, COROP regions and the
    municipalities of each year).
  - 70739ned — Gebieden; overzicht vanaf 1830 (https://opendata.cbs.nl/statline/#/CBS/nl/dataset/70739ned/table):
    dimension RegioS only (each municipality's dated notes on mergers, border changes and name/code changes).
  - 03743eng, 37325eng, 03742eng — CBS English editions with the same category codes (English labels only).
- **Download date**: {today}
- **Reference dates**: 1 January of each year; population registered in the municipal population registers
  (GBA, now BRP).
- **Licence**: CC BY 4.0 (CBS open data, https://www.cbs.nl/en-gb/about-us/website/copyright). Raw files versioned.
- **Concepts** (CBS, until 2022): *migratieachtergrond* (migration background) is the country of birth of the
  person if born abroad (first generation, with at least one parent born abroad), otherwise the mother's country of
  birth, or the father's if the mother was born in the Netherlands (second generation); persons whose parents were
  both born in the Netherlands have a Dutch background (*Nederlandse achtergrond*). It was replaced in 2022 by
  *herkomstland* (used by the current table 85458NED), whose rule differs for persons born abroad to two parents
  born in the Netherlands.
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 1 January 2000 = its first position, Q125; nationality
  2016 and 2021 added for Q112.2, replacing
  the provincial 85644NED rows of `../cbs_statline_timeline/`); transform_cbs_netherlands_timeline_older.py.
- **Files** (SHA-256):
{files}
"""


def get(url: str, params: dict | None = None) -> dict:
    r = requests.get(url, params=params, headers=HEADERS, timeout=300)
    r.raise_for_status()
    return r.json()


def save(name: str, obj) -> Path:
    path = OUT / name
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return path


def observations(table: str, dim: str, extra: str, col: str, period: str) -> list[dict]:
    """Observations of one period: only the region, category, period and value columns ($select), all pages."""
    url = f"{FEED}/{table}/TypedDataSet"
    params = {"$format": "json", "$filter": f"Perioden eq '{period}' and {extra}",
              "$select": f"RegioS,{dim},Perioden,{col}"}
    rows: list[dict] = []
    while url:
        page = get(url, params)
        rows += page["value"]
        url, params = page.get("odata.nextLink"), None
    return rows


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    paths = []
    for table, (dim, extra, col, years) in TABLES.items():
        published = {p["Key"] for p in get(f"{API}/{table}/Perioden", {"$format": "json"})["value"]}
        for d in (dim, "RegioS", "CategoryGroups"):
            paths.append(save(f"{table}.{d}.json", get(f"{API}/{table}/{d}", {"$format": "json"})["value"]))
        for y in years:
            period = f"{y}JJ00"
            if period not in published:
                raise ValueError(f"{table}: {period} not published")
            rows = observations(table, dim, extra, col, period)
            paths.append(save(f"{table}.{y}.data.json", rows))
            print(table, y, len(rows), "observations")
    paths.append(save("70739ned.RegioS.json", get(f"{API}/70739ned/RegioS", {"$format": "json"})["value"]))
    for table, dim in ENGLISH.items():
        paths.append(save(f"{table}.{dim}.json", get(f"{API}/{table}/{dim}", {"$format": "json"})["value"]))
    files = "\n".join(f"  - `{p.name}` — {hashlib.sha256(p.read_bytes()).hexdigest()}" for p in paths)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        years=", ".join(map(str, YEARS)), api=API, feed=FEED, sex=TOTAL_SEX, age=TOTAL_AGE,
        **{f"p{t[:5]}": ", ".join(f"{y}JJ00" for y in v[3]) for t, v in TABLES.items()}, today=date.today().isoformat(), files=files), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
