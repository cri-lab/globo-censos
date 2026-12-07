r"""Download older years of Eurostat's annual population by citizenship / country of birth (migr_pop1ctz,
migr_pop3ctb), for the timeline (QUESTIONS.md Q84).

Same datasets and filters as download_eurostat_migr_pop.py (population on 1 January, whole population, every country
of citizenship / birth, national level only), for EVERY year from 2001 to last year (the user asked for as many
years between 2000 and today as published, 2026-12-07; these national series are annual, unlike the census rounds
of config/timeline.yaml) and every country Eurostat publishes: transform_eurostat_migr_pop_timeline.py keeps a
country and year only where the published countries add up exactly to the published total and no other source already gives that variable for that country and year.

Usage:  .venv\Scripts\python.exe pipeline/download_eurostat_migr_pop_timeline.py
Writes data/raw/europa/eurostat_<dataset>_timeline/<dataset>.json + SOURCE.md (one folder per dataset).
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
import download_eurostat_migr_pop as base  # noqa: E402


FIRST_YEAR = 2001   # 2000 and earlier: download_eurostat_migr_pop_y2000_timeline.py

SOURCE_MD = """# Eurostat — {dataset}: {title}, older years

- **URL**: {url}{dataset}
- **Query**: {params} (every country published).
- **Download date**: {today}
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference dates**: 1 January of {years}. Figures collected every year from the national statistical institutes
  (Regulation (EU) 1260/2013 and 862/2007 from 2008 on; earlier years as transmitted), national level only.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    years = [str(y) for y in range(FIRST_YEAR, date.today().year)]
    params = {"format": "JSON", "lang": "EN", "age": "TOTAL", "sex": "T", "unit": "NR", "time": years}
    for dataset, (_, title, _) in base.DATASETS.items():
        out = schema.RAW_DIR / "europa" / f"eurostat_{dataset}_timeline"
        out.mkdir(parents=True, exist_ok=True)
        r = requests.get(base.URL + dataset, params=params, timeout=600, headers={"User-Agent": "census-globe-pipeline"})
        r.raise_for_status()
        d = json.loads(r.content.decode("utf-8"))
        got = sorted(d["dimension"]["time"]["category"]["index"])
        (out / f"{dataset}.json").write_bytes(r.content)
        files = (f"  - `{dataset}.json` (years {', '.join(got)}; updated {d.get('updated', '?')}) — "
                 f"{hashlib.sha256(r.content).hexdigest()}")
        print(dataset, len(r.content), "bytes; years", got, "; countries", len(d["dimension"]["geo"]["category"]["index"]))
        (out / "SOURCE.md").write_text(SOURCE_MD.format(dataset=dataset, title=title, url=base.URL, params=params,
                                                        today=date.today().isoformat(), years=", ".join(years),
                                                        files=files), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
