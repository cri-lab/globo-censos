"""Download Eurostat's annual population by broad groups of citizenship / country of birth for the countries where
only the groups are published (migr_pop1ctz, migr_pop3ctb; QUESTIONS.md Q68).

For Croatia, Greece and Cyprus Eurostat publishes the population on 1 January only in broad groups (reporting country,
other EU27 countries, non-EU27 countries, stateless, unknown), not by country; nothing newer than the 2021 census
exists by country (QUESTIONS.md Q68; Cyprus added 2026-11-27 under the same answer: CYSTAT itself
publishes only Cypriot / other EU / non-EU groups after the 2021 census). Shown as a variant of the nationality and country-of-birth modes; the 2021
census stays the main variable.
Poland, Malta, Ireland and Liechtenstein added 2026-12-07 (user's request: no 2021 figures where newer official ones
exist, Q48/Q58): Eurostat publishes them only in these broad groups after their 2021/2022 censuses, and the map now
draws each country's newest figures, so these become what the country shows at the national level.

Usage:  .venv\\Scripts\\python.exe pipeline/download_eurostat_migr_pop_groups.py
Writes data/raw/europa/eurostat_migr_pop_groups/<dataset>.json + SOURCE.md (newest year only).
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

URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
OUT = schema.RAW_DIR / "europa" / "eurostat_migr_pop_groups"
COUNTRIES = ["HR", "EL", "CY", "PL", "MT", "IE", "LI"]
DATASETS = {"migr_pop1ctz": "Population on 1 January by age group, sex and citizenship",
            "migr_pop3ctb": "Population on 1 January by age group, sex and country of birth"}

SOURCE_MD = """# Eurostat — migr_pop1ctz / migr_pop3ctb: population on 1 January by broad groups of citizenship / country of birth

- **URL**: {url}<dataset>
- **Query**: {params}
- **Download date**: {today} (datasets last updated by Eurostat {updated})
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU).
- **Reference date**: 1 January {year}.
- **Countries**: {countries} — national level only, and only in broad groups: reporting country (NAT), EU27
  countries except the reporting country (EU27_2020_FOR), non-EU27 countries nor reporting country
  (NEU27_2020_FOR), stateless (STLS, citizenship only), unknown (UNK). The overlapping aggregates (EFTA, candidate
  countries, foreign country) are not used (QUESTIONS.md Q68).
- **Files** (SHA-256):
{files}
- **Reproduce**: `pipeline/download_eurostat_migr_pop_groups.py` + `pipeline/transform_eurostat_migr_pop_groups.py`.
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    params = {"format": "JSON", "lang": "EN", "age": "TOTAL", "sex": "T", "unit": "NR", "geo": COUNTRIES,
              "lastTimePeriod": 1}
    files, years, updated = [], set(), set()
    for ds, title in DATASETS.items():
        r = requests.get(URL + ds, params=params, timeout=300, headers={"User-Agent": "census-globe-pipeline"})
        r.raise_for_status()
        d = json.loads(r.content.decode("utf-8"))
        years |= set(d["dimension"]["time"]["category"]["index"])
        updated.add(d.get("updated", "?"))
        (OUT / f"{ds}.json").write_bytes(r.content)
        files.append(f"  - `{ds}.json` ({title}) — {hashlib.sha256(r.content).hexdigest()}")
        print(OUT / f"{ds}.json", len(r.content), "bytes")
    (year,) = years
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        url=URL, params=params, today=date.today().isoformat(), updated=", ".join(sorted(updated)), year=year,
        countries=", ".join(COUNTRIES), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
