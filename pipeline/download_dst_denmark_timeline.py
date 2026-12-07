r"""Download older years of Denmark's population by citizenship (FOLK1B) and by country of origin (FOLK1C) from DST, for
the timeline (QUESTIONS.md Q84, Q125).

Same tables and selection as download_dst_denmark.py (newest quarter), for the first quarter (1 January) of the years
of config/timeline.yaml (`annual_years`) that StatBank publishes (the tables start in 2008, after the 2007 municipal reform, so every
year has the 98 municipalities of LAU 2024).

First position of the timeline (Q125: the newest register figures with a reference date up to 31 December 2000):
1 January 2000 from StatBank's discontinued tables of the same variables, which end in 2006 (BASELINE):
  BEF2A  Population 1 January by region, sex, marital status, age and citizenship (1979-2006)
  BEF3   Population 1 January by region, age, sex, ancestry, citizenship and country of origin (1980-2006)
Only the row "000 All Denmark" is taken: their regions are the counties and 271 municipalities of before the 2007
reform, which are not the municipalities of LAU 2024. Every other variable is eliminated (totals); a second extract
with the category eliminated too gives the published total, to check the categories against it.

Usage:  .venv\Scripts\python.exe pipeline/download_dst_denmark_timeline.py
Writes data/raw/danmark/dst_<table>_timeline/<TABLE>_<year>.csv (StatBank CSV with codes and labels), the 2000
extracts <OLD TABLE>_2000.csv and <OLD TABLE>_2000_total.csv in the folder of the table they precede, + SOURCE.md.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_dst_denmark import API, TABLES, digest, fetch  # noqa: E402

TIMELINE_TABLES = ("FOLK1B", "FOLK1C")
BASELINE_YEAR = 2000     # Q125: the newest register figures with a reference date up to 31 December 2000
# Years taken from the discontinued tables: the baseline and the years of config/timeline.yaml they publish (they end
# in 2006), so Denmark as a whole also has the 2001 and 2006 positions of the timeline.
OLD_TABLE_LAST_YEAR = 2006
# current table -> (discontinued table with the same variable before 2008, its category variable, its title)
BASELINE = {
    "FOLK1B": ("BEF2A", "STATSB", "Population 1 January by region, sex, marital status, age and citizenship"),
    "FOLK1C": ("BEF3", "IELAND",
               "Population 1 January by region, age, sex, ancestry, citizenship and country of origin"),
}
WHOLE_COUNTRY = "000"    # "All Denmark"

SOURCE_MD = """# DST (Statistics Denmark) — {table}: {title}, older years

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: {table} — {title} (https://www.statbank.dk/{table})
- **API**: {api}/data (POST, CSV with codes and labels, lang=en).
- **Selection**: periods {periods} (first quarter: 1 January), {selection}.
- **1 January {baseline_year}** (first position of the timeline, QUESTIONS.md Q125; {table} starts in 2008): discontinued
  table {old} — {old_title}, 1979/1980-2006 (https://www.statbank.dk/{old}), periods {old_years} (the baseline and the
  timeline years before 2008), region "000 All Denmark" only (its other regions are the counties and municipalities of
  before the 2007 reform), every category of {old_var}, every other variable eliminated (totals): `{old}_<year>.csv`;
  the same with {old_var} eliminated too (published total): `{old}_<year>_total.csv`.
- **Download date**: {today}
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest quarter comes from `../dst_{lower}/`.
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    years = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["annual_years"]
    for table in TIMELINE_TABLES:
        sel, title, selection, _ = TABLES[table]
        out = schema.RAW_DIR / "danmark" / f"dst_{table.lower()}_timeline"
        out.mkdir(parents=True, exist_ok=True)
        info = json.loads(fetch(f"{API}/tableinfo/{table}?lang=en&format=JSON").decode("utf-8"))
        time_var = next(v for v in info["variables"] if v["time"])
        have = {v["id"] for v in time_var["values"]}
        periods = [f"{y}K1" for y in years if f"{y}K1" in have]
        files = []
        for period in periods:
            body = {"table": table, "format": "CSV", "lang": "en", "delimiter": "Semicolon",
                    "valuePresentation": "CodeAndValue",
                    "variables": [{"code": c, "values": v} for c, v in sel.items()]
                    + [{"code": time_var["id"], "values": [period]}]}
            csv = out / f"{table}_{period[:4]}.csv"
            csv.write_bytes(fetch(f"{API}/data", body))
            files.append(digest(csv))
            print(csv.name)
        old, old_var, old_title = BASELINE[table]
        old_years = sorted({BASELINE_YEAR, *(y for y in years if y <= OLD_TABLE_LAST_YEAR)})
        for year in old_years:
            for name, variables in ((f"{old}_{year}.csv", [{"code": old_var, "values": ["*"]}]),
                                    (f"{old}_{year}_total.csv", [])):
                body = {"table": old, "format": "CSV", "lang": "en", "delimiter": "Semicolon",
                        "valuePresentation": "CodeAndValue",
                        "variables": [{"code": "OMRÅDE", "values": [WHOLE_COUNTRY]}, *variables,
                                      {"code": "Tid", "values": [str(year)]}]}
                csv = out / name
                csv.write_bytes(fetch(f"{API}/data", body))
                files.append(digest(csv))
                print(csv.name)
        (out / "SOURCE.md").write_text(SOURCE_MD.format(
            table=table, title=title, periods=", ".join(periods), api=API, selection=selection,
            today=date.today().isoformat(), lower=table.lower(), old=old, old_var=old_var, old_title=old_title,
            baseline_year=BASELINE_YEAR, old_years=", ".join(map(str, old_years)), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
