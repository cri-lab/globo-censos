r"""Download the CBS custom table "Religie naar regio, 2021/2025" (March 2026): share of the population aged 15 and
over that counts itself to a religion, by religious group, for the Netherlands, the 12 provinces and most COROP
regions (five-year average of the survey "Sociale samenhang en welzijn").

QUESTIONS.md Q79 (answered 2026-12-06: option A): the only official regional religion figures for the Netherlands
and the newest. Percentages only (survey estimates, no counts).

Page: https://www.cbs.nl/nl-nl/maatwerk/2026/11/religie-naar-regio-2021-2025 (the workbook link is read from it).
Licence: CC BY 4.0 (CBS, https://www.cbs.nl/en-gb/about-us/website/copyright) -> workbook versioned.

Writes data/raw/nederland/cbs_religion2025/religie_2025_tabellen.xlsx + SOURCE.md.

Usage:  .venv\Scripts\python.exe pipeline/download_cbs_netherlands_religion.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PAGE = "https://www.cbs.nl/nl-nl/maatwerk/2026/11/religie-naar-regio-2021-2025"
OUT = schema.RAW_DIR / "nederland" / "cbs_religion2025"
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# CBS — Religie naar regio, 2021/2025 (custom table, March 2026)

- **Page**: {page}
- **File**: {url}
- **Download date**: {date}
- **Licence**: CC BY 4.0 (CBS, https://www.cbs.nl/en-gb/about-us/website/copyright). Workbook versioned.
- **Content**: survey "Sociale samenhang en welzijn" (about 7,500 respondents a year, non-institutional population
  aged 15 and over), five-year average 2021/2025. Table 2: percentage "Totaal gelovig", "Rooms-kaholiek" (sic),
  "Protestants", "Islam", "Ander geloof" for the Netherlands, the provinces and the COROP regions with at least 300
  observations. Percentages only (one decimal), no counts.
- **Use**: religion of the Netherlands (QUESTIONS.md Q79 = A), see pipeline/transform_cbs_netherlands_religion.py.
- **Files**:
  - `{name}` ({size} bytes, SHA-256 {sha})
"""


def main() -> int:
    page = requests.get(PAGE, headers=HEADERS, timeout=60)
    page.raise_for_status()
    links = sorted(set(re.findall(r'href="([^"]*religie[^"]*\.xlsx)"', page.text)))
    if len(links) != 1:
        raise ValueError(f"expected one workbook link, found {links}")
    url = urljoin(PAGE, links[0])
    r = requests.get(url, headers=HEADERS, timeout=120)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise ValueError("not an xlsx file")
    OUT.mkdir(parents=True, exist_ok=True)
    name = url.rsplit("/", 1)[-1]
    (OUT / name).write_bytes(r.content)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(page=PAGE, url=url, date=dt.date.today().isoformat(), name=name,
                                                    size=len(r.content), sha=hashlib.sha256(r.content).hexdigest()),
                                   encoding="utf-8")
    print(OUT / name, len(r.content), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
