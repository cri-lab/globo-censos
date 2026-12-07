r"""Download older years of Finland's population structure statistics (Statistics Finland, StatFin vaerak), for the
timeline (QUESTIONS.md Q84, Q125).

Same tables and selection as download_statfi_finland.py (newest year), for every year of config/timeline.yaml (`annual_years`)
before the newest that the tables publish (they start in 1990), plus BASELINE_YEAR (2000, i.e. 31 December 2000: what Finland shows at the first
position of the timeline, Q125). Every year is given in the regional division of the tables (1 January 2026):
Statistics Finland recalculates past figures on today's municipalities, so the older years map onto the same LAU 2024
municipalities and FIMERGE2026 derived units as the newest year (transform_statfi_finland_timeline.py uses the
newest year's merger check, ../statfi_vaerak/11re + 11rf).

Licence CC BY 4.0; the yearly extracts (~110 MB) are too large to version (SOURCE.md keeps their SHA-256).

Usage:  .venv\Scripts\python.exe pipeline/download_statfi_finland_timeline.py
Writes data/raw/suomi/statfi_vaerak_timeline/<year>/<table>.<year>.json (+ metadata) and SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_statfi_finland as base  # noqa: E402

OUT = schema.RAW_DIR / "suomi" / "statfi_vaerak_timeline"
BASELINE_YEAR = 2000     # Q125: the newest register figures with a reference date up to 31 December 2000

SOURCE_MD = """# Statistics Finland — Population structure (vaerak), older years

- **API**: Statistics Finland StatFin PxWeb, {api}; English data and metadata (Finnish metadata in `../statfi_vaerak/`).
- **Tables**: {tables} (sex = total, age = total; every other dimension in full, JSON-stat 2), same selection as
  `../statfi_vaerak/`.
- **Years**: {years} (population on 31 December; register-based full count, Population Information System).
- **Geography**: every year in the regional division of 1 January 2026 (Statistics Finland recalculates past figures
  on today's municipalities), mapped like the newest year.
- **Download date**: {date}
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0), per Statistics Finland's terms of use
  ({terms}). Source to cite: Statistics Finland, Population structure. Raw files not versioned (size); regenerate with this script.
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 2000 = its first position, Q125).
- **Files**:
{files}
"""


def main() -> int:
    cfg = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))
    years = sorted({BASELINE_YEAR, *cfg["annual_years"]})
    files: list[str] = []
    meta = {}
    for table in base.TABLES:
        r = requests.get(base.API.format(lang="en", table=table), headers=base.HEADERS, timeout=120)
        r.raise_for_status()
        meta[table] = r.json()
        time.sleep(1)
    published = set.intersection(*({v for var in m["variables"] if var["code"] == base.YEAR_DIM for v in var["values"]}
                                   for m in meta.values()))
    newest = max(int(y) for y in published)       # on the map from download_statfi_finland.py: not repeated
    wanted = [str(y) for y in years if str(y) in published and y < newest]
    for year in wanted:
        out_dir = OUT / year
        out_dir.mkdir(parents=True, exist_ok=True)
        for table, full in base.TABLES.items():
            (out_dir / f"{table}.meta.en.json").write_text(json.dumps(meta[table], ensure_ascii=False),
                                                           encoding="utf-8")
            query = []
            for var in meta[table]["variables"]:
                code = var["code"]
                if code == base.YEAR_DIM:
                    sel = {"filter": "item", "values": [year]}
                elif code in full or len(var["values"]) == 1:
                    sel = {"filter": "all", "values": ["*"]}
                elif base.TOTAL in var["values"]:
                    sel = {"filter": "item", "values": [base.TOTAL]}
                else:
                    raise ValueError(f"{table}: no total for {code}")
                query.append({"code": code, "selection": sel})
            body = json.dumps({"query": query, "response": {"format": "json-stat2"}}).encode("utf-8")
            content = base.post(base.API.format(lang="en", table=table), body)
            js = json.loads(content)
            expected = 1
            for code in full:
                expected *= len(next(v for v in meta[table]["variables"] if v["code"] == code)["values"])
            if js.get("class") != "dataset" or len(js["value"]) != expected:
                raise ValueError(f"{table} {year}: unexpected extract")
            name = f"{year}/{table}.{year}.json"
            (OUT / name).write_bytes(content)
            files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {hashlib.sha256(content).hexdigest()})")
            print(name, len(content), "bytes")
            time.sleep(2)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        api=base.API.format(lang="en", table="<table>"), tables=", ".join(f"`{t}`" for t in base.TABLES),
        years=", ".join(wanted), date=dt.date.today().isoformat(), terms=base.TERMS, files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
