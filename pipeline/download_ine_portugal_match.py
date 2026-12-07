"""Download Portugal's resident population by NUTS 2 on 31 December 2023 (INE indicator 0012903, annual estimates),
the date of the residence-permit table on the map (portugal/ine_foreign_residents, 31 Dec 2023).

Used only as the same-date population of that foreign-only table (user decision 2026-12-07,
population_match_ine_portugal.py). Same indicator and API as download_ine_portugal.py, another year.

Writes data/raw/portugal/ine_estimativas_match/0012903.2023.PT.json + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://www.ine.pt/ine/json_indicador"
VARCD, YEAR = "0012903", 2023
OUT = schema.RAW_DIR / "portugal" / "ine_estimativas_match"
URL = f"{API}/pindica.jsp?op=2&varcd={VARCD}&Dim1=S7A{YEAR}&Dim3=T&Dim4=T&lang=PT"

SOURCE_MD = """# Statistics Portugal (INE) — resident population by place of residence (NUTS 2024), 31 December {year}

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal), database (BDD).
- **Indicator**: {varcd} — Resident population (No.) by Place of residence (NUTS - 2024), Sex and Age; Annual
  (https://www.ine.pt/xurl/indx/{varcd}).
- **API**: {url} (JSON, no key).
- **Selection**: every published place of residence (Portugal, NUTS 1, NUTS 2 of NUTS 2024), both sexes, all ages,
  year {year}.
- **Download date**: {today}
- **Reference date**: 31 December {year} (annual estimates of resident population).
- **Licence**: as `data/raw/portugal/ine_estimativas/SOURCE.md` (INE terms of use, source cited "Fonte: INE").
- **File**: `{name}` ({size} bytes, SHA-256 {sha})
- **Use**: same-date population of the residence-permit table (portugal/ine_foreign_residents, 31 Dec {year}), read
  by `pipeline/population_match_ine_portugal.py` (user decision 2026-12-07).
"""


def main() -> int:
    r = requests.get(URL, headers={"User-Agent": "census-globe-pipeline"}, timeout=180)
    r.raise_for_status()
    data = r.json()
    if not data or not data[0].get("Dados", {}).get(str(YEAR)):
        raise RuntimeError(f"no data for {YEAR}: {str(data)[:300]}")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{VARCD}.{YEAR}.PT.json"
    content = json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8")
    path.write_bytes(content)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        year=YEAR, varcd=VARCD, url=URL, today=date.today().isoformat(), name=path.name, size=len(content),
        sha=hashlib.sha256(content).hexdigest()), encoding="utf-8")
    print(path, len(data[0]["Dados"][str(YEAR)]), "cells")
    return 0


if __name__ == "__main__":
    sys.exit(main())
