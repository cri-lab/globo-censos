"""2007, 2008 and 2009 ACS 1-year estimates (download_acs1_2007_2009_timeline.py) -> common format, for the timeline
(Q84, Q125).

Reads   data/raw/eeuu/acs1_2007_2009_timeline/<year>/
Writes  data/processed/eeuu_acs1_2007_2009_timeline.parquet

These releases have the layout of the 2006 one, so its reader (transform_acs1_2006_timeline.py) is reused year by
year: same variables, leaves, levels (nation and states) and rules. A state is written only when every row of the
table is published for it (strict): the smaller states, where the Census Bureau filters the detailed tables out,
are 'no data'.
Place of birth: "Native" row of B05012 (Nativity in the United States) in 2009; 2007 and 2008 have no B05012, and
the same published row is the "Native" row of B05002 (as in 2006). Nothing is derived or subtracted.
Only the lookup differs: an xls workbook in 2007 and 2008, comma-separated text in 2009 (2006: tab-separated).
The 2008 table shells mark the row levels with leading spaces (two per level) instead of a cell indent.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_acs as base  # noqa: E402
import transform_acs1_2006_timeline as t6  # noqa: E402
from download_acs1_2007_2009_timeline import TABLES, YEARS, lookup_rows  # noqa: E402

SOURCE_ID = "eeuu/acs1_2007_2009_timeline"
RAW = schema.RAW_DIR / "eeuu" / "acs1_2007_2009_timeline"
OUT = schema.PROCESSED_DIR / "eeuu_acs1_2007_2009_timeline.parquet"


def layout(year: int) -> dict[str, tuple[str, int, int]]:
    """table -> (sequence, first column (1-based, in the estimates file), number of cells)."""
    out = {}
    for row in lookup_rows(RAW / str(year) / YEARS[year][1].rsplit("/", 1)[-1]):
        if len(row) > 5 and re.fullmatch(r"\d+", row[4] or "") and "CELL" in row[5]:
            # first one: later sequences repeat a table for Puerto Rico
            out.setdefault(row[1], (row[2].zfill(4), int(row[4]), int(row[5].split()[0])))
    return out


def shells(table: str) -> dict[int, tuple[str, int]]:
    """t6.shells, taking the level from the label's leading spaces (two per level) when the workbook has no cell
    indent at all (2008)."""
    out = ORIGINAL_SHELLS(table)
    if any(indent for _, indent in out.values()):
        return out
    import xlrd
    (path,) = list(t6.RAW.glob(f"{table}.xls"))
    sh = xlrd.open_workbook(path).sheet_by_index(0)
    spaces = {}
    for i in range(sh.nrows):
        tid, line, label = sh.row_values(i)[:3]
        if str(tid).strip() == table and isinstance(line, (int, float)):
            raw = str(label)
            spaces[int(line)] = len(raw) - len(raw.lstrip(" "))
    if set(spaces) != set(out) or any(n % 2 for n in spaces.values()):
        raise ValueError(f"{table}: leading spaces do not give the row levels")
    return {n: (label, spaces[n] // 2) for n, (label, _) in out.items()}


ORIGINAL_SHELLS = t6.shells


def transform() -> pd.DataFrame:
    frames = []
    saved = (base.read_part, base.source_id, t6.RAW, t6.YEAR, t6.layout, t6.SUBSTITUTE)
    try:
        base.source_id = lambda product, year: SOURCE_ID
        t6.shells = shells
        for year in YEARS:
            t6.RAW, t6.YEAR = RAW / str(year), year
            t6.layout = lambda year=year: layout(year)
            t6.SUBSTITUTE = {} if "B05012" in TABLES[year] else {"B05012": "B05002"}
            base.read_part = t6.Release().read_part
            for key in t6.KEYS:
                df = base.transform_release(key, 1, year, strict=True)
                df = df[df["level"].isin(t6.LEVELS)]
                real = df[df["category"] != schema.NO_DATA_CATEGORY]
                print(year, key, real.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
                      real["category"].nunique(), "categories")
                frames.append(df)
    finally:
        base.read_part, base.source_id, t6.RAW, t6.YEAR, t6.layout, t6.SUBSTITUTE = saved
        t6.shells = ORIGINAL_SHELLS
    return schema.coerce(pd.concat(frames, ignore_index=True)[schema.COLUMNS])


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
