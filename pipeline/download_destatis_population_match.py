r"""Download the Destatis Gemeindeverzeichnis yearly editions of 31 December 2000, 2005, 2010, 2015 and 2020, the
reference dates of the older years of the Central Register of Foreigners in the timeline
(deutschland/destatis_azr_timeline, 31 December).

Used only as the same-date population of that foreign-only table (user decision 2026-12-07,
population_match_destatis_germany.py). Same publication and URL pattern as download_destatis_population.py.

Writes data/raw/deutschland/destatis_gv_population_match/3112<year>_Auszug_GV.xlsx + SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_destatis_population import BASE, HEADERS  # noqa: E402

OUT = schema.RAW_DIR / "deutschland" / "destatis_gv_population_match"
YEARS = (2000, 2005, 2010, 2015, 2020)

SOURCE_MD = """# Destatis — Gemeindeverzeichnis, municipalities by area and population on 31 December {years}

- **URL pattern**: {url}
- **Publisher**: Statistisches Bundesamt (Destatis), on behalf of the statistical offices of the Federation and the
  Länder; GV-ISys yearly editions "Gemeinden in Deutschland nach Fläche, Bevölkerung (Einwohner) und Postleitzahl
  am 31.12.YYYY (Jahr)".
- **Download date**: {today}
- **Licence / terms**: as `../destatis_gv_population/SOURCE.md`: reproduction and distribution allowed with the
  source cited; source: Statistisches Bundesamt (Destatis).
- **Reference date**: 31 December of each year, on the territory of that date; population on the basis of its time
  (2000-2010: continuation of the 1987/1990 counts; 2015, 2020: Zensus 2011 basis).
- **Use**: same-date population of the older years of the Central Register of Foreigners
  (deutschland/destatis_azr_timeline), read by `pipeline/population_match_destatis_germany.py` (user decision
  2026-12-07): the Germans and unregistered persons are shown as this population minus the foreigners counted.
- **Files**:
{files}
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for year in YEARS:
        r = requests.get(BASE.format(year=year), headers=HEADERS, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise SystemExit(f"{year}: not a workbook")
        name = f"3112{year}_Auszug_GV.xlsx"
        (OUT / name).write_bytes(r.content)
        lines.append(f"  - `{name}` ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(OUT / name, len(r.content), "bytes")
        time.sleep(2)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        years=", ".join(map(str, YEARS)), url=BASE.split("?")[0].replace("{year}", "<YYYY>"),
        today=dt.date.today().isoformat(), files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
