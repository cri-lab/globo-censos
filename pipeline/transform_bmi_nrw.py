"""National Council election 2024 (BMI, final result) -> common long format, election mode (Q164).

Votes per party for Austria (NUTS 0 "AT"), the nine Länder (NUTS 2, matched by name) and every municipality (GISCO
LAU 2024, `AT_<GKZ>`; Vienna, a Land and a municipality at once, is the Land row G90000). Share = votes / valid
votes. Party abbreviations as published. Checked: parties add up to the valid votes in every row.

Output: data/processed/oesterreich_bmi_nrw.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_bmi_nrw.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

XLSX = schema.RAW_DIR / "oesterreich" / "bmi_nrw" / "endgueltiges_ergebnis_nrw2024.xlsx"
SOURCE_ID = "oesterreich/bmi_nrw"
OUT = schema.PROCESSED_DIR / "oesterreich_bmi_nrw.csv"
COUNTRY = "AT"
YEAR = 2024
VIENNA = "G90000"


def build():
    raw = pd.read_excel(XLSX, header=None, dtype=object)
    head = list(raw.iloc[0])
    if head[:6] != ["GKZ", "Gebietsname", "Wahlberechtigte", "Abgegebene", "Ungültige", "Gültige"]:
        raise ValueError(f"unexpected header {head[:6]}")
    parties = [(i, head[i]) for i in range(6, len(head), 2)]
    if any(head[i + 1] != "%" for i, _ in parties):
        raise ValueError("party columns are not (votes, %) pairs")
    d = raw.iloc[1:].dropna(subset=[0])
    d = d[d[0].astype(str).str.fullmatch(r"G\w{5}")]
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts = nuts[(nuts["level"] == "NUTS2") & nuts["region_id"].str.startswith(COUNTRY)]
    land_ids = {oe.norm(n): r for n, r in zip(nuts["name"], nuts["region_id"])}
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    rows, lands = [], 0
    for _, r in d.iterrows():
        gkz, name, valid = str(r[0]), str(r[1]), float(r[5])
        targets = []
        if gkz == "G00000":
            targets = [(COUNTRY, "NUTS0")]
        elif gkz[2:] == "0000":
            hit = land_ids.get(oe.norm(name))
            if hit is None:
                raise ValueError(f"Land {name!r} not in NUTS 2024")
            targets, lands = [(hit, "NUTS2")], lands + 1
            if gkz == VIENNA:
                targets.append(("AT_90001", "LAU"))
        elif gkz[1:].isdigit() and not gkz.endswith("99") and not gkz.endswith("00") and not gkz.startswith("G9"):
            rid = f"AT_{gkz[1:]}"
            if rid not in lau_ids:
                raise ValueError(f"municipality {gkz} {name} not in LAU 2024")
            targets = [(rid, "LAU")]
        if not targets:
            continue
        votes = [(p, float(r[i])) for i, p in parties]
        if abs(sum(v for _, v in votes) - valid) > 0.5:
            raise ValueError(f"{gkz}: parties do not add up to the valid votes")
        for rid, level in targets:
            rows += [[rid, level, YEAR, p, v, v / valid] for p, v in votes if v > 0]
    if lands != 9:
        raise ValueError(f"{lands} Länder")
    df = pd.DataFrame(rows, columns=["region_id", "level", "year", "category", "value", "share"])
    missing = lau_ids - set(df.loc[df["level"] == "LAU", "region_id"])
    if missing:
        raise ValueError(f"municipalities without a result: {sorted(missing)[:5]}")
    data = pd.concat([oe.with_gaps(df[df["level"] != "LAU"]), oe.with_gaps(df[df["level"] == "LAU"], bv="LAU2024")],
                     ignore_index=True)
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
