"""Download the official result of the UK general election of 4 July 2024 by candidate (House of Commons Library,
electionresults.parliament.uk), election mode (QUESTIONS.md Q164.1, option B1 approved by the user 2026-12-10).

Writes  data/raw/uk/hocl_ge2024/{candidacies.csv, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_hocl_ge.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "uk" / "hocl_ge2024"
URL = "https://electionresults.parliament.uk/general-elections/6/candidacies.csv"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=300)
    r.raise_for_status()
    (OUT / "candidacies.csv").write_bytes(r.content)
    (OUT / "SOURCE.md").write_text(f"""# UK general election 2024 — official results by candidate (House of Commons Library)

- **Publisher**: House of Commons Library, election results site https://electionresults.parliament.uk/
  (general election of 4 July 2024: https://electionresults.parliament.uk/general-elections/6).
- **File**: `candidacies.csv` ({URL}); {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}.
- **Content**: votes of every candidate in the 650 constituencies (2024 boundaries), with the constituency's
  country and English region (GSS codes), its party as published ("Main party name") and the official total of
  valid votes. Constituencies lie wholly inside one country and one English region, so the votes are added up by
  country (UK nations) and by ITL 1 region exactly, without splitting any figure (QUESTIONS.md Q164.1 B1).
- **Kind of source**: official election result.
- **Reference date**: general election of 4 July 2024.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: Open Parliament Licence v3.0 (https://www.parliament.uk/site-information/copyright-parliament/open-parliament-licence/).
- **Reproduce**: `pipeline/download_hocl_ge.py`, then `pipeline/transform_hocl_ge.py`.
""", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
