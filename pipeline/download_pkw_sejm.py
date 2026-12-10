"""Download the official results of the 2023 Polish Sejm election (National Electoral Commission, PKW).

CSV files of the PKW results site (https://sejmsenat2023.pkw.gov.pl/sejmsenat2023/pl/dane_w_arkuszach): votes per
committee list by municipality (gmina; also every foreign country where Poles voted), by county (powiat; Warsaw as a
whole, ships, abroad) and by voivodeship.

Writes  data/raw/polska/pkw_sejm/{wyniki_gl_na_listy_po_{gminach,powiatach,wojewodztwach}_sejm_csv.zip, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_pkw_sejm.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "polska" / "pkw_sejm"
BASE = "https://sejmsenat2023.pkw.gov.pl/sejmsenat2023/data/csv"
FILES = [f"wyniki_gl_na_listy_po_{u}_sejm_csv.zip" for u in ("gminach", "powiatach", "wojewodztwach")]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FILES:
        r = requests.get(f"{BASE}/{name}", timeout=120)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise ValueError(f"{name}: not a zip")
        (OUT / name).write_bytes(r.content)
        lines.append(f"  - `{name}` ({BASE}/{name}), {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}")
    (OUT / "SOURCE.md").write_text(f"""# Sejm election 2023 — official results (National Electoral Commission, Poland)

- **Publisher**: Państwowa Komisja Wyborcza (PKW) / Krajowe Biuro Wyborcze, results site of the elections to the Sejm
  and Senate of 15 October 2023 (https://sejmsenat2023.pkw.gov.pl/sejmsenat2023/pl/dane_w_arkuszach).
- **Files** (CSV in zip, UTF-8, ";"):
{chr(10).join(lines)}
- **Content**: votes per committee list in the Sejm election, as counted in the protocols of every municipality
  (gmina; the 18 Warsaw districts apart; each foreign country apart), every county (powiat; Warsaw whole, plus
  "statki" = ships and "zagranica" = abroad) and every voivodeship. The national result is the sum of all protocols
  (voivodeships + ships + abroad), which is how the PKW establishes it.
- **Kind of source**: official election result.
- **Reference date**: election of 15 October 2023.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: no reuse licence stated on the PKW sites; official documents are excluded from copyright under the
  Polish Copyright Act (art. 4), but as no explicit licence is given the raw files are not versioned (.gitignore) and
  are regenerated with this script. Source "Państwowa Komisja Wyborcza".
- **Reproduce**: `pipeline/download_pkw_sejm.py`, then `pipeline/transform_pkw_sejm.py`.
""", encoding="utf-8")
    print(OUT, len(FILES), "files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
