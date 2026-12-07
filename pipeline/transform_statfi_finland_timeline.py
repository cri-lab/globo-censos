"""Finland, Statistics Finland population structure, older years (download_statfi_finland_timeline.py) -> common
format, for the timeline (QUESTIONS.md Q84, Q125).

Reads   data/raw/suomi/statfi_vaerak_timeline/<year>/<table>.<year>.json
Writes  data/processed/suomi_statfi_vaerak_timeline.parquet

Same tables, categories, checks and geography as transform_statfi_finland.py, one block per year at 31 December (2000 = the
first position of the timeline, Q125).
Statistics Finland gives every year in the regional division of 1 January 2026, so the older years use the same
municipalities, merger check (../statfi_vaerak/11re + 11rf: LAU 2024 polygons of merged municipalities get 'no data',
the merged one goes to FIMERGE2026) and region -> NUTS 3 matching as the newest year.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statfi_finland as base  # noqa: E402

SOURCE_ID = "suomi/statfi_vaerak_timeline"
RAW = schema.RAW_DIR / "suomi" / "statfi_vaerak_timeline"
OUT = schema.PROCESSED_DIR / "suomi_statfi_vaerak_timeline.parquet"


def transform() -> pd.DataFrame:
    frames = []
    merged = base.merged_municipalities()          # from the newest year's raw folder (same regional division)
    saved = base.RAW, base.SOURCE_ID, base.merged_municipalities
    base.merged_municipalities = lambda: merged
    try:
        for folder in sorted(p for p in RAW.iterdir() if p.is_dir() and p.name.isdigit()):
            base.RAW, base.SOURCE_ID = folder, SOURCE_ID
            df = base.transform()
            if set(df["year"]) != {int(folder.name)}:
                raise ValueError(f"{folder}: years {sorted(set(df['year']))}")
            frames.append(df)
    finally:
        base.RAW, base.SOURCE_ID, base.merged_municipalities = saved
    return schema.coerce(pd.concat(frames, ignore_index=True))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False, compression="zstd")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions per year", d.groupby(["variable", "level", "year"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
