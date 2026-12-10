"""Riksdag election 2026 (Statistics Sweden, ME0104T3) -> common long format, election mode (Q164).

Votes per party for Sweden (NUTS 0 "SE") and every municipality (GISCO LAU 2024, `SE_<code>`); share = votes / valid
votes (parties + "övriga partier"). Constituencies (no NUTS units) are not used. Party names in Swedish as published,
English names from SCB's English table. The municipalities must add up to the national figures (checked).

Output: data/processed/sverige_scb_riksdag.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_scb_riksdag.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "sverige" / "scb_riksdag"
SOURCE_ID = "sverige/scb_riksdag"
OUT = schema.PROCESSED_DIR / "sverige_scb_riksdag.csv"
COUNTRY = "SE"
YEAR = 2026
NOT_VOTES = {"OGILTIGA", "VALSKOLKARE"}   # invalid ballots, non-voters
NATIONAL = "VR00"


def load() -> tuple[pd.DataFrame, dict[str, str]]:
    d = json.loads((RAW / f"ME0104T3_{YEAR}.json").read_text(encoding="utf-8"))
    if d["id"][:2] != ["Region", "Partimm"]:
        raise ValueError(f"unexpected dimensions {d['id']}")
    reg, par = (d["dimension"][k]["category"] for k in d["id"][:2])
    regions = sorted(reg["index"], key=reg["index"].get)
    parties = sorted(par["index"], key=par["index"].get)
    v = d["value"]
    df = pd.DataFrame([[r, p, par["label"][p], v[i * len(parties) + j]]
                       for i, r in enumerate(regions) for j, p in enumerate(parties)],
                      columns=["code", "pcode", "party", "votes"])
    meta = json.loads((RAW / "ME0104T3_meta_en.json").read_text(encoding="utf-8"))
    pv = next(x for x in meta["variables"] if x["code"] == "Partimm")
    en = dict(zip(pv["values"], pv["valueTexts"]))
    labels = {par["label"][p]: en.get(p, par["label"][p]) for p in parties}
    return df[~df["pcode"].isin(NOT_VOTES)], labels


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    df, labels = load()
    df = df[df["votes"].notna() & (df["votes"] > 0)]
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    nat = df[df["code"] == NATIONAL]
    mun = df[df["code"].str.fullmatch(r"\d{4}")]
    if abs(mun["votes"].sum() - nat["votes"].sum()) > 0.5:
        raise ValueError("municipalities do not add up to the national figures")
    rows = []
    for code, g in [(NATIONAL, nat), *mun.groupby("code")]:
        rid, level = (COUNTRY, "NUTS0") if code == NATIONAL else (f"SE_{code}", "LAU")
        if level == "LAU" and rid not in lau_ids:
            raise ValueError(f"municipality {code} not in LAU 2024")
        total = g["votes"].sum()
        rows += [[rid, level, YEAR, p, float(x), float(x) / total] for p, x in zip(g["party"], g["votes"])]
    data = pd.DataFrame(rows, columns=["region_id", "level", "year", "category", "value", "share"])
    data = pd.concat([oe.with_gaps(data[data["level"] == "NUTS0"]),
                      oe.with_gaps(data[data["level"] == "LAU"], bv="LAU2024")], ignore_index=True)
    fams = {COUNTRY: {}}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], eng = oe.family_and_label(COUNTRY, p)
        labels[p] = labels.get(p) or eng
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
