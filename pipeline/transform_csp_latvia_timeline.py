"""Latvia, CSP population-register statistics, older years (download_csp_latvia_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/latvija/csp_register_timeline/<year>/{IRE031,IRV031,IRV071}.{en,lv}.json
Writes  data/processed/latvija_csp_register_timeline.parquet and the .labels_en.json sidecar

Same tables, partitions, checks, geography and labels as transform_csp_latvia.py, one block per year (1 January).
CSP gives every year in today's territorial units, so each published unit keeps its LAU 2024 / NUTS 2024 code.
Madona and Varakļāni were still two municipalities before 1 July 2025: in older years they are published separately
and drawn on their own LAU 2024 units. CSP also recomputes the merged unit for older years; its rows are replaced
by 'no data' (LVMERGE2025), so the same people are never drawn twice.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_csp_latvia as base  # noqa: E402

SOURCE_ID = "latvija/csp_register_timeline"
RAW = schema.RAW_DIR / "latvija" / "csp_register_timeline"
OUT = schema.PROCESSED_DIR / "latvija_csp_register_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "latvija_csp_register_timeline.labels_en.json"
MERGED = "LVMERGE2025"


def transform() -> tuple[pd.DataFrame, dict]:
    frames, labels = [], {}
    saved = base.RAW, base.SOURCE_ID
    try:
        base.SOURCE_ID = SOURCE_ID
        for folder in sorted(p for p in RAW.iterdir() if p.is_dir() and p.name.isdigit()):
            base.RAW = folder
            df, lab, report = base.transform()
            merged = df["boundary_version"] == MERGED
            gaps = df[merged].drop_duplicates(["region_id", "layer", "variable"]).assign(
                category=schema.NO_DATA_CATEGORY, value=pd.NA, share=pd.NA)
            df = pd.concat([df[~merged], gaps], ignore_index=True)
            if set(df["year"]) != {int(folder.name)}:
                raise ValueError(f"{folder.name}: years {sorted(set(df['year']))}")
            d = df[df["category"] != schema.NO_DATA_CATEGORY]
            print(folder.name, d.groupby(["variable", "level"])["region_id"].nunique().to_dict(), report)
            frames.append(df)
            for variable, names in lab.items():
                labels.setdefault(variable, {}).update(names)
    finally:
        base.RAW, base.SOURCE_ID = saved
    return schema.coerce(pd.concat(frames, ignore_index=True)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False, compression="zstd")   # annual years: mostly "no data" rows, compress well
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
