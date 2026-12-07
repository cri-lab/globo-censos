"""ACS 1-year estimates 2022-2024 (download_acs1_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/eeuu/acs1_timeline/<year>/
Writes  data/processed/eeuu_acs1_timeline.parquet

Same tables, variables, leaves and shares as transform_acs.py (its transform_release is reused on each release, as
transform_acs_timeline.py does for the 5-year releases): B03002 race and Hispanic origin, B04006 ancestry, B05012 +
B05006 place of birth (whole population), C16001 language spoken at home, B05001 citizenship status. Puerto Rico
(state 72) from its own tables B05012PR + B05006PR and B05001PR, as in the newest release.
Levels: the nation (the published United States record, region_id `US`; never a sum of states) and the states (50,
DC and Puerto Rico; unchanged). 1-year estimates cover only areas of 65,000 people or more, a minority of the
counties: no county rows (the county level keeps the 5-year releases). As for the newest 1-year release, a region
counts only when every row of the table is published for it (strict), otherwise it is 'no data' that year.
Categories are the labels of each release's own table shells.
A region, variable and year that a newest-figures source already gives (the 5-year release 2020-2024 is dated 2024
and fills the states without a 1-year 2025 figure) is 'no data' here: two sources are never mixed for one year.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_acs as base  # noqa: E402

SOURCE_ID = "eeuu/acs1_timeline"
RAW = schema.RAW_DIR / "eeuu" / "acs1_timeline"
OUT = schema.PROCESSED_DIR / "eeuu_acs1_timeline.parquet"
YEARS = [2022, 2023, 2024]
KEYS = ["B03002", "B04006", "B05012_B05006", "C16001", "B05001"]
LEVELS = ("state", "nation")


def taken() -> set[tuple[str, str, str, int]]:
    """(level, region, variable, year) with data in the ACS files of the newest figures (eeuu_acs_*)."""
    out = set()
    for path in sorted(schema.PROCESSED_DIR.glob("eeuu_acs_*")):
        if path.suffix not in (".csv", ".parquet"):
            continue
        cols = ["level", "region_id", "variable", "year", "category"]
        d = pd.read_parquet(path, columns=cols) if path.suffix == ".parquet" else pd.read_csv(path, usecols=cols, dtype={"region_id": str})
        d = d[(d["category"] != schema.NO_DATA_CATEGORY) & d["level"].isin(LEVELS)]
        out |= set(zip(d["level"], d["region_id"].astype(str), d["variable"], d["year"].astype(int)))
    return out


def have_raw() -> bool:
    return all((RAW / str(y) / f"acsdt1y{y}-b03002.dat").is_file() for y in YEARS)


def transform() -> pd.DataFrame:
    frames = []
    skip = taken()
    saved = (base.raw_dir, base.source_id)
    try:
        base.raw_dir = lambda product, year: RAW / str(year)
        base.source_id = lambda product, year: SOURCE_ID
        for year in YEARS:
            for key in KEYS:
                df = base.transform_release(key, 1, year, strict=True)
                df = df[df["level"].isin(LEVELS)]
                pr_parts = base.TABLES[key].get("pr_parts")
                if pr_parts:
                    pr = base.transform_release(key, 1, year, strict=True, parts=pr_parts)
                    pr = pr[(pr["level"] == "state") & (pr["region_id"] == base.PR_STATE)]
                    if (pr["category"] != schema.NO_DATA_CATEGORY).any():
                        df = pd.concat([df[~((df["level"] == "state") & (df["region_id"] == base.PR_STATE))], pr])
                clash = [k in skip for k in zip(df["level"], df["region_id"], df["variable"], df["year"])]
                if any(clash):
                    gone = df[clash][["level", "region_id"]].drop_duplicates()
                    nodata = gone.assign(boundary_version=base.BOUNDARY_VERSION, year=year,
                                         layer=base.TABLES[key]["layer"], variable=base.TABLES[key]["variable"],
                                         category=schema.NO_DATA_CATEGORY, value=float("nan"), share=float("nan"),
                                         source_id=SOURCE_ID)
                    df = pd.concat([df[[not c for c in clash]], nodata], ignore_index=True)
                real = df[df["category"] != schema.NO_DATA_CATEGORY]
                print(year, key, real.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
                      real["category"].nunique(), "categories")
                frames.append(df)
    finally:
        base.raw_dir, base.source_id = saved
    return schema.coerce(pd.concat(frames, ignore_index=True)[schema.COLUMNS])


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
