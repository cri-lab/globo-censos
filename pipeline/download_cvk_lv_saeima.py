"""Download the official result of the Saeima election of 3 October 2026 (Central Election Commission of Latvia, CVK),
election mode (QUESTIONS.md Q164).

Saves the English results pages of dati.cvk.lv: the national page (it links every municipality) and the page of each
of the 42 municipalities and state cities plus "Ārvalstis" (the stations abroad). Each municipality page holds the
valid ballots per candidate list of the whole municipality (first table) and per polling station. The CVK states no
licence for this site: the pages are not versioned (.gitignore), regenerate them here.

Writes  data/raw/latvija/cvk_saeima/index.html, <district>_<municipality>.html and SOURCE.md

Usage:  .venv\\Scripts\\python.exe pipeline/download_cvk_lv_saeima.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "latvija" / "cvk_saeima"
BASE = "https://dati.cvk.lv/SV2026/"
INDEX = BASE + "en/velesanu-rezultati/"
HEADERS = {"User-Agent": "census-map-pipeline/1.0 (research; official statistics)"}
DISTRICTS = ("riga", "vidzeme", "latgale", "kurzeme", "zemgale")


def get(url: str) -> bytes:
    r = requests.get(url, timeout=120, headers=HEADERS)
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    index = get(INDEX)
    (OUT / "index.html").write_bytes(index)
    links = sorted(set(re.findall(r'href="(?:\.\./)*en/velesanu-rezultati/((?:%s)/[a-z0-9-]+)/"' % "|".join(DISTRICTS),
                                  index.decode("utf-8"))))
    if len(links) != 43:
        raise ValueError(f"expected 42 municipalities + abroad, found {len(links)}")
    lines = [f"  - `index.html`: {len(index)} bytes, SHA-256 {hashlib.sha256(index).hexdigest()}"]
    for link in links:
        body = get(INDEX + link + "/")
        name = link.replace("/", "_") + ".html"
        (OUT / name).write_bytes(body)
        lines.append(f"  - `{name}`: {len(body)} bytes, SHA-256 {hashlib.sha256(body).hexdigest()}")
        time.sleep(0.3)
    (OUT / "SOURCE.md").write_text(f"""# Saeima election 2026 — official results (Central Election Commission of Latvia)

- **Publisher**: Central Election Commission of Latvia (Centrālā vēlēšanu komisija, CVK); election of the 15th Saeima
  of 3 October 2026, results site {INDEX} (English version; final results, "Last updated at: 16.10.2026").
- **Files** (one HTML page per area: the first table gives the valid ballots per candidate list of the whole area, the
  next ones each polling station):
{chr(10).join(lines)}
- **Content**: final result of all 1,059 polling stations. `riga_arvalstis` holds the stations abroad: part of the
  national total, of no municipality. The 42 domestic pages are the municipalities and state cities of the
  Administrative Territories and Populated Areas Law as amended on 13 June 2024 (https://likumi.lv/ta/id/315654):
  Varakļāni town, Varakļāni parish and Murmastiene parish (the former Varakļāni municipality, LAU 2024 LV_0055000)
  belong to Madona municipality from the 2025 municipal elections, so its page covers LAU 2024 LV_0038000 +
  LV_0055000 (boundary version LVMERGE2025, pipeline/transform_boundaries_latvia_madona.py); the station addresses on
  the CVK pages confirm it ("Varakļāni, Madonas nov.", "Murmastienes pag., Madonas nov.", "Varakļānu pag., Madonas nov.").
  The CVK's percentages are of the valid envelopes; the map's shares are of the valid ballots for lists.
- **Kind of source**: official election result.
- **Reference date**: election of 3 October 2026.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: none stated on dati.cvk.lv (earlier CVK open datasets on data.gov.lv are CC0). Shown with citation
  ("Centrālā vēlēšanu komisija, dati.cvk.lv"); the pages are not versioned.
- **Reproduce**: `pipeline/download_cvk_lv_saeima.py`, then `pipeline/transform_cvk_lv_saeima.py`.
""", encoding="utf-8")
    print(OUT, len(links))
    return 0


if __name__ == "__main__":
    sys.exit(main())
