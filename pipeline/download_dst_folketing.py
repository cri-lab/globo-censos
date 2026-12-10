"""Download the official results of the 2026 Folketing election by municipality (Statistics Denmark, StatBank).

Tables FV26TOT (whole of Denmark) and FVKOM (municipalities, 2026), Danish and English labels with codes.

Writes  data/raw/danmark/dst_folketing/{FV26TOT_da.csv, FVKOM_2026_da.csv, VALRES_en.json, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_dst_folketing.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "danmark" / "dst_folketing"
API = "https://api.statbank.dk/v1"
YEAR = "2026"


def data(table: str, area: list[str]) -> bytes:
    r = requests.post(f"{API}/data", timeout=120, json={
        "table": table, "format": "BULK", "lang": "da", "valuePresentation": "CodeAndValue",
        "variables": [{"code": "VALRES", "values": ["*"]}, {"code": "OMRÅDE", "values": area},
                      {"code": "Tid", "values": [YEAR]}]})
    r.raise_for_status()
    if not r.content.startswith("VALRES;".encode()):
        raise ValueError(f"{table}: unexpected answer {r.content[:200]!r}")
    return r.content


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    bodies = {"FV26TOT_da.csv": data("FV26TOT", ["0"]), f"FVKOM_{YEAR}_da.csv": data("FVKOM", ["*"]),
              "VALRES_en.json": requests.get(f"{API}/tableinfo/FVKOM?format=JSON&lang=en", timeout=60).content}
    for name, body in bodies.items():
        (OUT / name).write_bytes(body)
        files.append(f"  - `{name}`: {len(body)} bytes, SHA-256 {hashlib.sha256(body).hexdigest()}")
    (OUT / "SOURCE.md").write_text(f"""# Folketing election {YEAR} — votes by party, whole country and municipalities (Statistics Denmark)

- **Publisher**: Statistics Denmark (DST), StatBank tables FV26TOT "Folketingsvalg 2026" and FVKOM "Folketingsvalg
  efter kommune" (https://www.statbank.dk/FV26TOT, https://www.statbank.dk/FVKOM), via the StatBank API ({API}).
- **Files**:
{chr(10).join(files)}
  CSV in Danish with codes ("<code> <text>"): FV26TOT for all of Denmark (area 0), FVKOM for every municipality,
  election year {YEAR}; `VALRES_en.json` = English description of FVKOM, for the party names in English.
- **Content**: valid votes per party list (and candidates outside the parties), invalid votes by reason and number of
  voters, Folketing election of {YEAR}. Denmark only: the Faroe Islands and Greenland elect their own
  members separately. Postal (advance) votes are counted in the voter's municipality.
- **Kind of source**: official election statistics.
- **Reference date**: Folketing election of {YEAR}.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: DST open data, Creative Commons Attribution 4.0 (https://www.dst.dk/en/OmDS/omdatabanken/licens);
  source "Statistics Denmark".
- **Reproduce**: `pipeline/download_dst_folketing.py`, then `pipeline/transform_dst_folketing.py`.
""", encoding="utf-8")
    print(OUT, "ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
