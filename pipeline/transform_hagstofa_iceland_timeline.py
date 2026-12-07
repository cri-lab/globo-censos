"""Iceland, Hagstofa older years (download_hagstofa_iceland_timeline.py) -> common format, for the timeline
(QUESTIONS.md Q84, Q125).

Reads   data/raw/island/hagstofa_timeline/<year>/{MAN04203,MAN12104}.json
Writes  data/processed/island_hagstofa_timeline.parquet and the .labels_en.json sidecar

Same tables, categories, checks and levels as transform_hagstofa_iceland.py (Iceland, its NUTS 2 region and the two
NUTS 3 regions as exact sums of today's municipalities, which the tables use for every year), one block per year at
1 January. The plausibility check of the NUTS 3 split against Eurostat's newest population is skipped: it compares
with today's population, and the split itself (municipality numbering) does not depend on the year.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_hagstofa_iceland as base  # noqa: E402

SOURCE_ID = "island/hagstofa_timeline"
RAW = schema.RAW_DIR / "island" / "hagstofa_timeline"
OUT = schema.PROCESSED_DIR / "island_hagstofa_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "island_hagstofa_timeline.labels_en.json"


def transform() -> tuple[pd.DataFrame, dict]:
    frames, labels = [], {}
    saved = base.RAW, base.SOURCE_ID, base.check_split
    base.check_split = lambda n3: None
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
        base.RAW, base.SOURCE_ID, base.check_split = saved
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
