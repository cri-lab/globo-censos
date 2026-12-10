"""Hungarian parliamentary election 2026, party lists (NVI) -> common long format, election mode (Q164).

Votes per party list (and national minority list) for Hungary (NUTS 0 "HU", postal votes from abroad included) and
the 20 counties incl. Budapest (NUTS 3, matched by the names in Megyek.json). List names as published (jlcs_nev). Checked: lists add up
to the valid votes everywhere, and counties + postal votes from abroad = the national result.

Output: data/processed/magyarorszag_nvi_ogy.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_nvi_ogy.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "magyarorszag" / "nvi_ogy"
SOURCE_ID = "magyarorszag/nvi_ogy"
OUT = schema.PROCESSED_DIR / "magyarorszag_nvi_ogy.csv"
COUNTRY = "HU"
YEAR = 2026


def load(name: str):
    return json.loads((RAW / name).read_text(encoding="utf-8"))["list"]


def build():
    lists = {x["tl_id"]: x["jlcs_nev"] for x in load("ListakEsJeloltek.json")}
    protocols = load("ListasJkv.json")
    maz = county_codes()
    rows, county_valid = [], 0
    nat = next(x for x in protocols if x["oszint"] == "5")
    letter = sum(t.get("level_szavazat", 0) for t in nat["tetelek"])
    for x in protocols:
        if x["oszint"] == "5":
            rid, level = COUNTRY, "NUTS0"
        else:
            rid, level = maz[x["maz"]], "NUTS3"
            county_valid += x["szl_ervenyes"]
        valid = x["szl_ervenyes"]
        if sum(t["osszes_szavazat"] for t in x["tetelek"]) != valid:
            raise ValueError(f"{rid}: lists do not add up to the valid votes")
        rows += [[rid, level, YEAR, lists[t["tl_id"]], float(t["osszes_szavazat"]), t["osszes_szavazat"] / valid]
                 for t in x["tetelek"] if t["osszes_szavazat"] > 0]
    if county_valid + letter != nat["szl_ervenyes"]:
        raise ValueError("counties + postal votes from abroad != national result")
    data = oe.with_gaps(pd.DataFrame(rows, columns=["region_id", "level", "year", "category", "value", "share"]))
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
    return data, labels, fams


def county_codes() -> dict[str, str]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    cat = cat[(cat["level"] == "NUTS3") & cat["region_id"].str.startswith(COUNTRY)]
    by_name = {oe.norm(n): r for n, r in zip(cat["name"], cat["region_id"])}
    out = {}
    for c in load("Megyek.json"):
        maz, name = c["leiro"]["maz"], c["leiro"]["nev"]
        hits = [r for n, r in by_name.items() if n == oe.norm(name)]
        if len(hits) != 1:
            raise ValueError(f"county {maz} {name!r}: {hits}")
        out[maz] = hits[0]
    if len(set(out.values())) != len(by_name):
        raise ValueError("not every county matched once")
    return out


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
