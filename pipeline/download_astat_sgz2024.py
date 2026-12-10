"""Download ASTAT "astat info 56/2024 - Ergebnisse Sprachgruppenzählung 2024" (South Tyrol language-group census).

QUESTIONS.md Q149 = A (user, 2026-12-10). Every resident of the Autonomous Province of Bolzano/Bozen holding Italian
citizenship on 30 September 2023 had to declare (or aggregate to) one of the three language groups (Statute of
Autonomy, art. 89). The report has the provincial counts (Tab. 1) and, per municipality, the shares of the valid
declarations in 2011 (population census) and 2024 (Tab. 2). The PDF is kept with its text (`pdftotext -raw`, pages
5-8; Xpdf/Poppler, shipped with Git for Windows as /mingw64/bin/pdftotext), which the transform reads.

Writes  data/raw/italia/astat_sgz2024/mit56_2024.pdf + mit56_2024.p5-8.txt + SOURCE.md
Raw files not versioned (reuse terms not confirmed): regenerate with this script.

Usage:  .venv/Scripts/python.exe pipeline/download_astat_sgz2024.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

HEADERS = {"User-Agent": "census-globe-pipeline"}
RAW = schema.RAW_DIR / "italia" / "astat_sgz2024"
PAGE = "https://astat.provincia.bz.it/de/publikationen/ergebnisse-sprachgruppenzahlung-2024"
URL = ("https://assets-eu-01.kc-usercontent.com/b5376750-8076-01cf-17d2-d343e29778a7/"
       "5deec178-b2a3-4e2d-8795-d37635c7e0f7/pressnote_1160209_mit56_2024.pdf")
PDF = RAW / "mit56_2024.pdf"
TXT = RAW / "mit56_2024.p5-8.txt"

SOURCE_MD = """# ASTAT — astat info 56/2024: Ergebnisse Sprachgruppenzählung 2024 / Risultati censimento linguistico 2024

- **Publisher**: Landesinstitut für Statistik / Istituto provinciale di statistica (ASTAT), Autonomous Province of
  Bolzano/Bozen - South Tyrol; published 6 December 2024 ({page}).
- **Files**:
  - `{pdf}` — {url} ({pdf_size} bytes, SHA-256 {pdf_sha})
  - `{txt}` — text of pages 5-8 by `pdftotext -raw -enc UTF-8` ({tool}) ({txt_size} bytes, SHA-256 {txt_sha})
- **Content**: language-group census 2024 (declarations of belonging to, or aggregation with, the Italian, German or
  Ladin language group; residents holding Italian citizenship on 30 September 2023; 450,373 valid declarations).
  Tab. 1: valid declarations by language group, absolute values (province). Tab. 2: per municipality (116), share of
  each group in the valid declarations, 2011 (population census) and 2024, in per cent with two decimals; the
  municipalities' counts are not published.
- **Reference dates**: 30 September 2023 (declared in 2024: shown as 2024) and 9 October 2011 (census 2011).
- **Download date**: {date}
- **Licence**: shown citing the source (ASTAT); reuse terms not confirmed, so the **raw files are not versioned**:
  regenerate with `pipeline/download_astat_sgz2024.py`.
- **Transform**: `pipeline/transform_astat_sgz2024.py` -> `data/processed/europa_astat_sgz2024.csv`
  (variable `language_group_declaration`: LAU 2024 municipalities, NUTS 3 ITH10, NUTS 2 ITH1).
"""


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, headers=HEADERS, timeout=300)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF"):
        raise ValueError("not a PDF")
    PDF.write_bytes(r.content)
    tool = shutil.which("pdftotext")
    if not tool:
        print("pdftotext not found (Xpdf/Poppler; Git for Windows ships /mingw64/bin/pdftotext)")
        return 1
    subprocess.run([tool, "-raw", "-enc", "UTF-8", "-f", "5", "-l", "8", str(PDF), str(TXT)], check=True)
    version = subprocess.run([tool, "-v"], capture_output=True, text=True).stderr.splitlines()[0].strip()
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(
        page=PAGE, pdf=PDF.name, url=URL, pdf_size=PDF.stat().st_size, pdf_sha=sha(PDF), txt=TXT.name,
        tool=version, txt_size=TXT.stat().st_size, txt_sha=sha(TXT), date=dt.date.today().isoformat()),
        encoding="utf-8")
    print(f"Saved {PDF} and {TXT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
