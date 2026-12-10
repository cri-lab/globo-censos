"""Download the official count of the 2025 Dutch House of Representatives election (Kiesraad, data.overheid.nl).

"Verkiezingsuitslag Tweede Kamer 2025 (Deel 1)": EML files of the central electoral committee (Totaaltelling:
national total; Telling_..._kieskring_*: every electoral district with the votes per list in each municipality and,
in 's-Gravenhage, the postal votes from abroad, "NBSB"). The zip is kept as published.

Writes  data/raw/nederland/kiesraad_tk/{TK2025_deel1.zip, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_kiesraad_tk.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "nederland" / "kiesraad_tk"
DATASET = "verkiezingsuitslag-tweede-kamer-2025"
API = f"https://data.overheid.nl/data/api/3/action/package_show?id={DATASET}"
PART = "Verkiezingsuitslag Tweede Kamer 2025 (Deel 1)"
NAME = "TK2025_deel1.zip"
CC0 = "http://creativecommons.org/publicdomain/zero/1.0/deed.nl"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = requests.get(API, timeout=60).json()["result"]
    if meta["license_id"] != CC0:
        raise ValueError(f"licence changed: {meta['license_id']}")
    url = next(r["url"] for r in meta["resources"] if r["name"] == PART)
    r = requests.get(url, timeout=300)
    r.raise_for_status()
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    if "Totaaltelling_TK2025.eml.xml" not in names:
        raise ValueError("Totaaltelling missing from the zip")
    (OUT / NAME).write_bytes(r.content)
    (OUT / "SOURCE.md").write_text(f"""# House of Representatives election 2025 — official count (Kiesraad)

- **Publisher**: Kiesraad (Electoral Council, central electoral committee), dataset "{DATASET}" on data.overheid.nl
  (https://data.overheid.nl/dataset/{DATASET}).
- **File**: `{NAME}` = "{PART}" ({url}), {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()};
  EML 5 files: `Totaaltelling_TK2025.eml.xml` (national total), `Kieskring tellingen/Telling_TK2025_kieskring_*.eml.xml`
  (each electoral district: votes per list in every municipality as established by the district committee; in
  's-Gravenhage also "NBSB", the postal votes from abroad), `Opmerkingen bestanden.txt` (notes of the Kiesraad).
- **Content**: votes per list in the election of 29 October 2025. The Caribbean public bodies (Bonaire, Saba, Sint
  Eustatius) are part of the national total but outside the map.
- **Kind of source**: official election result.
- **Reference date**: election of 29 October 2025.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: CC0 1.0 ({CC0}).
- **Reproduce**: `pipeline/download_kiesraad_tk.py`, then `pipeline/transform_kiesraad_tk.py`.
""", encoding="utf-8")
    print(OUT / NAME, len(r.content))
    return 0


if __name__ == "__main__":
    sys.exit(main())
