"""Parliamentary elections (Statistics Finland, StatFin 13sw) -> common long format, election mode (Q164).

- Newest election (2023): votes per party for the whole country (NUTS 0 "FI") and every municipality (GISCO LAU 2024,
  `FI_<code>`); the municipalities must add up to the national figures (checked).
- Older elections 1999-2019 (timeline): whole country only, as their municipal division differs from today's.
Party abbreviations as published in Finnish; English names from the same party in EU-NED where linked.

Output: data/processed/suomi_statfi_evaa.csv and suomi_statfi_evaa_timeline.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_statfi_evaa.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "suomi" / "statfi_evaa"
SOURCE_ID = "suomi/statfi_evaa"
OUT = schema.PROCESSED_DIR / "suomi_statfi_evaa.csv"
OUT_TL = schema.PROCESSED_DIR / "suomi_statfi_evaa_timeline.csv"
COUNTRY = "FI"
YEARS = [1999, 2003, 2007, 2011, 2015, 2019, 2023]
TOTAL = "SSS"
REG, PAR = "kunta_109_20230101", "puolue_19_20230101"


def load(year: int) -> pd.DataFrame:
    d = json.loads((RAW / f"13sw_{year}.json").read_text(encoding="utf-8"))
    sizes = dict(zip(d["id"], d["size"]))
    if any(sizes[k] != 1 for k in d["id"] if k not in (REG, PAR)) or d["id"].index(PAR) > d["id"].index(REG):
        raise ValueError(f"{year}: unexpected dimensions {sizes}")
    reg, par = d["dimension"][REG]["category"], d["dimension"][PAR]["category"]
    regions = sorted(reg["index"], key=reg["index"].get)
    parties = sorted(par["index"], key=par["index"].get)
    v = d["value"]
    return pd.DataFrame([[r, p, par["label"][p], v[j * len(regions) + i]]
                         for j, p in enumerate(parties) for i, r in enumerate(regions)],
                        columns=["code", "pcode", "party", "votes"])


def rows_of(g: pd.DataFrame, rid: str, level: str, year: int) -> list[list]:
    total = g.loc[g["pcode"] == TOTAL, "votes"].iloc[0]
    p = g[(g["pcode"] != TOTAL) & g["votes"].notna() & (g["votes"] > 0)]
    if abs(p["votes"].sum() - total) > 0.5:
        raise ValueError(f"{rid} {year}: parties {p['votes'].sum()} != total {total}")
    return [[rid, level, year, n, float(x), float(x) / total] for n, x in zip(p["party"], p["votes"])]


def build():
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    cols = ["region_id", "level", "year", "category", "value", "share"]
    current, older = [], []
    for year in YEARS:
        d = load(year)
        nat = rows_of(d[d["code"] == TOTAL], COUNTRY, "NUTS0", year)
        if year != YEARS[-1]:
            older += nat
            continue
        current += nat
        mun = d[d["code"].str.fullmatch(r"\d{6}") & ~d["code"].str.endswith("0000")]
        mun = mun[mun.groupby("code")["votes"].transform(lambda s: s.fillna(0).sum()) > 0]
        rows = []
        for code, g in mun.groupby("code"):
            rid = f"FI_{code[3:]}"
            if rid not in lau_ids:
                raise ValueError(f"municipality {code} not in LAU 2024")
            rows += rows_of(g, rid, "LAU", year)
        if abs(sum(r[4] for r in rows) - sum(r[4] for r in nat)) > 0.5:
            raise ValueError("municipalities do not add up to the national figures")
        current_lau = rows
    cur = pd.concat([oe.with_gaps(pd.DataFrame(current, columns=cols)),
                     oe.with_gaps(pd.DataFrame(current_lau, columns=cols), bv="LAU2024")], ignore_index=True)
    tl = pd.DataFrame(older, columns=cols).assign(boundary_version="NUTS2024")
    labels, fams = {}, {COUNTRY: {}}
    for p in sorted(set(cur["category"]) | set(tl["category"])):
        if p != schema.NO_DATA_CATEGORY:
            fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
    return cur, tl, labels, fams


def main() -> int:
    cur, tl, labels, fams = build()
    oe.write(cur, OUT, SOURCE_ID, labels, fams)
    oe.write(oe.with_gaps_per_year(tl), OUT_TL, f"{SOURCE_ID}_timeline", labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
