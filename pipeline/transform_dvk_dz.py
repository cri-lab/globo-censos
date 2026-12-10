"""Slovenian National Assembly election 2026 (DVK) -> common long format, election mode (Q164).

Votes per list for Slovenia (NUTS 0 "SI"). Share = votes / valid votes (the sum of the list votes, `velj`). List
names as published (full name, `naz`).

Output: data/processed/eslovenia_dvk_dz.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_dvk_dz.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "eslovenia" / "dvk_dz" / "rezultati.json"
SOURCE_ID = "eslovenia/dvk_dz"
OUT = schema.PROCESSED_DIR / "eslovenia_dvk_dz.csv"
COUNTRY, YEAR = "SI", 2026


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    j = json.loads(RAW.read_text(encoding="utf-8"))
    lists = j["slovenija"]
    valid = sum(x["gl"] for x in lists)
    if valid != j["velj"]:
        raise ValueError(f"list votes {valid} != valid votes {j['velj']}")
    rows = [[COUNTRY, "NUTS0", YEAR, x["naz"], float(x["gl"]), x["gl"] / valid] for x in lists if x["gl"] > 0]
    data = oe.with_gaps(pd.DataFrame(rows, columns=["region_id", "level", "year", "category", "value", "share"]))
    fams, labels = {COUNTRY: {}}, {}
    short = {x["naz"]: x["knaz"] for x in lists}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fam, lab = oe.family_and_label(COUNTRY, p)
        if fam == "Unaligned":   # EU-NED may know the list by its short name (SDS, SVOBODA...)
            fam, lab2 = oe.family_and_label(COUNTRY, short[p])
            lab = lab2 if lab2 != short[p] else lab
        fams[COUNTRY][p], labels[p] = fam, lab
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
