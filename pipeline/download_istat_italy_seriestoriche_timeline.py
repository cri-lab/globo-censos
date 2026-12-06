r"""Download Italy's foreign residents and resident population by region at the 1991 census from ISTAT's historical
series (Serie storiche), for the year-2000 step of the timeline (QUESTIONS.md Q125, Q141, Q143 = A).

Tables (Excel, free download, no key):
  - download 63 = "Tavola 2.13 - Stranieri residenti in Italia per sesso e regione ai censimenti 1981, 1991, 2001, 2011
    e al 31 dicembre 2012, 2013 e 2014" (three sheets);
  - download 75 = "Tavola 2.24 - Numero dei comuni, popolazione residente e composizione percentuale, superficie,
    dimensione media dei comuni e densità abitativa per regione ai censimenti 1951-2011 e anno 2014".

Usage:  .venv\Scripts\python.exe pipeline/download_istat_italy_seriestoriche_timeline.py
Writes data/raw/italia/istat_seriestoriche_timeline/tavola_2_13.xls, tavola_2_24.xls + SOURCE.md (versioned, small).
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "italia" / "istat_seriestoriche_timeline"
API = "https://seriestoriche.istat.it/api/v1/it/download/{n}/table"
TABLES = {"tavola_2_13.xls": 63, "tavola_2_24.xls": 75}

SOURCE_MD = """# ISTAT Serie storiche — foreign residents and resident population by region, 1991 census

- **Publisher**: Istituto Nazionale di Statistica (ISTAT), Serie storiche (https://seriestoriche.istat.it/),
  theme Popolazione.
- **Tables**:
  - Tavola 2.13 "Stranieri residenti in Italia per sesso e regione ai censimenti 1981, 1991, 2001, 2011 e al 31
    dicembre 2012, 2013 e 2014" ({u63}); source line: Istat, Censimenti della popolazione.
  - Tavola 2.24 "Numero dei comuni, popolazione residente e composizione percentuale, superficie, dimensione media
    dei comuni e densità abitativa per regione ai censimenti 1951-2011 e anno 2014" ({u75}).
- **Used**: the census of 20 October 1991 (year 1991), both sexes ("MASCHI E FEMMINE"), the 20 regions, the
  autonomous provinces of Bolzano/Bozen and Trento, and Italy: foreign residents (2.13) and resident population
  (2.24, block "popolazione residente").
- **Download date**: {today}
- **Use**: timeline step of the year 2000 (QUESTIONS.md Q125). ISTAT does not publish the Italian citizens by
  region for 1991; "rest of the resident population" = resident population − foreign residents of the same census
  (QUESTIONS.md Q143 = A, user's decision 2026-12-06).
- **Licence**: ISTAT's terms of use, Creative Commons Attribution 4.0 (CC BY 4.0), citing "Fonte: Istat".
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for name, n in TABLES.items():
        r = requests.get(API.format(n=n), timeout=180)
        r.raise_for_status()
        if not r.content.startswith(b"\xd0\xcf\x11\xe0"):
            raise RuntimeError(f"download {n}: not an Excel 97 file")
        (OUT / name).write_bytes(r.content)
        files.append(f"  - `{name}` — {hashlib.sha256(r.content).hexdigest()}")
        print(name, len(r.content), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(u63=API.format(n=63), u75=API.format(n=75),
                                                    today=date.today().isoformat(), files="\n".join(files)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
