r"""Download the UN Demographic Yearbook census table "Population by language, sex and urban/rural residence" (UNdata).

Language mode for countries whose statistical office reports census language tables to the United Nations
Statistics Division but has no other usable language figure here (first: Malta, census 2021; NSO Malta's own
files are under QUESTIONS.md Q74). The UNdata record view of tableCode 27 for each country is saved as served (the
CSV download handler answers with an HTML page for scripts); transform_undyb_language.py reads its table.

Licence: UNdata terms of use (free reuse and redistribution with UNdata cited as the reference). Pages versioned.

Writes  data/raw/world/undyb_language/<iso2>.html + SOURCE.md

Usage:
  .venv\Scripts\python.exe pipeline/download_undyb_language.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "world" / "undyb_language"
URL = "https://data.un.org/Data.aspx?d=POP&f=tableCode%3a27%3bcountryCode%3a{code}"
# ISO 3166-1 alpha-2 -> UN M49 country code.
COUNTRIES = {"MT": 470}

SOURCE_MD = """# United Nations Statistics Division — Demographic Yearbook census table "Population by language" (UNdata)

- **Publisher**: United Nations Statistics Division (UNSD), Demographic Statistics Database (UNdata, dataset POP,
  table code 27 "Population by language, sex and urban/rural residence"), compiled from the census tabulations
  that national statistical offices report to UNSD.
- **Files** (UNdata record view of the country, saved as served):
{files}
- **Malta**: Census of Population and Housing 2021 (NSO Malta), "Census - de jure - complete tabulation", "Final
  figure, complete", source year 2024; footnote 1: "Data refer to population 5 years of age and over". Rows used:
  area Total, both sexes; languages as published (Arabic, English, French, German, Italian, Maltese, Other) and the
  Total. UNSD does not name the census question; NSO Malta's census volume 3 calls the topic the main language
  spoken.
- **Reference date**: census day 2021 (Malta).
- **Download date**: {date}
- **Licence**: UNdata terms of use: data may be copied, duplicated and further distributed provided that UNdata is
  cited as the reference. Pages versioned.
- **Reproduce**: `pipeline/download_undyb_language.py`, then `pipeline/transform_undyb_language.py` →
  `data/processed/europa_undyb_language.csv`.
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    lines = []
    for iso, code in COUNTRIES.items():
        url = URL.format(code=code)
        r = requests.get(url, headers=HEADERS, timeout=120)
        r.raise_for_status()
        if "Population by language" not in r.text:
            raise ValueError(f"{iso}: unexpected page")
        (RAW / f"{iso}.html").write_bytes(r.content)
        lines.append(f"  - `{iso}.html`: {url}; {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}.")
        print(f"Saved {RAW / f'{iso}.html'} ({len(r.content)} bytes)")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(files="\n".join(lines), date=dt.date.today().isoformat()),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
