"""Download the 2000 Religious Congregations and Membership Study (ASARB) county and state files from the ARDA.

For the timeline's year 2000 (QUESTIONS.md Q125, Q127.2 = A, answered 2026-12-06): ASARB does not host the 2000 files
itself and refers to the Association of Religion Data Archives (ARDA), which serves them from its OSF storage.
Downloading them from the ARDA requires accepting its download agreement (acknowledge the ARDA and the original
collectors, responsible use, data "as is" without warranty, laws and courts of the State of Indiana); the user
accepted it explicitly on 2026-12-06.

Data pages (Downloads tab):
  https://www.thearda.com/data-archive?fid=RCMSCY&tab=3   County File (DOI 10.17605/OSF.IO/AV9KG)
  https://www.thearda.com/data-archive?fid=RCMSST&tab=3   State File
Files saved as-is to data/raw/eeuu/arda_rcms2000_timeline/ with a SOURCE.md (SHA-256 recorded): the Excel data file
and the codebook with variable descriptions of each. The data files are NOT versioned (same rule as the 2020 ASARB
workbooks, Q7 = D: the figures are shown citing ASARB and the ARDA, the raw files are regenerated with this script).

Usage: python download_arda_rcms2000_timeline.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT_DIR = schema.RAW_DIR / "eeuu" / "arda_rcms2000_timeline"
PAGES = {"county": "https://www.thearda.com/data-archive?fid=RCMSCY", "state": "https://www.thearda.com/data-archive?fid=RCMSST"}
# saved name -> (ARDA page key, OSF download URL as linked on the ARDA Downloads tab, description)
FILES = {
    "RCMSCY_data.xlsx": ("county", "https://osf.io/download/xqnj6", "County File, Excel data file"),
    "RCMSCY_codebook.txt": ("county", "https://osf.io/download/8tx3y", "County File, codebook with variable descriptions (plain text)"),
    "RCMSST_data.xlsx": ("state", "https://osf.io/download/2nsrg", "State File, Excel data file"),
    "RCMSST_codebook.txt": ("state", "https://osf.io/download/m3fyw", "State File, codebook with variable descriptions (plain text)"),
}

SOURCE_MD = """# ASARB — Religious Congregations and Membership Study, 2000 (via the ARDA)

- **Source pages** (Association of Religion Data Archives, Downloads tab):
  - County File: {county}&tab=3 (DOI 10.17605/OSF.IO/AV9KG)
  - State File: {state}&tab=3
- **Download date**: {date}
- **Collector**: Association of Statisticians of American Religious Bodies (ASARB). Data collection 1999-2001,
  carried out at the Church of the Nazarene Research Center (Kansas City). Published as: Jones, Dale E., Sherry
  Doty, Clifford Grammich, James E. Horsch, Richard Houseal, Mac Lynn, John P. Marcum, Kenneth M. Sanchagrin and
  Richard H. Taylor. 2002. Religious Congregations and Membership in the United States 2000: An Enumeration by
  Region, State and County Based on Data Reported for 149 Religious Bodies. Nashville, TN: Glenmary Research Center.
- **Citation requested by the ARDA**: "The data were downloaded from the Association of Religion Data Archives,
  www.theARDA.com, and were collected by the Association of Statisticians of American Religious Bodies."
- **Terms**: ARDA download agreement (accepted by the user on 2026-12-06, QUESTIONS.md Q127.2): acknowledge the
  ARDA and the original collectors; responsible use; data offered "as is" with no warranty; governed by the laws of
  the State of Indiana. Project decision (as for the 2020 study, Q7 = D): the figures are shown citing ASARB and the
  ARDA; the raw files are **not versioned** (see .gitignore) and are regenerated with
  `pipeline/download_arda_rcms2000_timeline.py`.
- **Reference year**: 2000.
- **Files** (saved as served; data files not in git):
{files}
- **What the figures are** (ARDA summary, from Jones et al. 2002): congregations, members and total adherents of
  149 participating religious bodies (139 Christian bodies including Latter-day Saints and Unitarian/Universalist
  groups, two specially defined groups of independent Christian churches, Jewish and Islamic estimates, and temple
  counts only for six Eastern religions) by county; 141,371,963 adherents, 50.2 % of the 2000 population. Adherents
  were estimated by the study staff for the 67 groups that reported members only. Fourteen non-participating bodies
  with more than 100,000 members, including all historically African American denominations, are not included.
  The figures are adherents of the reporting groups, **not** the total population; no "unaffiliated" category is
  published, and none is computed.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, (page, url, what) in FILES.items():
        r = requests.get(url, headers={"User-Agent": "census-globe-pipeline"}, timeout=600)
        r.raise_for_status()
        (OUT_DIR / name).write_bytes(r.content)
        sha = hashlib.sha256(r.content).hexdigest()
        lines.append(f"  - `{name}` — {what}, {url} ({len(r.content)} bytes, SHA-256 {sha})")
        print(name, len(r.content), "bytes", r.headers.get("Content-Type"), sha)
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(date=dt.date.today().isoformat(), files="\n".join(lines), **PAGES), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
