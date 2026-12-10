"""Chamber of Representatives election 2024 (IBZ open-data API) -> common long format, election mode (Q164).

Votes per list for Belgium (NUTS 0 "BE", the Kingdom level) and every municipality (GISCO LAU 2024, `BE_<NIS code>`).
List names as published at each level (partyLabel; a list may carry another label in another constituency, e.g.
PVDA / PTB). Share = votes / valid votes for lists. The "E5" units (Belgians abroad, per constituency) and the votes
of Belgians abroad cast at embassies are in the national result only. Checked: lists add up to the valid votes.

Output: data/processed/belgie_ibz_chamber.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_ibz_chamber.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "belgie" / "ibz_chamber" / "chamber2024_levels.json"
SOURCE_ID = "belgie/ibz_chamber"
OUT = schema.PROCESSED_DIR / "belgie_ibz_chamber.csv"
COUNTRY = "BE"
YEAR = 2024


def rows_of(level_rec: dict, rid: str, level: str) -> list[list]:
    votes = {}
    for e in level_rec["electionLists"]:
        votes[e["partyLabel"].strip()] = votes.get(e["partyLabel"].strip(), 0) + e["nrOfVotes"]
    total = sum(votes.values())
    if level == "NUTS0" and total != level_rec["nrOfValidVotes"]:
        raise ValueError("national lists do not add up to the valid votes")
    return [[rid, level, YEAR, k, float(v), v / total] for k, v in votes.items() if v > 0]


def build():
    levels = json.loads(RAW.read_text(encoding="utf-8"))
    nat = [x for x in levels if x["description"] == "Country"]
    if len(nat) != 1:
        raise ValueError("expected one Kingdom level")
    rows = rows_of(nat[0], COUNTRY, "NUTS0")
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    mun = []
    for x in levels:
        if x["description"] != "Municipality" or x["nisCode"] % 1000 == 998:   # xx998 = E5, Belgians abroad
            continue
        rid = f"BE_{x['nisCode']:05d}"
        if rid not in lau_ids:
            raise ValueError(f"municipality {rid} not in LAU 2024")
        mun += rows_of(x, rid, "LAU")
    missing = lau_ids - {r[0] for r in mun}
    if missing:
        raise ValueError(f"municipalities without a result: {sorted(missing)[:5]}")
    cols = ["region_id", "level", "year", "category", "value", "share"]
    data = pd.concat([oe.with_gaps(pd.DataFrame(rows, columns=cols)),
                      oe.with_gaps(pd.DataFrame(mun, columns=cols), bv="LAU2024")], ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
