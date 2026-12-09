r"""Download the Political Regimes of the World dataset v3.0 (Anckar & Fredriksson), for the form-of-government mode.

User decision 2026-12-09 (QUESTIONS.md Q165): the "Politics" group gets a form-of-government mode drawn from this
academic dataset, as published: one regime type per country and year, 1800-2024. Democracies are split into
republics (parliamentary, semi-presidential, presidential) and monarchies (parliamentary monarchy, semi-monarchy);
autocracies into absolute monarchy, military, party-based and personalist rule and oligarchy.

The data workbook and the codebook are fetched from Harvard Dataverse (doi:10.7910/DVN/AK8NVX) by file id.

Licence: CC0 1.0 (as stated on the Dataverse record). Both files (~1.3 MB) are versioned.

Writes  data/raw/world/prw_regimes/Anckarfredrikssonepsdatafinal3.0.xlsx
        data/raw/world/prw_regimes/anckar-fredriksson3.0 codebook.pdf
        data/raw/world/prw_regimes/SOURCE.md

Usage:
  .venv\Scripts\python.exe pipeline/download_prw_regimes.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

DOI = "doi:10.7910/DVN/AK8NVX"
API = "https://dataverse.harvard.edu/api"
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "world" / "prw_regimes"
FILES = {"Anckarfredrikssonepsdatafinal3.0.xlsx": 11496289, "anckar-fredriksson3.0 codebook.pdf": 11496290}

SOURCE_MD = """# Political Regimes of the World Dataset, v.3.0 (Anckar & Fredriksson)

- **Authors**: Carsten Anckar and Cecilia Fredriksson (Åbo Akademi University).
- **Dataset**: "Political Regimes of the World Dataset, v.3.0", Harvard Dataverse, https://doi.org/10.7910/DVN/AK8NVX
  (Dataverse version {version}, released {release}).
- **Files**:
{files}
- **Content**: one row per country and year, 1800-2024, for every country independent at any time since the Second
  World War. Variables used: `democracy` (0 autocracy, 1 democracy, 99 unclear), `monarchy` (democracies: 0 republic,
  1 monarchy, 2 hybrid) and `regimenarrowcat` (0 parliamentarism, 1 semi-presidentialism, 2 presidentialism,
  3 semi-monarchy, 4 single-party rule, 5 multi-party authoritarian rule, 6 personalist rule, 7 military rule,
  8 absolute monarchy, 9 monarchic oligarchy, 10 other oligarchy, 99 occupation, civil war or otherwise unclear),
  labelled as in the codebook.
- **Reference period**: calendar years 2000-2024 are used (the timeline starts in 2000); the newest is 2024.
- **Kind of source**: academic classification, not an official statistic (user decision 2026-12-09, QUESTIONS.md Q165).
- **Download date**: {date}
- **Licence**: CC0 1.0 (Dataverse record). Files versioned.
- **Please cite**: Anckar, Carsten and Fredriksson, Cecilia. Political Regimes of the World Dataset, v.3.0. Harvard
  Dataverse. https://doi.org/10.7910/DVN/AK8NVX
- **Reproduce**: `pipeline/download_prw_regimes.py`, then `pipeline/transform_prw_regimes.py` →
  `data/processed/*_prw_regimes.csv` (2024) and `data/processed/*_prw_regimes_timeline.csv` (2000-2023).
"""


def main() -> int:
    meta = requests.get(f"{API}/datasets/:persistentId/", params={"persistentId": DOI}, headers=HEADERS, timeout=60)
    meta.raise_for_status()
    latest = meta.json()["data"]["latestVersion"]
    if (latest.get("license") or {}).get("name") != "CC0 1.0":
        raise ValueError(f"unexpected licence: {latest.get('license')}")
    ids = {f["dataFile"]["filename"]: f["dataFile"]["id"] for f in latest["files"]}
    RAW.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, fid in FILES.items():
        if ids.get(name) != fid:
            raise ValueError(f"{name}: file id changed on Dataverse ({ids.get(name)}); update FILES")
        r = requests.get(f"{API}/access/datafile/{fid}", headers=HEADERS, timeout=300)
        r.raise_for_status()
        (RAW / name).write_bytes(r.content)
        lines.append(f"  - `{name}` ({API}/access/datafile/{fid}); {len(r.content)} bytes, "
                     f"SHA-256 {hashlib.sha256(r.content).hexdigest()}.")
        print(f"Saved {RAW / name} ({len(r.content)} bytes)")
    version = f"{latest.get('versionNumber')}.{latest.get('versionMinorNumber')}"
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(version=version, release=str(latest.get("releaseTime", ""))[:10],
                                                     files="\n".join(lines), date=dt.date.today().isoformat()),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
