"""Download the final result of the 2024 Austrian National Council election (Federal Ministry of the Interior, BMI).

"Endgültiges Ergebnis" as decided by the Federal Electoral Board on 16 October 2024, with the results of every
municipality and the postal-vote cards counted by the district electoral boards, as one xlsx.

Writes  data/raw/oesterreich/bmi_nrw/{endgueltiges_ergebnis_nrw2024.xlsx, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_bmi_nrw.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "oesterreich" / "bmi_nrw"
PAGE = "https://www.bmi.gv.at/412/Nationalratswahlen/Nationalratswahl_2024/"
URL = PAGE + "files/endgueltiges_ergebnis_beschluss_bundeswahlbehoerde_16102024.xlsx"
NAME = "endgueltiges_ergebnis_nrw2024.xlsx"
OGD = "https://www.data.gv.at/katalog/dataset/e40e3b00-1a98-4338-acb7-42547e6fee55"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=120)
    r.raise_for_status()
    if not r.content.startswith(b"PK"):
        raise ValueError("not an xlsx file")
    (OUT / NAME).write_bytes(r.content)
    (OUT / "SOURCE.md").write_text(f"""# National Council election 2024 — final result (Austrian Federal Ministry of the Interior)

- **Publisher**: Bundesministerium für Inneres (BMI), election page {PAGE}.
- **File**: `{NAME}` ({URL}), {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}: final result
  decided by the Federal Electoral Board on 16 October 2024, per area code (GKZ): Austria (G00000), the nine Länder
  (G<n>0000), the regional constituencies, the municipalities and, per constituency, the postal-vote cards counted by
  the district electoral boards ("Wahlkarten - ...", G…99).
- **Content**: votes per party (abbreviations as published) in the election of 29 September 2024. Postal-vote cards
  counted by the district electoral boards (3.6 % of the valid votes) are in the Land and national results but in
  no municipality; Vienna is a Land and a municipality at once.
- **Kind of source**: official election result.
- **Reference date**: election of 29 September 2024.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: CC BY 4.0, as the BMI publishes its results of this election as open data ("Ergebnisse der
  Nationalratswahl 2024 (BMI)", {OGD}); source "Bundesministerium für Inneres".
- **Reproduce**: `pipeline/download_bmi_nrw.py`, then `pipeline/transform_bmi_nrw.py`.
""", encoding="utf-8")
    print(OUT / NAME, len(r.content))
    return 0


if __name__ == "__main__":
    sys.exit(main())
