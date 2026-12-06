"""Wales, Welsh Government PLASC (January 2026): pupils aged 5 and over by ethnic background -> common format, the
"pupils only" variant of the UK ethnicity mode (QUESTIONS.md Q83; Q86 = A, answered 2026-12-06).

Reads   data/raw/uk/statswales_plasc/ethnicity.csv   (download_statswales_plasc.py)
Writes  data/processed/uk_statswales_plasc.csv

  culture/ethnicity_pupils   the 20 published ethnic backgrounds, as published (incl. "Information refused" and
                             "Information not obtained")

Newest academic year only (2025/26, census day January 2026 -> year 2026). The Welsh Government rounds every count
to 5 and marks small groups "Confidential" (no figure); there is no total row per area. Option A of Q86: share =
published count / sum of the published counts of the area; confidential cells are left out of the base (each is a
group of fewer than five pupils; the panel note says so). Nothing is estimated. The CSV repeats some rows: exact
duplicates are dropped, any other repeat is an error. A group without a row for an area (e.g. no Roma pupils in
seven authorities) has no pupils there and gets no row, like the zero cells of the other sources.

Geography, as published: the 22 local authorities (UKLAD2023 W06..., matched by name) and Wales (the "Wales" row,
its own rounded figures, not the sum of the authorities) -> UKITL2021 TLL, re-coded to UKCTRY2023 / nation by
uk_nation.nation_rows like Scotland's pupil census. Every other area of both geometries is 'no data'.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/statswales_plasc"
YEAR = 2026
ACADEMIC_YEAR = "2025/26"
RAW = schema.RAW_DIR / "uk" / "statswales_plasc" / "ethnicity.csv"
OUT = schema.PROCESSED_DIR / "uk_statswales_plasc.csv"
LAD = ("UKLAD2023", "local_authority")
ITL = ("UKITL2021", "ITL1")
WALES_ITL1 = "TLL"
CONFIDENTIAL = "Confidential"
N_GROUPS = 20


def read() -> pd.DataFrame:
    d = pd.read_csv(RAW, dtype=str, encoding="utf-8-sig")
    d = d[d["Year"] == ACADEMIC_YEAR].drop_duplicates()
    if d.empty:
        raise ValueError(f"no rows for {ACADEMIC_YEAR}")
    if set(d["Data description"]) != {"Number of pupils"}:
        raise ValueError(f"unexpected measures {set(d['Data description'])}")
    key = ["Local Authority", "Ethnic Background"]
    if d.duplicated(key).any():
        raise ValueError(f"conflicting repeats: {d[d.duplicated(key, keep=False)][key].values.tolist()[:5]}")
    conf = d["Notes"].fillna("") == CONFIDENTIAL
    if (d.loc[conf, "Data values"].notna()).any() or d.loc[~conf, "Data values"].isna().any():
        raise ValueError("a confidential cell has a figure, or a figure is missing outside the confidential cells")
    if set(d["Notes"].dropna()) - {CONFIDENTIAL}:
        raise ValueError(f"unexpected notes {set(d['Notes'].dropna())}")
    if d["Ethnic Background"].nunique() != N_GROUPS or set(d[d["Local Authority"] == "Wales"]["Ethnic Background"])             != set(d["Ethnic Background"]):
        raise ValueError("expected the 20 groups, all listed for Wales")
    return d[~conf].assign(value=lambda x: x["Data values"].astype(float))


def transform() -> pd.DataFrame:
    d = read()
    lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD[0]}.regions.csv", dtype=str)
    lad = lad[lad["region_id"].str.startswith("W06")]
    codes = dict(zip(lad["name"], lad["region_id"]))
    codes["Wales"] = WALES_ITL1
    areas = set(d["Local Authority"])
    if areas != set(codes):
        raise ValueError(f"areas {sorted(areas ^ set(codes))} do not match UKLAD2023 Wales + Wales")
    d["share"] = d["value"] / d.groupby("Local Authority")["value"].transform("sum")
    d["region_id"] = d["Local Authority"].map(codes)
    wales = d["region_id"] == WALES_ITL1
    df = pd.DataFrame(dict(region_id=d["region_id"], level=[ITL[1] if w else LAD[1] for w in wales],
                           boundary_version=[ITL[0] if w else LAD[0] for w in wales], year=YEAR, layer="culture",
                           variable="ethnicity_pupils", category=d["Ethnic Background"], value=d["value"],
                           share=d["share"], source_id=SOURCE_ID))
    fill = []
    for boundary, level in (LAD, ITL):
        known = pd.read_csv(schema.BOUNDARIES_DIR / f"{boundary}.regions.csv", dtype=str)["region_id"]
        missing = sorted(set(known) - set(df[df["boundary_version"] == boundary]["region_id"]))
        fill.append(pd.DataFrame(dict(region_id=missing, level=level, boundary_version=boundary, year=YEAR,
                                      layer="culture", variable="ethnicity_pupils", category=schema.NO_DATA_CATEGORY,
                                      value=None, share=None, source_id=SOURCE_ID)))
    df = pd.concat([df, *fill], ignore_index=True)
    df = schema.coerce(df.sort_values(["boundary_version", "region_id", "category"])[schema.COLUMNS])
    return pd.concat([df, uk_nation.nation_rows(df)], ignore_index=True)


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d["region_id"].nunique(), "areas with data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
