"""Wales, Welsh Government / ONS Annual Population Survey (July 2025 to June 2026): ability to speak Welsh, people
aged 3 or older -> common format, a Wales variant of the UK language mode.

Reads   data/raw/uk/statswales_aps_welsh/speak_welsh.csv   (download_statswales_aps_welsh.py)
Writes  data/processed/uk_statswales_aps_welsh.csv

  language/welsh_speaking_ability   the two published categories, as published: "Can speak Welsh" and
                                    "Cannot speak Welsh" (people aged 3 or older)

Newest period only: the rolling year ending 30/06/2026 (July 2025 to June 2026, published 21 October 2026). Year =
2026, the end of the reference period: the survey year runs mid-2025 to mid-2026, most of the newest interviews are in
2026 and the dataset itself labels the period by its end date ("Year ending 30/06/2026"); it is also the year the
Nomis APS source (uk/nomis_aps_nm17, same period) uses.

Values are the published weighted survey estimates, rounded by the Welsh Government to the nearest 100 (used as
published). Shares are the published percentages / 100: the Welsh Government computes them from the unrounded
estimates and, for every area, "can" + "cannot" = 100 %; the published "All aged 3 or older" is the base and is not
written as a category (the rounded counts of the two categories may differ from it by a few hundred). The CSV has
no "Notes" (no suppressed cell) for this period; any note is an error. Periods before 2020 (used only by the timeline,
transform_statswales_aps_welsh_timeline.py) publish no "Cannot speak Welsh" percentage: it is 100 minus the published
"Can speak Welsh" percentage there, checked against the published counts.

Geography, as published: the 22 local authorities (UKLAD2023 W06..., matched by name) and Wales (the "Wales" row,
the published whole-Wales estimate, not the sum of the authorities) -> UKITL2021 TLL, re-coded to UKCTRY2023 /
nation (W92000004) by uk_nation.nation_rows, like pipeline/transform_statswales_plasc.py. Every other area of both
geometries is 'no data' (England gets a 'no data' nation row).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/statswales_aps_welsh"
YEAR = 2026
PERIOD_END = "30/06/2026"
LAYER, VARIABLE = "language", "welsh_speaking_ability"
RAW = schema.RAW_DIR / "uk" / "statswales_aps_welsh" / "speak_welsh.csv"
OUT = schema.PROCESSED_DIR / "uk_statswales_aps_welsh.csv"
LAD = ("UKLAD2023", "local_authority")
ITL = ("UKITL2021", "ITL1")
WALES_ITL1 = "TLL"
CATEGORIES = ("Can speak Welsh", "Cannot speak Welsh")
TOTAL = "All aged 3 or older"


def read(period_end: str = PERIOD_END) -> pd.DataFrame:
    """Rows of one period (default the newest), one per (area, category), with the published count and percentage."""
    d = pd.read_csv(RAW, dtype=str, encoding="utf-8-sig")
    d = d[d["Year ending"] == period_end].drop_duplicates()
    if d.empty:
        raise ValueError(f"no rows for the year ending {period_end}")
    if d["Notes"].notna().any():
        raise ValueError(f"unexpected notes {set(d['Notes'].dropna())}")
    if d["Data values"].isna().any():
        raise ValueError("a published figure is missing")
    key = ["Local Authority", "Population", "Data description"]
    if d.duplicated(key).any():
        raise ValueError(f"conflicting repeats: {d[d.duplicated(key, keep=False)][key].values.tolist()[:5]}")
    found = set(map(tuple, d[["Data description", "Population"]].drop_duplicates().values))
    expected = {("Number", TOTAL)} | {(m, c) for m in ("Number", "Percentage") for c in CATEGORIES}
    # periods before 2020 publish no "Cannot speak Welsh" percentage (its count is published): it is then 100 minus
    # the published "Can speak Welsh" percentage (the two always add to exactly 100 where both are published) and is
    # still checked against the counts below
    derive = found == expected - {("Percentage", CATEGORIES[1])}
    if found != expected and not derive:
        raise ValueError(f"unexpected measures/categories {sorted(found ^ expected)}")
    d["v"] = d["Data values"].astype(float)
    w = d.pivot(index=["Local Authority", "Population"], columns="Data description", values="v").reset_index()
    if derive:
        can = w[w["Population"] == CATEGORIES[0]].set_index("Local Authority")["Percentage"]
        no = w["Population"] == CATEGORIES[1]
        w.loc[no, "Percentage"] = 100 - w.loc[no, "Local Authority"].map(can)
    w = w[w["Population"].isin(CATEGORIES)].copy()
    if w[["Number", "Percentage"]].isna().any().any():
        raise ValueError("an area lacks a number or a percentage")
    pct = w.groupby("Local Authority")["Percentage"].sum()
    if (pct - 100).abs().max() > 1e-6:
        raise ValueError(f"percentages do not add to 100: {pct[(pct - 100).abs() > 1e-6].to_dict()}")
    # published percentage vs rounded count / (rounded "can" + "cannot"), the base of the published percentages: only
    # the rounding to 100 may separate them. "All aged 3 or older" is not that base in every period: for the year
    # ending 31/12/2008 it exceeds "can" + "cannot" by 68,500 for Wales (people without an answer, presumably)
    base = w.groupby("Local Authority")["Number"].sum()
    gap = (w["Number"] / w["Local Authority"].map(base) * 100 - w["Percentage"]).abs()
    if gap.max() > 1.0:
        raise ValueError(f"percentage inconsistent with the counts (max gap {gap.max():.2f} points)")
    return w


def transform(period_end: str = PERIOD_END, year: int = YEAR, source_id: str = SOURCE_ID) -> pd.DataFrame:
    """One reference period in the common format (default: the newest, the current source)."""
    w = read(period_end)
    lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD[0]}.regions.csv", dtype=str)
    lad = lad[lad["region_id"].str.startswith("W06")]
    codes = dict(zip(lad["name"], lad["region_id"]))
    codes["Wales"] = WALES_ITL1
    areas = set(w["Local Authority"])
    if areas != set(codes):
        raise ValueError(f"areas {sorted(areas ^ set(codes))} do not match UKLAD2023 Wales + Wales")
    rid = w["Local Authority"].map(codes)
    wales = rid == WALES_ITL1
    df = pd.DataFrame(dict(region_id=rid, level=[ITL[1] if x else LAD[1] for x in wales],
                           boundary_version=[ITL[0] if x else LAD[0] for x in wales], year=year, layer=LAYER,
                           variable=VARIABLE, category=w["Population"], value=w["Number"],
                           share=w["Percentage"] / 100, source_id=source_id))
    fill = []
    for boundary, level in (LAD, ITL):
        known = pd.read_csv(schema.BOUNDARIES_DIR / f"{boundary}.regions.csv", dtype=str)["region_id"]
        missing = sorted(set(known) - set(df[df["boundary_version"] == boundary]["region_id"]))
        fill.append(pd.DataFrame(dict(region_id=missing, level=level, boundary_version=boundary, year=year,
                                      layer=LAYER, variable=VARIABLE, category=schema.NO_DATA_CATEGORY,
                                      value=None, share=None, source_id=source_id)))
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
