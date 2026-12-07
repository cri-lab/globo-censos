"""Download STATEC's census publication on languages (RP2021 N°8, "Linguistic diversity on the rise", English
edition, PDF) as published.

Its Table 1 "Population by main language in 2021 and 2011" (page 4) is the only published breakdown of the census
question "Which language do you think in and know best?" (one answer) for Luxembourg as a whole, for the censuses of
8 November 2021 and 1 February 2011. LUSTAT has no dataflow with the census language questions, and no table by
commune is published (only maps of single languages and the shares of three communes in Table 9).

Licence: Creative Commons CC0 1.0 (STATEC portal legal notice, https://statistiques.public.lu/en/support/notice.html;
STATEC asks reusers to cite it). The PDF (~4 MB) is versioned.

Usage: python download_statec_rp2021_language.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

URL = ("https://statistiques.public.lu/dam-assets/catalogue-publications/rp-2021/rp08-diversit-linguistique/"
       "rp08-02-02-en.pdf")
PAGE = "https://statistiques.public.lu/en/publications/series/rp-2021/2023/rp21-08-23.html"
RAW = schema.RAW_DIR / "luxembourg"
FOLDER = "statec_rp2021_language"
PDF = RAW / FOLDER / "rp08-02-02-en.pdf"

SOURCE_MD = """# STATEC Luxembourg — Census 2021, main language (RP2021 N°8 "Linguistic diversity on the rise")

- **Publisher**: STATEC (Institut national de la statistique et des études économiques du Grand-Duché de
  Luxembourg), with the University of Luxembourg (authors F. Fehlen, P. Gilles, L. Chauvel, I. Pigeron-Piroth,
  Y. Ferro, E. Le Bihan), series "Recensement de la population 2021 — Premiers résultats", N°8.
- **URL**: {url} (listed on {page})
- **Reference date**: census of 8 November 2021 (newest year); census of 1 February 2011 (timeline).
- **Download date**: {date}
- **Licence**: Creative Commons CC0 1.0 (STATEC portal legal notice, https://statistiques.public.lu/en/support/notice.html;
  STATEC asks reusers to cite it as the source). PDF versioned.
- **File**: `{name}` ({size} bytes, SHA-256 {sha})
- **Content used**: Table 1 "Population by main language in 2021 and 2011" (page 4): number of people by main language
  ("Which language do you think in and know best?", one answer) — Luxembourgish, Portuguese, French, English, Italian,
  German, Other language — and the total of valid answers (563 092 in 2021, 476 614 in 2011). Non-answers (10.4 % of
  the 643 941 inhabitants in 2021) and "not old enough to speak" (2.2 %) are outside the table: shares are of the
  valid answers. Read by `pipeline/transform_statec_rp2021_language.py` -> `language/main_language`, Luxembourg as a
  whole (LU = LU00 = LU000). The 2021 figures are source `luxembourg/{folder}`; the 2011 figures (timeline) are source
  `luxembourg/{folder}_timeline`, read from this same file.
"""
TIMELINE_MD = """# STATEC Luxembourg — Census 2011, main language (timeline)

Same file as the 2021 figures: see `data/raw/luxembourg/{folder}/SOURCE.md` (downloaded {date} by
`pipeline/download_statec_rp2021_language.py`). This source id covers the 2011 column of Table 1 (census of
1 February 2011), shown in the timeline (QUESTIONS.md Q84). Licence: Creative Commons CC0 1.0 (STATEC).
"""


def main() -> int:
    PDF.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers={"User-Agent": "census-globe-pipeline"}, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF"):
        raise ValueError("not a PDF")
    PDF.write_bytes(r.content)
    today = dt.date.today().isoformat()
    (PDF.parent / "SOURCE.md").write_text(SOURCE_MD.format(
        url=URL, page=PAGE, date=today, name=PDF.name, size=len(r.content),
        sha=hashlib.sha256(r.content).hexdigest(), folder=FOLDER), encoding="utf-8")
    tl = RAW / f"{FOLDER}_timeline"
    tl.mkdir(parents=True, exist_ok=True)
    (tl / "SOURCE.md").write_text(TIMELINE_MD.format(folder=FOLDER, date=today), encoding="utf-8")
    print(PDF, len(r.content), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
