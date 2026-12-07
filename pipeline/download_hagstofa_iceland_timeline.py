r"""Download older years of Statistics Iceland's population by citizenship and by country of birth per municipality
(Hagstofa PxWeb, MAN04203 and MAN12104, 1 January), for the timeline (QUESTIONS.md Q84, Q125).

Same tables and selection as download_hagstofa_iceland.py (newest year), one extract per year of
config/timeline.yaml (`annual_years`) (the tables start in 1998), plus BASELINE_YEAR (2000, i.e. 1 January 2000: what Iceland shows at
the first position of the timeline, Q125). The tables give every year in today's municipalities, so the
NUTS 3 sums of transform_hagstofa_iceland.py apply unchanged to the older years. Raw files versioned, as for the
newest year.

Usage:  .venv\Scripts\python.exe pipeline/download_hagstofa_iceland_timeline.py
Writes data/raw/island/hagstofa_timeline/<year>/<table>.json (+ metadata) and SOURCE.md.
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
import download_hagstofa_iceland as base  # noqa: E402

OUT = schema.RAW_DIR / "island" / "hagstofa_timeline"
BASELINE_YEAR = 2000     # Q125: the newest register figures with a reference date up to 31 December 2000

SOURCE_MD = """# Hagstofa Íslands (Statistics Iceland) — population by citizenship and by country of birth, older years

- **API**: PxWeb v1, {api}/<folder>/<table>.px (POST query, json-stat2), English edition; tables MAN04203
  (citizenship) and MAN12104 (country of birth), same selection as `../hagstofa/` (sex = Total, every municipality
  and the total, every category), one extract per year.
- **Years**: {years} (1 January; population registered in Iceland, National Registry).
- **Geography**: every year in today's municipalities (the tables recalculate past years on the current division).
- **Download date**: {today}
- **Licence**: as `../hagstofa/SOURCE.md`. Raw files versioned.
- **Use**: older figures for the timeline (QUESTIONS.md Q84; 2000 = its first position, Q125).
- **Files**:
{files}
"""


def main() -> int:
    cfg = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))
    years = [str(y) for y in sorted({BASELINE_YEAR, *cfg["annual_years"]})]
    files, done = [], set()
    for table, folder in base.TABLES.items():
        url = f"{base.API}/{folder}/{table}.px"
        meta = json.loads(requests.get(url, timeout=120).content.decode("utf-8"))
        year_var = next(v for v in meta["variables"] if v.get("time"))
        sex_var = {v["text"].lower(): v for v in meta["variables"]}["sex"]
        for year in [y for y in years if y in year_var["values"]]:
            query = [{"code": v["code"], "selection": {"filter": "all", "values": ["*"]}}
                     for v in meta["variables"] if v is not year_var and v is not sex_var]
            query += [{"code": sex_var["code"], "selection": {"filter": "item", "values": ["0"]}},
                      {"code": year_var["code"], "selection": {"filter": "item", "values": [year]}}]
            r = requests.post(url, json={"query": query, "response": {"format": "json-stat2"}}, timeout=300)
            r.raise_for_status()
            out = OUT / year
            out.mkdir(parents=True, exist_ok=True)
            (out / f"{table}.meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
            (out / f"{table}.json").write_bytes(r.content)
            files.append(f"  - `{year}/{table}.json` ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
            done.add(year)
            print(table, year, len(r.content), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(api=base.API, years=", ".join(sorted(done)),
                                                    today=date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
