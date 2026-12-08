r"""Download Statbel's "Population per nationality and gender, per municipality since 1992" (Belgium) and the 2025
statistical-sector list used to tell which municipalities kept their territory in the mergers of 1 January 2025.

Statbel (Belgian statistical office), statistic "Structure of the population" (National Register, 1 January): one
sheet per year from 1992 to the newest, each with Belgium, the regions, provinces, arrondissements and municipalities
of that year, by nationality (individual countries, continent subtotals, "Andere ..." groups as published) and sex.
Both language editions are kept: Dutch (`-nl`, the category names used) and French (`-fr`, only used to match the
English labels of country names already reviewed for other sources).

`Statisticaldistricts_from01012023.xlsx` and `Statisticaldistricts_from01012025.xlsx` list every
statistical sector with its municipality code of 1 January 2023 (`C_NIS5`) and of 1 January 2025 (`CNIS5_2025`);
joined on the sector code they are the official record of the 2025 mergers (e.g. Borsbeek's sectors, municipality
11007 in 2023, belong to Antwerp 11002 in 2025).

Usage:  .venv\Scripts\python.exe pipeline/download_statbel_popstranger.py
Writes data/raw/belgique/statbel_popstranger/*.xlsx + SOURCE.md, and the same SOURCE.md in
data/raw/belgique/statbel_popstranger_timeline/.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "belgique" / "statbel_popstranger"
TIMELINE = schema.RAW_DIR / "belgique" / "statbel_popstranger_timeline"
PAGE = "https://statbel.fgov.be/en/themes/population/structure-population"
CLASS_PAGE = "https://statbel.fgov.be/nl/over-statbel/methodologie/classificaties/geografie"
BASE = "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.1%20Structuur%20van%20de%20bevolking/"
FILES = {
    "popstranger-1992-nl.xlsx": BASE + "popstranger-1992-nl.xlsx",
    "popstranger-1992-fr.xlsx": BASE + "popstranger-1992-fr.xlsx",
    "Statisticaldistricts_from01012023.xlsx": ("https://statbel.fgov.be/sites/default/files/files/"
                                                           "documents/Statisticaldistricts_from01012023.xlsx"),
    "Statisticaldistricts_from01012025.xlsx": ("https://statbel.fgov.be/sites/default/files/files/opendata/"
                                               "Statistische%20sectoren/Statisticaldistricts_from01012025.xlsx"),
}
UA = {"User-Agent": "Mozilla/5.0 (data pipeline)"}

SOURCE_MD = """# Statbel (Belgium) — Population per nationality and gender, per municipality since 1992

- **Publisher**: Statbel (Directorate-General Statistics – Statistics Belgium), statistic «Structure of the
  population» (from the National Register, population on 1 January).
- **Page**: {page}
- **Files**:
{files}
- **Classification page** (statistical sectors from 1 January 2025): {class_page}
- **Download date**: {downloaded}
- **Licence**: Statbel publishes its statistics for free reuse with the source cited («Source: Statbel»); the exact
  licence text was not checked (as for `belgique/statbel_origin2000_timeline`, QUESTIONS.md Q126), so the raw files
  are **not versioned** (regenerate with `pipeline/download_statbel_popstranger.py`).
- **Content**: one sheet per 1 January from 1992 to 2026: Belgium, regions, provinces, arrondissements and the
  municipalities of that year, by nationality (Belgian; individual countries; continent totals; «Andere landen van
  ...»; «Andere (Ontbrekend - Staatsloze)») and sex (MANNEN / VROUWEN / TOTAAL).
- **Reference dates used**: 1 January 2026 (current figure, `belgique/statbel_popstranger`) and 1 January
  2000–2025 (timeline, `belgique/statbel_popstranger_timeline`).
- **Reproduce**: `pipeline/download_statbel_popstranger.py`, then `pipeline/transform_statbel_popstranger.py`.
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, url in FILES.items():
        r = requests.get(url, headers=UA, timeout=600)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise RuntimeError(f"{name}: not an xlsx workbook (anti-bot page?)")
        (RAW / name).write_bytes(r.content)
        lines.append(f"  - `{name}` — {url} ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()})")
        print(name, len(r.content))
    text = SOURCE_MD.format(page=PAGE, class_page=CLASS_PAGE, files="\n".join(lines),
                            downloaded=dt.date.today().isoformat())
    (RAW / "SOURCE.md").write_text(text, encoding="utf-8")
    # the timeline (1 January 2000-2025) is the same publication: same SOURCE.md, raw files in RAW
    TIMELINE.mkdir(parents=True, exist_ok=True)
    (TIMELINE / "SOURCE.md").write_text(
        text.replace("\n- **Content**", f"\n- **Raw files**: `{RAW.relative_to(schema.ROOT).as_posix()}/`"
                                        "\n- **Content**", 1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
