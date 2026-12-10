"""Download the official results of the 2025 Chamber of Deputies election (Czech Statistical Office, volby.gov.cz).

Open data XML: vysledky.xml (Czech Republic and the 14 regions, with party names), vysledky_zahranici.xml (votes cast
abroad) and vysledky_okres_<NUTS>.xml for every district (results of each municipality); cnumnuts.csv lists the
districts.

Writes  data/raw/cesko/volby_ps/{vysledky.xml, vysledky_zahranici.xml, okresy/*.xml, cnumnuts.csv, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_volby_ps.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "cesko" / "volby_ps"
BASE = "https://volby.gov.cz/appdata/ps2025/odata"
CODES = "https://volby.gov.cz/opendata/ps2025/PS2025ciselniky20251005_csv.zip"
TERMS = "https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu"


def get(url: str) -> bytes:
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return r.content


def main() -> int:
    (OUT / "okresy").mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    n_files = 0
    with zipfile.ZipFile(io.BytesIO(get(CODES))) as z:
        nuts = z.read("csv/cnumnuts.csv")
    (OUT / "cnumnuts.csv").write_bytes(nuts)
    for name in ("vysledky.xml", "vysledky_zahranici.xml"):
        body = get(f"{BASE}/{name}")
        if b"OKRSKY_ZPRAC_PROC=\"100.00\"" not in body:
            raise ValueError(f"{name}: not all polling districts counted")
        (OUT / name).write_bytes(body)
        digest.update(body)
        n_files += 1
    districts = [c for c in pd.read_csv(io.BytesIO(nuts), sep=";", encoding="cp1250", dtype=str)["NUTS"] if len(c) == 6 and not c.startswith("CZZ")]   # CZZZZZ = abroad
    for code in districts:
        body = get(f"{BASE}/okresy/vysledky_okres_{code}.xml")
        (OUT / "okresy" / f"vysledky_okres_{code}.xml").write_bytes(body)
        digest.update(body)
        n_files += 1
    (OUT / "SOURCE.md").write_text(f"""# Chamber of Deputies election 2025 — official results (Czech Statistical Office)

- **Publisher**: Czech Statistical Office (ČSÚ), election server volby.gov.cz, open data of the election to the
  Chamber of Deputies of 3-4 October 2025 (https://volby.gov.cz/opendata/ps2025/ps2025_opendata.htm).
- **Files**: `vysledky.xml` ({BASE}/vysledky.xml: Czech Republic and the 14 regions, votes per party list),
  `vysledky_zahranici.xml` (votes cast abroad), `okresy/vysledky_okres_<district NUTS>.xml` ({len(districts)}
  districts: votes per party list in every municipality and city district), `cnumnuts.csv` (district code list, from
  {CODES}). {n_files} XML files, combined SHA-256 {digest.hexdigest()}.
- **Content**: final result (all polling districts counted). Votes cast abroad are part of the national result and of
  the region they are assigned to, but of no municipality. Municipalities with city districts (Prague, Brno,
  Ostrava...) are also given as a whole ("OBEC_S_MCMO").
- **Kind of source**: official election result.
- **Reference date**: election of 3-4 October 2025.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: CC BY 4.0 (ČSÚ, {TERMS}); source "Český statistický úřad, volby.gov.cz".
- **Reproduce**: `pipeline/download_volby_ps.py`, then `pipeline/transform_volby_ps.py`.
""", encoding="utf-8")
    print(OUT, n_files, "XML files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
