"""Storting election 2025 (Statistics Norway, table 08092) -> common long format, election mode (Q164).

Valid votes per party for the whole country (NUTS 0 "NO") and every municipality (GISCO LAU 2024, `NO_<code>`).
The 19 electoral districts are the counties before the 2020 reform and match no NUTS 2024 region one to one, so they
are not used (the NUTS 3 view keeps EU-NED). Party names in Norwegian as published; English names from SSB's English
table. The municipalities must add up to the national total (checked).

Output: data/processed/norge_ssb_storting.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_ssb_storting.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "norge" / "ssb_storting"
SOURCE_ID = "norge/ssb_storting"
OUT = schema.PROCESSED_DIR / "norge_ssb_storting.csv"
COUNTRY = "NO"
YEAR = 2025


def load() -> tuple[pd.DataFrame, dict[str, str]]:
    d = json.loads((RAW / f"08092_{YEAR}.json").read_text(encoding="utf-8"))
    dims = d["id"]
    if dims[:2] != ["Region", "PolitParti"]:
        raise ValueError(f"unexpected dimensions {dims}")
    reg, par = (d["dimension"][k]["category"] for k in dims[:2])
    regions = sorted(reg["index"], key=reg["index"].get)
    parties = sorted(par["index"], key=par["index"].get)
    values = d["value"]
    rows = [[r, par["label"][p], values[i * len(parties) + j]]
            for i, r in enumerate(regions) for j, p in enumerate(parties)]
    df = pd.DataFrame(rows, columns=["code", "party", "votes"])
    meta = json.loads((RAW / "08092_meta_en.json").read_text(encoding="utf-8"))
    v = next(x for x in meta["variables"] if x["code"] == "PolitParti")
    en_by_code = dict(zip(v["values"], v["valueTexts"]))
    labels = {par["label"][p]: en_by_code.get(p, par["label"][p]) for p in parties}
    return df, labels


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    df, labels = load()
    df = df[df["votes"].notna() & (df["votes"] > 0)]
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    nat = df[df["code"] == "0"]
    mun = df[df["code"].str.fullmatch(r"\d{4}")]
    if abs(mun["votes"].sum() - nat["votes"].sum()) > 0.5:
        raise ValueError("municipalities do not add up to the national total")
    rows = []
    for code, g in [("0", nat), *mun.groupby("code")]:
        rid, level = (COUNTRY, "NUTS0") if code == "0" else (f"NO_{code}", "LAU")
        if level == "LAU" and rid not in lau_ids:
            raise ValueError(f"municipality {code} not in LAU 2024")
        total = g["votes"].sum()
        rows += [[rid, level, YEAR, p, float(v), float(v) / total] for p, v in zip(g["party"], g["votes"])]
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
