r"""Germany, territorial changes of the municipalities (Destatis, Gemeindeverzeichnis GV-ISys), 2001-2023.

Downloads the yearly files "Gebietsänderungen vom 01.01. bis 31.12.<year>" of the statistical offices (one row per
municipality affected: dissolved / giving municipality -> receiving / new municipality, with the type of change, the
area and the population moved for partial transfers, and the legal and statistical effective dates).
pipeline/germany_territory.py chains them to follow the municipalities of an older date to the LAU 2024
municipalities (the GISCO LAU 2024 German units are the municipalities of 31 Dec 2023), for the historic units of
Germany (config/historic_units/de.yaml, user decision 2026-12-10).

Writes data/raw/deutschland/destatis_gebietsaenderungen/<year>.xlsx (2009: two files) and SOURCE.md.

Usage:  .venv\Scripts\python.exe pipeline/download_destatis_gebietsaenderungen.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "deutschland" / "destatis_gebietsaenderungen"
URL = ("https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Namens-Grenz-Aenderung/"
       "{name}.xlsx?__blob=publicationFile")
# 2009 is published in two files: 1 January 2009 (with the switch to the 12-digit regional key) and 2 Jan - 31 Dec
NAMES = [str(y) for y in range(2001, 2009)] + ["2009-inklusive-umstellung-januar", "2009-januar-dezmber"] \
    + [str(y) for y in range(2010, 2024)]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; census-map-pipeline)"}

SOURCE_MD = """# Destatis — territorial changes of the municipalities (Gebietsänderungen), 2001-2023

- **URL pattern**: https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Namens-Grenz-Aenderung/<YYYY>.xlsx
  (2009: `2009-inklusive-umstellung-januar.xlsx`, changes of 1 Jan 2009 with the regional key switch, and
  `2009-januar-dezmber.xlsx`, 2 Jan - 31 Dec 2009)
  (page "Namens-, Grenz- und Schlüsseländerungen bei Gemeinden",
  https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Namens-Grenz-Aenderung/namens-grenz-aenderung.html)
- **Publisher**: Statistisches Bundesamt (Destatis), Gemeindeverzeichnis-Informationssystem GV-ISys, "Daten aus dem
  Gemeindeverzeichnis — Gebietsänderungen vom 01.01. bis 31.12.<YYYY>".
- **Download date**: {date}
- **Licence / terms**: as the other GV-ISys publications (`../destatis_gv_population/SOURCE.md`): reproduction and
  distribution allowed with the source cited; source: Statistisches Bundesamt (Destatis).
- **Reference period**: changes effective from 1 January 2001 to 31 December 2023 (the LAU 2024 municipalities of
  GISCO are those of 31 December 2023).
- **Use**: chained by `pipeline/germany_territory.py` to rebuild the territory of older Kreise from LAU 2024
  municipalities (`config/historic_units/de.yaml`, `data/boundaries/sources/de_hist_lau.csv`) and to measure the
  people moved by partial transfers (territory notes).
- **Reproduce**: `pipeline/download_destatis_gebietsaenderungen.py`
- **Files** (bytes, SHA-256):
{files}
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in NAMES:
        path = OUT / f"{name}.xlsx"
        if not path.is_file():
            r = requests.get(URL.format(name=name), headers=HEADERS, timeout=120)
            r.raise_for_status()
            if not r.content.startswith(b"PK"):
                raise ValueError(f"{name}: not an xlsx file")
            path.write_bytes(r.content)
        data = path.read_bytes()
        lines.append(f"  - `{path.name}` ({len(data)} bytes, {hashlib.sha256(data).hexdigest()})")
        print(path, len(data))
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(date=dt.date.today().isoformat(), files="\n".join(lines)),
                                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
