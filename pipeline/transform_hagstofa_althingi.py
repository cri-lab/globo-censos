"""Althingi general elections (Statistics Iceland, KOS02121) -> common long format, election mode (Q164).

Valid votes per party for Iceland (NUTS 0 "IS"): the newest election (2024) is the current figure, 1999-2021 the
timeline. Party names as published in Icelandic; "Aðrir og utan flokka" (others and non-party lists) is one published
row. Checked: parties add up to the published total ("Alls") in every year.

Output: data/processed/island_hagstofa_althingi.csv and island_hagstofa_althingi_timeline.csv
        (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_hagstofa_althingi.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "island" / "hagstofa_althingi"
SOURCE_ID = "island/hagstofa_althingi"
OUT = schema.PROCESSED_DIR / "island_hagstofa_althingi.csv"
OUT_TL = schema.PROCESSED_DIR / "island_hagstofa_althingi_timeline.csv"
COUNTRY = "IS"
TOTAL = "Alls"


def build():
    path = next(RAW.glob("KOS02121_*-*.json"))
    d = json.loads(path.read_text(encoding="utf-8"))
    if d["id"] != ["Atriði", "Flokkur", "Ár"] or d["size"][0] != 1:
        raise ValueError(f"unexpected dimensions {d['id']} {d['size']}")
    par, yr = d["dimension"]["Flokkur"]["category"], d["dimension"]["Ár"]["category"]
    parties = [par["label"][k] for k in sorted(par["index"], key=par["index"].get)]
    years = [int(yr["label"][k]) for k in sorted(yr["index"], key=yr["index"].get)]
    v = d["value"]
    rows = []
    for j, year in enumerate(years):
        votes = {p: v[i * len(years) + j] for i, p in enumerate(parties)}
        total = votes.pop(TOTAL)
        votes = {p: float(x) for p, x in votes.items() if x}
        if abs(sum(votes.values()) - total) > 0.5:
            raise ValueError(f"{year}: parties do not add up to the total")
        rows += [[COUNTRY, "NUTS0", year, p, x, x / total] for p, x in votes.items()]
    df = pd.DataFrame(rows, columns=["region_id", "level", "year", "category", "value", "share"])
    newest = df["year"].max()
    cur, tl = df[df["year"] == newest], df[df["year"] < newest]
    labels, fams = {}, {COUNTRY: {}}
    for p in sorted(df["category"].unique()):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
    return oe.with_gaps(cur), oe.with_gaps_per_year(tl), labels, fams


def main() -> int:
    cur, tl, labels, fams = build()
    oe.write(cur, OUT, SOURCE_ID, labels, fams)
    oe.write(tl, OUT_TL, f"{SOURCE_ID}_timeline", labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
