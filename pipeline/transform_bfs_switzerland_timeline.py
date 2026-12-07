"""Switzerland, STATPOP older years (download_bfs_switzerland_timeline.py) -> common format, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/switzerland/bfs_statpop_timeline/<year>/*.json
Writes  data/processed/switzerland_bfs_statpop_timeline.parquet

Same variables, checks and geography as transform_bfs_switzerland.py, one block per year: the table publishes every
year in today's commune state, so each year is mapped with the newest year's mutation list (communes changed since
2024 go to the CHMERGE2025 derived units, as in the newest year). English labels as published in each extract.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_bfs_switzerland as base  # noqa: E402

SOURCE_ID = "switzerland/bfs_statpop_timeline"
RAW = schema.RAW_DIR / "switzerland" / "bfs_statpop_timeline"
OUT = schema.PROCESSED_DIR / "switzerland_bfs_statpop_timeline.parquet"


def transform() -> pd.DataFrame:
    frames = []
    saved = base.RAW, base.YEAR, base.SOURCE_ID
    try:
        for folder in sorted(p for p in RAW.iterdir() if p.is_dir() and p.name.isdigit()):
            base.RAW, base.SOURCE_ID = folder, SOURCE_ID
            base.YEAR = base.reference_year()
            if base.YEAR != int(folder.name):
                raise ValueError(f"{folder}: extracts of {base.YEAR}")
            frames.append(base.transform())
    finally:
        base.RAW, base.YEAR, base.SOURCE_ID = saved
    return schema.coerce(pd.concat(frames, ignore_index=True))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False, compression="zstd")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; communes with data per year",
          d.groupby(["variable", "year"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
