"""Spain, INE ECP older years (download_ine_spain_ecp_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/espana/ine_ecp_timeline/<year>/*.json
Writes  data/processed/espana_ine_ecp_timeline.parquet and the .labels_en.json sidecar

Same tables, categories, checks and geography as transform_ine_spain_ecp.py (Spain by detailed country, communities =
NUTS 2 and provinces = NUTS 3 by groups of countries; the island provinces are shown through their communities), one
block per year at 1 January.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_ine_spain_ecp as base  # noqa: E402

SOURCE_ID = "espana/ine_ecp_timeline"
RAW = schema.RAW_DIR / "espana" / "ine_ecp_timeline"
OUT = schema.PROCESSED_DIR / "espana_ine_ecp_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "espana_ine_ecp_timeline.labels_en.json"
# INE's recalculated series round each table on its own: parts and totals may differ by a few people.
TOLERANCE = 10


def transform() -> tuple[pd.DataFrame, dict]:
    frames, labels = [], {}
    saved = base.RAW, base.SOURCE_ID, base.TOLERANCE
    base.TOLERANCE = TOLERANCE
    try:
        for folder in sorted(p for p in RAW.iterdir() if p.is_dir() and p.name.isdigit()):
            base.RAW, base.SOURCE_ID = folder, SOURCE_ID
            df, lab = base.transform()
            if set(df["year"]) != {int(folder.name)}:
                raise ValueError(f"{folder}: years {sorted(set(df['year']))}")
            frames.append(df)
            for variable, names in lab.items():
                labels.setdefault(variable, {}).update(names)
    finally:
        base.RAW, base.SOURCE_ID, base.TOLERANCE = saved
    return schema.coerce(pd.concat(frames, ignore_index=True)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False, compression="zstd")   # annual years: mostly "no data" rows, compress well
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions per year", d.groupby(["variable", "year"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
