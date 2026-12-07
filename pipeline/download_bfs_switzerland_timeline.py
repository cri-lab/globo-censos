r"""Download older years of Switzerland's STATPOP (FSO) by commune, citizenship and place of birth, for the timeline
(QUESTIONS.md Q84).

Same table, selection and chunks as download_bfs_switzerland.py (newest year), for every year of config/timeline.yaml
(`annual_years`) before the newest that the table publishes (it starts in 2010). The table gives every year in the commune state of its latest year (the
FSO recalculates the past figures on today's communes), so the older years map onto the same communes and derived
units as the newest one (transform_bfs_switzerland_timeline.py uses the newest year's mutation list).

Raw files are not versioned (FSO terms, see download_bfs_switzerland.py); regenerate with this script.

Usage:  .venv\Scripts\python.exe pipeline/download_bfs_switzerland_timeline.py [--resume]
Writes data/raw/switzerland/bfs_statpop_timeline/<year>/{citizenship,birthplace}.partNN.json + SOURCE.md.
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
import download_bfs_switzerland as base  # noqa: E402

OUT = schema.RAW_DIR / "switzerland" / "bfs_statpop_timeline"

SOURCE_MD = """# FSO — STATPOP: permanent resident population by commune, citizenship and place of birth, older years

- **API**: FSO PxWeb, {api} (table `{table}`), English labels; same selection and chunks as `../bfs_statpop/`.
- **Years**: {years} (permanent resident population on 31 December; register-based, not a sample).
- **Geography**: every year in the commune state of the table's latest year (the FSO recalculates past figures on
  today's communes), mapped like the newest year (LAU 2024 communes, CHMERGE2025 derived units).
- **Download date**: {date}
- **Licence / terms**: FSO terms of use (published data tables: OPEN-BY, "Open use. Must provide the source"); the
  PxWeb table states no terms, so raw files are not versioned (regenerate with
  `pipeline/download_bfs_switzerland_timeline.py`). Source to cite: Federal Statistical Office (FSO), STATPOP.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
{files}
"""


def main() -> int:
    resume = "--resume" in sys.argv[1:]
    years = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["annual_years"]
    meta = requests.get(base.API.format(lang="en", table=base.TABLE), headers=base.HEADERS, timeout=300).json()
    dims = {v["code"]: v for v in meta["variables"]}
    regions = dims[base.DIM_REGION]["values"]
    newest = max(int(y) for y in dims[base.DIM_YEAR]["values"])   # on the map from download_bfs_switzerland.py
    wanted = [str(y) for y in years if str(y) in dims[base.DIM_YEAR]["values"] and y < newest]
    files: list[str] = []
    for year in wanted:
        out_dir = OUT / year
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, (full_dim, total_dim) in base.EXTRACTS.items():
            step = max(1, base.MAX_CELLS // len(dims[full_dim]["values"]))
            for part, start in enumerate(range(0, len(regions), step), 1):
                chunk = regions[start:start + step]
                out = out_dir / f"{name}.part{part:02d}.json"
                expected = len(chunk) * len(dims[full_dim]["values"])
                if not (resume and out.is_file() and base.valid_extract(out.read_bytes(), expected, chunk)):
                    query = [
                        {"code": base.DIM_YEAR, "selection": {"filter": "item", "values": [year]}},
                        {"code": base.DIM_REGION, "selection": {"filter": "item", "values": chunk}},
                        {"code": base.DIM_POPTYPE, "selection": {"filter": "item", "values": [base.PERMANENT]}},
                        {"code": full_dim, "selection": {"filter": "all", "values": ["*"]}},
                        {"code": total_dim, "selection": {"filter": "item", "values": [base.TOTAL]}},
                    ]
                    body = json.dumps({"query": query, "response": {"format": "json-stat2"}}).encode("utf-8")
                    content = base.post(base.API.format(lang="en", table=base.TABLE), body)
                    if not base.valid_extract(content, expected, chunk):
                        raise ValueError(f"{year} {name} part {part}: unexpected extract")
                    out.write_bytes(content)
                    time.sleep(base.PAUSE)
                data = out.read_bytes()
                files.append(f"  - `{year}/{out.name}` ({len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()})")
                print(year, out.name)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        api=base.API.format(lang="{lang}", table=base.TABLE), table=base.TABLE, years=", ".join(wanted),
        date=dt.date.today().isoformat(), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
