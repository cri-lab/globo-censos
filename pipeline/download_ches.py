"""Download the 2024 Chapel Hill Expert Survey (CHES), used only for the party family of parties ParlGov 2024 does
not classify yet (election mode, QUESTIONS.md Q164.3 option C: TISZA, BSW, Motoristé...).

Writes  data/raw/world/ches_2024/{CHES_2024_final_v2.csv, CHES.2024.Codebook.pdf, SOURCE.md}
The CHES site states no licence (only how to cite it): the files are not versioned (.gitignore), regenerate them.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ches.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "world" / "ches_2024"
BASE = "https://github.com/chesdata/chesdata.github.io/releases/download/ches-europe/"
FILES = ["CHES_2024_final_v2.csv", "CHES.2024.Codebook.pdf"]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FILES:
        r = requests.get(BASE + name, timeout=120)
        r.raise_for_status()
        (OUT / name).write_bytes(r.content)
        lines.append(f"  - `{name}` ({BASE}{name}); {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}.")
    (OUT / "SOURCE.md").write_text(f"""# Chapel Hill Expert Survey 2024 (reference file for the election mode)

Not map data: only the party family (`family`, codebook p. 3) of parties that ParlGov 2024 does not classify yet,
mapped to ParlGov's families in `pipeline/election_families.py` (QUESTIONS.md Q164.3, option C, approved by the user
2026-12-10).

- **Publisher**: Chapel Hill Expert Survey, https://www.chesdata.eu/ches-europe
- **Files**:
{chr(10).join(lines)}
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: none stated on the site (only a request to cite). Used with citation; the files are not versioned
  (regenerate them with the script).
- **Please cite**: Rovny, Jan, Jonathan Polk, Ryan Bakker, Liesbet Hooghe, Seth Jolly, Gary Marks, Marco
  Steenbergen, and Milada Anna Vachudova. 2025. "The 2024 Chapel Hill Expert Survey on political party
  positioning." Electoral Studies, https://doi.org/10.1016/j.electstud.2025.102981
- **Reproduce**: `pipeline/download_ches.py`.
""", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
