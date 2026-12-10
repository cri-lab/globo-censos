r"""Download the V-Dem dataset v16 (country-year), for the "Regimes of the World" variant of the form-of-government mode.

User request 2026-12-10: Political Regimes of the World ends in 2024; V-Dem's Regimes of the World measure
(`v2x_regime`) is published every March and v16 reaches 2025, so it is added as a variant of the same mode.

The V-Dem Institute publishes the full dataset on its site behind a contact form, and the same data, without a form,
in its official R package `vdemdata` on GitHub (vdeminstitute/vdemdata, version 16.0, "v16 release" of 2026-03-17).
The files are fetched from that release, pinned to its commit, so a download is reproducible:
  data/vdem.RData      the full V-Dem country-year dataset (~34 MB; not versioned, regenerated here)
  data/codebook.RData  the codebook (variable labels and the response categories used by the transform)

Licence: the V-Dem dataset is published under CC BY-SA 4.0 (https://v-dem.net/data/the-v-dem-dataset/).

Writes  data/raw/world/vdem_regimes/vdem.RData
        data/raw/world/vdem_regimes/codebook.RData
        data/raw/world/vdem_regimes/SOURCE.md

Usage:
  .venv\Scripts\python.exe pipeline/download_vdem_regimes.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

REPO = "vdeminstitute/vdemdata"
COMMIT = "f4dd26922e658442524dfd954bf14f7ebe622d5d"   # "v16 release", 2026-03-17
VERSION = "16.0"
HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "world" / "vdem_regimes"
FILES = ("vdem.RData", "codebook.RData")

SOURCE_MD = """# V-Dem (Varieties of Democracy) dataset v16 — Regimes of the World

- **Publisher**: V-Dem Institute, University of Gothenburg.
- **Dataset**: V-Dem Country-Year dataset v16 (March 2026), as distributed by the V-Dem Institute in its official R
  package `vdemdata` (https://github.com/{repo}, package version {version}, commit `{commit}`, "v16 release").
  The same dataset is offered at https://v-dem.net/data/the-v-dem-dataset/ behind a contact form.
- **Files**:
{files}
- **Variable used**: `v2x_regime`, "Regimes of the world -- the RoW measure" (Lührmann, Tannenberg & Lindberg 2018):
  0 Closed autocracy, 1 Electoral autocracy, 2 Electoral democracy, 3 Liberal democracy. The labels are read from the
  codebook (`responses` of `v2x_regime`).
- **Reference period**: calendar years 2000-2025 are used (the timeline starts in 2000); the newest is 2025.
- **Coverage gaps**: Andorra, Liechtenstein, Monaco and San Marino are not in V-Dem (drawn `no data`; the Political
  Regimes of the World classification is shown there). Territories that are not independent are not classified.
- **Kind of source**: academic classification (expert survey), not an official statistic (user request 2026-12-10,
  same kind as QUESTIONS.md Q165).
- **Download date**: {date}
- **Licence**: CC BY-SA 4.0 (V-Dem dataset). `vdem.RData` (~34 MB) is not versioned (regenerate with the download
  script); `codebook.RData` is versioned.
- **Please cite**: Coppedge, Michael, John Gerring, Carl Henrik Knutsen, Staffan I. Lindberg, Jan Teorell et al. 2026.
  "V-Dem [Country-Year/Country-Date] Dataset v16". Varieties of Democracy (V-Dem) Project.
  https://doi.org/10.23696/vdemds26 ; and Lührmann, Anna, Marcus Tannenberg and Staffan I. Lindberg. 2018.
  "Regimes of the World (RoW): Opening New Avenues for the Comparative Study of Political Regimes". Politics and
  Governance 6(1).
- **Reproduce**: `pipeline/download_vdem_regimes.py`, then `pipeline/transform_vdem_regimes.py` →
  `data/processed/*_vdem_regimes.csv` (2025) and `data/processed/*_vdem_regimes_timeline.csv` (2000-2024).
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FILES:
        url = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/data/{name}"
        r = requests.get(url, headers=HEADERS, timeout=600)
        r.raise_for_status()
        (RAW / name).write_bytes(r.content)
        lines.append(f"  - `{name}` ({url}); {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}.")
        print(f"Saved {RAW / name} ({len(r.content)} bytes)")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(repo=REPO, version=VERSION, commit=COMMIT, files="\n".join(lines),
                                                     date=dt.date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
