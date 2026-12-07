r"""Population of Portugal and its NUTS 2 regions on 31 December 2023 (INE 0012903), the date of the residence-permit
table on the map (portugal/ine_foreign_residents).

User decision 2026-12-07: a foreign-only table's uncovered people (Portuguese citizens and foreigners without a
permit) are shown as the official population minus the people counted only with a population of the SAME reference
date. Same reading and checks as population_ine_portugal.py (Portugal, the 9 NUTS 2 regions adding up exactly, and
the NUTS 3 regions that are a whole NUTS 2 region). The municipalities need nothing: their population
(portugal/ine_population_municipal) is already of 31 December 2023.

Reads   data/raw/portugal/ine_estimativas_match/0012903.2023.PT.json (download_ine_portugal_match.py)
Writes  data/processed/population_matched/portugal_ine_foreign_residents.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from population_ine_portugal import build, read  # noqa: E402

RAW = schema.RAW_DIR / "portugal" / "ine_estimativas_match" / "0012903.2023.PT.json"
FOR_SOURCE = "portugal/ine_foreign_residents"
OUT = schema.PROCESSED_DIR / "population_matched" / "portugal_ine_foreign_residents.csv"


def main() -> int:
    year, values = read(RAW)
    if year != 2023:
        raise SystemExit(f"expected 2023, got {year}")
    out = build(year, values)
    out["for_source"] = FOR_SOURCE
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}; Portugal {values['PT']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
