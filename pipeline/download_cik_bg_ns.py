"""Download the official result of the National Assembly election of 19 April 2026 (Central Election Commission of
Bulgaria, CIK; open data processed by Information Services JSC), election mode (QUESTIONS.md Q164).

Keeps from the open-data archive (the updated database adopted by CIK decision 4806-НС of 23 April 2026) the files
the transform needs: the parties registered with the CIK, the polling stations and the valid votes per party of every
station protocol, plus the readme that documents their layout. The machine-voting archives are not kept. The data is
published as open data under the Access to Public Information Act (re-use of public sector information); no named
licence: the files are not versioned (.gitignore), regenerate them here.

Writes  data/raw/balgariya/cik_ns/{cik_parties, local_parties, sections, votes, readme}_19.04.2026.txt and SOURCE.md

Usage:  .venv\\Scripts\\python.exe pipeline/download_cik_bg_ns.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "balgariya" / "cik_ns"
PAGE = "https://results.cik.bg/pe202604/opendata/index.html"
URL = "https://results.cik.bg/pe202604/opendata/export.zip"
DATE = "19.04.2026"
KEEP = [f"{k}_{DATE}.txt" for k in ("cik_parties", "local_parties", "sections", "votes", "readme")]
HEADERS = {"User-Agent": "census-map-pipeline/1.0 (research; official statistics)"}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=900, headers=HEADERS)
    r.raise_for_status()
    zsha = hashlib.sha256(r.content).hexdigest()
    lines = []
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        names = {Path(n).name: n for n in z.namelist()}
        for k in KEEP:
            body = z.read(names[k])
            (OUT / k).write_bytes(body)
            lines.append(f"  - `{k}`: {len(body)} bytes, SHA-256 {hashlib.sha256(body).hexdigest()}")
    (OUT / "SOURCE.md").write_text(f"""# National Assembly election 2026 — official results (Central Election Commission of Bulgaria)

- **Publisher**: Central Election Commission (Централна избирателна комисия, CIK), with Information Services JSC as
  processor of the results; election of members of the National Assembly of 19 April 2026, open data page {PAGE}.
- **File**: {URL} ({len(r.content)} bytes, SHA-256 {zsha}): the updated database adopted by CIK decision
  4806-НС of 23 April 2026. Kept from it:
{chr(10).join(lines)}
  (`cik_parties`: number and name of every party, coalition and initiative committee; `local_parties`: the same
  per constituency, with the initiative committees of independent candidates registered in one constituency
  (numbers above the national list); `sections`: every polling
  station, its 9-digit code = constituency (2) + municipality (2) + administrative district (2) + station (3), and
  its settlement; `votes`: valid votes per party of every station protocol, total, paper and machine; `readme`:
  the layout of the files, in Bulgarian).
- **Content**: final result. Constituency 32 holds the stations abroad: part of the national total, of no
  municipality. The municipality of a station is the 2-digit municipality code inside the province of its
  constituency, as in GISCO LAU 2024 (`BG_<province code><municipality code>`).
- **Kind of source**: official election result.
- **Reference date**: election of 19 April 2026.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: open data under the Bulgarian Access to Public Information Act (Directive 2003/98/EC on the re-use of
  public sector information, as amended); no named licence. Shown with citation ("Централна избирателна комисия,
  results.cik.bg"); the files are not versioned.
- **Reproduce**: `pipeline/download_cik_bg_ns.py`, then `pipeline/transform_cik_bg_ns.py`.
""", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
