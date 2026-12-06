"""England, Department for Education spring school census (January 2026): pupils by ethnicity and by first
language -> common format (QUESTIONS.md Q83: a "pupils only" variant of the UK ethnicity and language modes).

Reads   data/raw/uk/dfe_spc/spc_pupils_ethnicity_and_language_<year>.csv (download_dfe_school_census.py)
Writes  data/processed/uk_dfe_spc.csv

  culture/ethnicity_pupils         ethnicity_minor: the 19 published groups + "Unclassified" (as published)
  language/first_language_pupils   language: "Known or believed to be English", "Known or believed to be other
                                   than English", "Language unclassified"

Rows: school type "Total" (state-funded nursery, primary, secondary, special and AP schools and non-maintained
special schools; no independent schools), headcounts as published; share = headcount / the published "Total" row,
which the categories add up to exactly (checked). Base = pupils, never the population: the web says "pupils only".

Geography, each figure where DfE publishes it, nothing spread or summed:
  - local authorities whose `new_la_code` is a UKLAD2023 area (unitary authorities, metropolitan districts, London
    boroughs, City of London, Isles of Scilly) -> UKLAD2023 / local_authority;
  - the 21 two-tier counties (E10...) -> UKCTY2023 / local_authority (official ONS county geometry,
    transform_boundaries_uk_counties.py, QUESTIONS.md Q85 = A); their districts stay 'no data' in UKLAD2023 and the
    web draws the county in their place (derived unit over its districts);
  - the 9 English regions (E12000001-9) -> UKITL2021 / ITL1 TLC..TLK, checked by name and by the sum of their
    local authorities (exact).
  - England (the "National" rows, country_code E92000001, as published) -> UKCTRY2023 / nation (QUESTIONS.md Q122).
  Wales, Scotland and Northern Ireland (other school censuses) are 'no data' in every geometry.
Year 2026 (census day in January of the academic year 2025/26).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/dfe_spc"
YEAR = 2026
RAW = schema.RAW_DIR / "uk" / "dfe_spc" / f"spc_pupils_ethnicity_and_language_{YEAR}.csv"
OUT = schema.PROCESSED_DIR / "uk_dfe_spc.csv"
LAD = ("UKLAD2023", "local_authority")
CTY = ("UKCTY2023", "local_authority")
ITL = ("UKITL2021", "ITL1")
NATION = (uk_nation.VERSION, uk_nation.LEVEL)
REGION_ITL1 = {f"E1200000{i}": f"TL{c}" for i, c in zip(range(1, 10), "CDEFGHIJK")}
# variable -> (layer, column that varies, the other column fixed at "Total")
VARIABLES = {"ethnicity_pupils": ("culture", "ethnicity_minor", "language"),
             "first_language_pupils": ("language", "language", "ethnicity_minor")}


def norm(name: str) -> str:
    return re.sub(r"\s*\(england\)$", "", name.strip().lower())


def read() -> pd.DataFrame:
    d = pd.read_csv(RAW, dtype=str)
    if set(d["time_period"]) != {f"{YEAR - 1}{YEAR % 100:02d}"}:
        raise ValueError(f"unexpected academic year {set(d['time_period'])}")
    d = d[d["phase_type_grouping"] == "Total"].copy()
    d["n"] = pd.to_numeric(d["headcount"], errors="raise").astype(float)
    return d


def table(d: pd.DataFrame, variable: str, level: str, code_col: str) -> pd.DataFrame:
    """Rows of one variable at one geographic level: code, category, value, share (checked partition)."""
    layer, col, fixed = VARIABLES[variable]
    t = d[(d["geographic_level"] == level) & (d[fixed] == "Total")]
    total = t[t[col] == "Total"].set_index(code_col)["n"]
    cats = t[t[col] != "Total"]
    sums = cats.groupby(code_col)["n"].sum()
    bad = (sums - total).abs()
    if (bad > 0).any():
        raise ValueError(f"{variable} {level}: categories do not add up to the published total: {bad[bad > 0].head()}")
    if (total <= 0).any():
        raise ValueError(f"{variable} {level}: empty totals {total[total <= 0].index.tolist()}")
    out = cats[[code_col, col, "n"]].rename(columns={code_col: "code", col: "category", "n": "value"})
    out["share"] = out["value"] / out["code"].map(total)
    return out


def check_regions(d: pd.DataFrame) -> None:
    """Region -> ITL1 by name, and each region's pupils = the sum of its local authorities (exact)."""
    itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL[0]}.regions.csv", dtype=str, keep_default_na=False)
    itl_names = dict(zip(itl["region_id"], itl["name"]))
    tot = d[(d["ethnicity_minor"] == "Total") & (d["language"] == "Total")]
    reg = tot[tot["geographic_level"] == "Regional"].set_index("region_code")
    if set(reg.index) != set(REGION_ITL1):
        raise ValueError(f"unexpected regions {sorted(reg.index)}")
    la_sum = tot[tot["geographic_level"] == "Local authority"].groupby("region_code")["n"].sum()
    for code, code_itl in REGION_ITL1.items():
        if norm(reg.at[code, "region_name"]) != norm(itl_names[code_itl]) and not (
                code_itl == "TLH" and norm(reg.at[code, "region_name"]) == "east of england"):
            raise ValueError(f"{code} {reg.at[code, 'region_name']!r} does not match ITL1 {code_itl} {itl_names[code_itl]!r}")
        if reg.at[code, "n"] != la_sum[code]:
            raise ValueError(f"{code}: region {reg.at[code, 'n']} != sum of local authorities {la_sum[code]}")


def transform() -> pd.DataFrame:
    d = read()
    check_regions(d)
    lad_known = set(pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD[0]}.regions.csv", dtype=str)["region_id"])
    itl_known = set(pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL[0]}.regions.csv", dtype=str)["region_id"])
    cty_known = set(pd.read_csv(schema.BOUNDARIES_DIR / f"{CTY[0]}.regions.csv", dtype=str)["region_id"])
    rows = []
    for variable, (layer, _, _) in VARIABLES.items():
        for (boundary, level), geo_level, code_col, known, recode in (
                (LAD, "Local authority", "new_la_code", lad_known, lambda c: c),
                (CTY, "Local authority", "new_la_code", cty_known, lambda c: c),
                (ITL, "Regional", "region_code", itl_known, REGION_ITL1.get),
                (NATION, "National", "country_code", set(uk_nation.NATIONS), lambda c: c)):
            t = table(d, variable, geo_level, code_col)
            t["region_id"] = t["code"].map(recode)
            counties = t[~t["region_id"].isin(known)]["code"].unique()
            if boundary == LAD[0] and set(counties) != cty_known:
                raise ValueError(f"local authorities outside {boundary} are not the {CTY[0]} counties: {sorted(counties)}")
            t = t[t["region_id"].isin(known)]
            rows.append(pd.DataFrame(dict(region_id=t["region_id"], level=level, boundary_version=boundary,
                                          year=YEAR, layer=layer, variable=variable, category=t["category"],
                                          value=t["value"], share=t["share"], source_id=SOURCE_ID)))
            missing = sorted(known - set(t["region_id"]))
            rows.append(pd.DataFrame(dict(region_id=missing, level=level, boundary_version=boundary, year=YEAR,
                                          layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                          value=None, share=None, source_id=SOURCE_ID)))
    return schema.coerce(pd.concat([r for r in rows if not r.empty], ignore_index=True)[schema.COLUMNS])


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; areas with data",
          d.groupby(["variable", "boundary_version"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
