"""National Council election 2023 (ŠÚ SR, volby.statistics.sk) -> common long format, election mode (Q164).

Votes per party for Slovakia (NUTS 0 "SK", votes cast abroad included), and every municipality (GISCO LAU 2024 `SK_<6-digit code>`). Share = votes / valid votes (sum of the party votes, which
is how the office computes its shares). Party names as published.

Output: data/processed/slovensko_statistics_nrsr.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_statistics_sk_nrsr.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "slovensko" / "statistics_nrsr"
SOURCE_ID = "slovensko/statistics_nrsr"
OUT = schema.PROCESSED_DIR / "slovensko_statistics_nrsr.csv"
COUNTRY, YEAR = "SK", 2023
PARTY, VOTES = "Názov politického subjektu", "Počet platných hlasov"
ABROAD = 599999


def shares(df: pd.DataFrame, key: str, level: str, ids) -> list[list]:
    rows = []
    for k, g in df.groupby(key):
        rid = ids(k)
        if rid is None:
            continue
        valid = g[VOTES].sum()
        rows += [[rid, level, YEAR, p, float(v), v / valid] for p, v in zip(g[PARTY], g[VOTES]) if v > 0]
    return rows


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    nat = pd.read_csv(RAW / "NRSR2023_SK_tab03a.csv").assign(k=COUNTRY)
    reg = pd.read_csv(RAW / "NRSR2023_SK_tab03b.csv")
    mun = pd.read_csv(RAW / "NRSR2023_SK_tab03e.csv")
    # Checks: the municipalities plus abroad add up to the regions plus abroad, and to the national figure
    if mun[VOTES].sum() != nat[VOTES].sum():
        raise ValueError(f"municipal votes {mun[VOTES].sum()} != national {nat[VOTES].sum()}")
    if reg[VOTES].sum() != nat[VOTES].sum():
        raise ValueError("regional votes do not add up to the national figure")
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts3 = {oe.norm(n): r for n, r in zip(cat["name"], cat["region_id"]) if r.startswith("SK0") and len(r) == 5}
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])

    def region(name: str):
        if name == "Cudzina":
            return None
        return nuts3[oe.norm(name)]

    def municipality(code: int):
        if code == ABROAD:
            return None
        rid = f"SK_{code}"
        if rid not in lau_ids:
            raise ValueError(f"municipality {rid} not in LAU 2024")
        return rid

    # Regions (NUTS 3) are left to EU-NED, which has this election at NUTS 3 (two sources for one region, level and
    # year are not allowed); their names and totals are still checked.
    if any(region(n) is None and n != "Cudzina" for n in reg["Názov kraja"].unique()):
        raise ValueError("unknown region")
    rows = shares(nat, "k", "NUTS0", lambda k: k)
    m = shares(mun, "Kód obce", "LAU", municipality)
    cols = ["region_id", "level", "year", "category", "value", "share"]
    data = pd.concat([oe.with_gaps(pd.DataFrame(rows, columns=cols)),
                      oe.with_gaps(pd.DataFrame(m, columns=cols), bv="LAU2024")], ignore_index=True)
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
