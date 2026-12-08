"""Wales, Welsh Government / ONS Annual Population Survey: ability to speak Welsh, people aged 3 or older, 2001-2025
-> common format, the timeline companion of uk/statswales_aps_welsh (same file, same checks, same geometry).

Reads   data/raw/uk/statswales_aps_welsh/speak_welsh.csv   (download_statswales_aps_welsh.py)
Writes  data/processed/uk_statswales_aps_welsh_timeline.csv  (or the path given with --out)

One rolling period per calendar year: the year ending 31 December (January to December), year = that calendar year,
for 2001 to 2025. The dataset publishes a "Year ending 31/12/YYYY" period for every year 2001-2025 (quarterly rolling
years only from March 2005), so the choice is consistent across the whole series and each block is a plain calendar
year. 2026 is not written: it is the current figure of uk/statswales_aps_welsh (year ending 30/06/2026).

Each year is built by transform_statswales_aps_welsh.transform (same categories "Can speak Welsh" / "Cannot speak
Welsh", same checks, the 22 local authorities UKLAD2023 + Wales TLL re-coded to UKCTRY2023 W92000004, every other
area of the three geometries an explicit 'no data' row), so every year covers the whole geometry.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statswales_aps_welsh as base  # noqa: E402

SOURCE_ID = base.SOURCE_ID + "_timeline"
YEARS = range(2001, 2026)
OUT = schema.PROCESSED_DIR / "uk_statswales_aps_welsh_timeline.csv"


def period_end(year: int) -> str:
    return f"31/12/{year}"


def transform() -> pd.DataFrame:
    if base.YEAR in YEARS:
        raise ValueError(f"{base.YEAR} is the current figure of {base.SOURCE_ID}")
    return pd.concat([base.transform(period_end(y), y, SOURCE_ID) for y in YEARS], ignore_index=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT, help=f"output CSV (default {OUT})")
    out = ap.parse_args(argv).out
    df = transform()
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows;", df["year"].nunique(), "years", df["year"].min(), "-", df["year"].max(), ";",
          d.groupby("year")["region_id"].nunique().min(), "areas with data in every year")
    return 0


if __name__ == "__main__":
    sys.exit(main())
