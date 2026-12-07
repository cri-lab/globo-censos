r"""Download older years of Denmark's population by country of birth (DST StatBank table BEF5) for the timeline
(QUESTIONS.md Q84, Q125).

BEF5 "Population 1 January by sex, age and country of birth" starts in 1990 and is national only. The newest year
comes from download_dst_denmark.py (source danmark/dst_bef5); here 1 January 2000 (first position of the timeline,
Q125: the newest register figures with a reference date up to 31 December 2000) and the years of
config/timeline.yaml (`annual_years`). Two extracts per year: every country of birth (sex and age eliminated = totals), and the same
with the country of birth eliminated too (the published total, to check the categories against it).

Licence: DST open data, Creative Commons Attribution 4.0: raw files versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_dst_denmark_bef5_timeline.py
Writes data/raw/danmark/dst_bef5_timeline/{BEF5_<year>.csv, BEF5_<year>_total.csv, SOURCE.md}.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_dst_denmark import API, digest, fetch  # noqa: E402

TABLE = "BEF5"
BASELINE_YEAR = 2000
OUT_DIR = schema.RAW_DIR / "danmark" / "dst_bef5_timeline"

SOURCE_MD = """# DST (Statistics Denmark) — BEF5: Population 1 January by sex, age and country of birth, older years

- **Publisher**: Danmarks Statistik (DST), StatBank (www.statbank.dk).
- **Table**: BEF5 — Population 1 January by sex, age and country of birth (https://www.statbank.dk/BEF5)
- **API**: {api}/data (POST, CSV with codes and labels, lang=en).
- **Selection**: periods {periods} (1 January of each year), whole country (the table is national), sex and age
  eliminated (totals), every country of birth: `BEF5_<year>.csv`; the same with the country of birth eliminated too
  (published total): `BEF5_<year>_total.csv`.
- **Download date**: {today}
- **Reference date**: 1 January of each year (persons in the Central Person Register). {baseline} is the first
  position of the timeline (QUESTIONS.md Q125).
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens).
- **Use**: older figures for the timeline (QUESTIONS.md Q84, Q125); the newest year comes from `../dst_bef5/`;
  transform: `pipeline/transform_dst_denmark_bef5_timeline.py`.
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    years = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["annual_years"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    info = json.loads(fetch(f"{API}/tableinfo/{TABLE}?lang=en&format=JSON").decode("utf-8"))
    time_var = next(v for v in info["variables"] if v["time"])
    have = {v["id"] for v in time_var["values"]}
    periods = [str(y) for y in sorted({BASELINE_YEAR, *years}) if str(y) in have]
    if str(BASELINE_YEAR) not in periods:
        raise ValueError(f"BEF5 has no year {BASELINE_YEAR}")
    files = []
    for period in periods:
        for name, variables in ((f"{TABLE}_{period}.csv", [{"code": "FODLAND", "values": ["*"]}]),
                                (f"{TABLE}_{period}_total.csv", [])):
            body = {"table": TABLE, "format": "CSV", "lang": "en", "delimiter": "Semicolon",
                    "valuePresentation": "CodeAndValue",
                    "variables": [*variables, {"code": time_var["id"], "values": [period]}]}
            csv = OUT_DIR / name
            csv.write_bytes(fetch(f"{API}/data", body))
            files.append(digest(csv))
            print(csv.name)
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        api=API, periods=", ".join(periods), today=date.today().isoformat(), baseline=f"1 January {BASELINE_YEAR}",
        files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
