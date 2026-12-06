"""Greenland, Statistics Greenland BEXST8G on 1 January 2000 (download_statgl_greenland2000_timeline.py) -> common
format, for the first position of the timeline (QUESTIONS.md Q125).

Reads   data/raw/greenland/statgl_bexst8g2000_timeline/BEXST8G_2000.json
Writes  data/processed/greenland_statgl_register2000_timeline.csv

Same categories, checks and geography as transform_statgl_greenland.py (place of birth by municipality, GLMUN2018,
and Greenland as a whole), with one exception accepted by the user (QUESTIONS.md Q128.1 = B, 2026-12-06): every
year of BEXST8G from 1990 to 2004 has places of birth adding up to one person less than the published total (1 Jan
2000: 56 123 vs 56 124). A shortfall of at most GAP persons per unit is accepted; the published categories are
written as they are and the shares are over their sum (nothing is added or estimated). The panel note says so.
Own source id, so that note applies only to this year.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statgl_greenland as base  # noqa: E402

SOURCE_ID = "greenland/statgl_bexst8g2000_timeline"
RAW = schema.RAW_DIR / "greenland" / "statgl_bexst8g2000_timeline"
OUT = schema.PROCESSED_DIR / "greenland_statgl_register2000_timeline.csv"
YEAR = 2000
GAP = 1   # persons (Q128.1)


def transform() -> tuple[pd.DataFrame, float]:
    df, country, year, _ = base.transform(json.loads((RAW / f"BEXST8G_{YEAR}.json").read_bytes().decode("utf-8-sig")),
                                          SOURCE_ID, gap=GAP)
    if year != YEAR:
        raise ValueError(f"year {year}, expected {YEAR}")
    return schema.coerce(df), country


def main() -> int:
    df, country = transform()
    df.to_csv(OUT, index=False)
    shown = df.loc[df["region_id"] == base.COUNTRY_ID, "value"].sum()
    print(f"Greenland {country:.0f} on 1 January {YEAR} (places of birth add up to {shown:.0f})")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
