"""Greenland population by citizenship and by Church of Denmark membership (Statistics Greenland, population
register) -> common format, for Greenland as one unit (GLADM2026, Countries level).

Reads   data/raw/greenland/statgl_bexst6/BEXST6.json and data/raw/greenland/statgl_bexkirk/BEXKIRK.json
        (download_statgl_greenland_citizenship_church.py)
Writes  data/processed/greenland_statgl_citizenship_church.csv            newest year (current map)
        data/processed/greenland_statgl_citizenship_church_timeline.csv   every older year from 2000 (timeline, Q84)

Modes (rule 3: categories as published, in Statistics Greenland's English edition; gaps never estimated):
  culture/citizenship_country          BEEST6, 1 January 2000-2026: every citizenship as published (Denmark, the
                                       other countries, the "Other ..." groups, Stateless, Unknown and the
                                       published "???"); "Total" left out. The table has no gender total: men and
                                       women are added (exact sums of two published cells).
  religion/national_church_membership  BEEKIRK, 1 January 2012-2026: Member of Church of Denmark, Member of a
                                       Congregation (and Church of Denmark), Free from church tax or outmigrated,
                                       Waiting to be set, Outside Church of Denmark ("Total" left out). Same
                                       variable as Denmark and Norway (QUESTIONS.md Q106).
Cells with status "-" are zeros (PxWeb) and are not written.

Totals: the published categories do not always add up exactly to the published "Total" (citizenship: up to a few
dozen persons fewer, e.g. 56,717 against 56,740 on 1 January 2026; church 2026: 25 more, 56,740 against 56,715,
while 2012-2025 add up exactly). As for place of birth (transform_statgl_greenland.py, QUESTIONS.md Q128.1), the
categories are kept as published and the shares are over their sum; nothing is added or estimated. A gap larger
than 0.2 % of the total is an error.

Source ids: greenland/statgl_bexst6 and greenland/statgl_bexkirk for the newest year; the same ids with the suffix
"_timeline" for the older years.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_greenland_municipalities import (  # noqa: E402
    COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION)

RAW = schema.RAW_DIR / "greenland"
OUT = schema.PROCESSED_DIR / "greenland_statgl_citizenship_church.csv"
OUT_TIMELINE = schema.PROCESSED_DIR / "greenland_statgl_citizenship_church_timeline.csv"
# table -> (source id, layer, variable, category dimension, dimensions summed over)
TABLES = {
    "BEXST6": ("greenland/statgl_bexst6", "culture", "citizenship_country", "citizenship", ("gender",)),
    "BEXKIRK": ("greenland/statgl_bexkirk", "religion", "national_church_membership", "cprcode", ()),
}
MAX_GAP = 0.002


def labels(ds: dict, dim: str) -> list[tuple[str, str]]:
    cat = ds["dimension"][dim]["category"]
    return [(code, cat["label"][code].strip()) for code in sorted(cat["index"], key=cat["index"].get)]


def table_rows(name: str) -> pd.DataFrame:
    source_id, layer, variable, cat_dim, summed = TABLES[name]
    ds = json.loads((RAW / source_id.split("/")[1] / f"{name}.json").read_bytes().decode("utf-8-sig"))
    ids, size = ds["id"], ds["size"]
    if set(ids) != {cat_dim, "time", *summed}:
        raise ValueError(f"{name}: unexpected dimensions {ids}")
    status = ds.get("status") or {}
    if isinstance(status, dict) and set(status.values()) - {"-"}:
        raise ValueError(f"{name}: unexpected cell status {set(status.values())}")
    dims = {d: labels(ds, d) for d in ids}
    cats, years = dims[cat_dim], dims["time"]
    if cats[0][1] != "Total":
        raise ValueError(f"{name}: first category is not the total: {cats[0]}")
    strides, s = {}, 1
    for d, n in zip(reversed(ids), reversed(size)):
        strides[d], s = s, s * n

    def cell(c_i: int, y_i: int) -> float:
        total = 0.0
        combos = [{}]
        for d in summed:
            combos = [{**c, d: k} for c in combos for k in range(len(dims[d]))]
        for combo in combos:
            i = c_i * strides[cat_dim] + y_i * strides["time"] + sum(k * strides[d] for d, k in combo.items())
            v = ds["value"][i]
            if v is None:
                if status.get(str(i)) != "-":
                    raise ValueError(f"{name}: cell {i} is empty without status '-'")
                v = 0
            if v < 0:
                raise ValueError(f"{name}: negative cell {i}")
            total += v
        return total

    rows = []
    for y_i, (_, year) in enumerate(years):
        total = cell(0, y_i)
        items = [(label, cell(c_i, y_i)) for c_i, (_, label) in enumerate(cats) if c_i > 0]
        added = sum(v for _, v in items)
        if total <= 0 or abs(total - added) > MAX_GAP * total:
            raise ValueError(f"{name} {year}: categories add up to {added}, total {total}")
        if added != total:
            print(f"  {name} {year}: categories {added:.0f}, published total {total:.0f}")
        rows += [{"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION,
                  "year": int(year), "layer": layer, "variable": variable, "category": label, "value": v,
                  "share": v / added, "source_id": source_id} for label, v in items if v > 0]
    return pd.DataFrame(rows, columns=schema.COLUMNS)


def main() -> int:
    missing = [n for n, t in TABLES.items() if not (RAW / t[0].split("/")[1] / f"{n}.json").exists()]
    if missing:
        print(f"Missing {missing} in {RAW}; run pipeline/download_statgl_greenland_citizenship_church.py first")
        return 1
    current, older = [], []
    for name in TABLES:
        df = table_rows(name)
        newest = df["year"].max()
        current.append(df[df["year"] == newest])
        old = df[df["year"] < newest].copy()
        old["source_id"] = old["source_id"] + "_timeline"
        older.append(old)
        print(f"{name}: {df['year'].min()}-{newest}, {df['category'].nunique()} categories")
    for out, frames in ((OUT, current), (OUT_TIMELINE, older)):
        df = schema.coerce(pd.concat(frames, ignore_index=True))
        df.to_csv(out, index=False)
        print(f"Saved: {out} ({len(df)} rows, years {sorted(df['year'].unique())})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
