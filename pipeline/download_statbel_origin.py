r"""Download Statbel's "Population par origine et pays de naissance, par commune" (Belgium): origin group and born in /
outside Belgium by commune, 1 January 2001 to the newest year (QUESTIONS.md Q154, option A).

Same workbook as download_statbel_origin2000_timeline.py (one sheet per 1 January from 2000 on), kept in its own
folder for the current figure and the 2001+ timeline; the sheet of 2000 stays with that source.

Usage:  .venv\Scripts\python.exe pipeline/download_statbel_origin.py
Writes data/raw/belgique/statbel_origin/Origine_par_commune.xlsx + SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import openpyxl
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "belgique" / "statbel_origin"
PAGE = "https://statbel.fgov.be/fr/themes/population/structure-de-la-population/origine"
URL = ("https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.13%20Herkomst/"
       "Origine%20par%20commune.xlsx")
NAME = "Origine_par_commune.xlsx"
UA = {"User-Agent": "Mozilla/5.0 (data pipeline)"}

SOURCE_MD = """# Statbel (Belgium) — Population par origine et pays de naissance, par commune (1 January 2001–{last})

- **Publisher**: Statbel (Direction générale Statistique – Statistics Belgium), statistic «Diversité selon
  l'origine» (from the National Register).
- **Page**: {page}
- **File**: `{name}` — {url} ({size} bytes, SHA-256 {sha})
- **Download date**: {downloaded}
- **Licence**: Statbel publishes its statistics for free reuse with the source cited («Source: Statbel»); the exact
  licence text was not checked at download time, so the raw file is **not versioned** until it is confirmed
  (regenerate with `pipeline/download_statbel_origin.py`).
- **Content**: one sheet per 1 January ({first}–{last}): Belgium, regions, provinces, arrondissements and communes of
  that year, by origin group («Belge d'origine belge», «Belge ayant une origine étrangère» with its sub-groups,
  «Non-belge») and «Né en Belgique» / «Né hors Belgique». No country detail.
- **Reference dates used**: 1 January {last} (current figure) and 1 January 2001–{prev} (timeline); the sheet of
  2000 is used by `belgique/statbel_origin2000_timeline`.
- **Use**: QUESTIONS.md Q154 (option A, accepted 2026-12-09).
- **Reproduce**: `pipeline/download_statbel_origin.py`, then `pipeline/transform_statbel_origin.py`.
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers=UA, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise RuntimeError("not an xlsx workbook")
    path = RAW / NAME
    path.write_bytes(r.content)
    years = sorted(int(s) for s in openpyxl.load_workbook(path, read_only=True).sheetnames if s.isdigit())
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(page=PAGE, name=NAME, url=URL, size=len(r.content),
                                                    sha=hashlib.sha256(r.content).hexdigest(),
                                                    downloaded=dt.date.today().isoformat(), first=years[0],
                                                    last=years[-1], prev=years[-1] - 1), encoding="utf-8")
    print(NAME, len(r.content), "sheets", years[0], "-", years[-1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
