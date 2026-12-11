"""Download the result of the National Assembly election of 7 June 2026 in Armenia (Central Electoral Commission,
elections.am), election mode (QUESTIONS.md Q164).

Two files of the CEC's page of the election: the table of the results by marz (PDF: electors, participants, invalid
ballots and votes per party for Yerevan, the ten marzes and the electronic votes) and the table of the results by
polling station (XLSX, with the party names in full in its header). The marz table gives the figures; the polling
station table gives the names and checks them (its stations plus the electronic votes add up to the marz table's
total).

Writes  data/raw/armenia/cec_parliament2026/{resultsByMarzes.pdf, resultsByStations.xlsx, SOURCE.md}
        (the PDF and XLSX are not versioned: no licence is stated)

Usage:  .venv\\Scripts\\python.exe pipeline/download_cec_am_parliament.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "armenia" / "cec_parliament2026"
PAGE = "https://www.elections.am/Elections/Parliamentary"
BASE = "https://res.elections.am/images/forGenerals/NA2026/"
FILES = {"resultsByMarzes.pdf": BASE + "resultsByMarzes_15-06-2026.pdf",
         "resultsByStations.xlsx": BASE + "resultsarm07.06.26v_14-06-2026.xlsx"}
HEADERS = {"User-Agent": "census-map-pipeline/1.0 (research; official statistics)"}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, url in FILES.items():
        r = requests.get(url, timeout=300, headers=HEADERS)
        r.raise_for_status()
        (OUT / name).write_bytes(r.content)
        lines.append(f"  - `{name}` = {url} ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
    files = "\n".join(lines)
    (OUT / "SOURCE.md").write_text(f"""# National Assembly election 2026 — results by marz (Armenia)

- **Publisher**: Central Electoral Commission of the Republic of Armenia (CEC), page of the parliamentary elections,
  {PAGE}
- **Files**:
{files}
- **Content**: `resultsByMarzes.pdf` (CEC table of 15-06-2026, 4 pages): for Yerevan, the ten marzes, the electronic
  votes ("Էլ. քվ") and the total: electors, participants, invalid ballots, and per party its votes and share, plus a
  last column with the size of the discrepancies ("Անճշտությունների չափը"). `resultsByStations.xlsx` (14-06-2026): the
  same per polling station (2,005 stations in 38 territorial electoral commissions) and one row of electronic votes,
  with the 18 party names in full in its header.
- **Kind of source**: official election result (summary tables of the electoral commission).
- **Reference date**: election of 7 June 2026.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: none stated; the raw files are not versioned (regenerate them with the download script) and the source
  is cited.
- **Reproduce**: `pipeline/download_cec_am_parliament.py`, then `pipeline/transform_cec_am_parliament.py`.
""", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
