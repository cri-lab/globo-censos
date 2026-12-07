"""Estonia, population register statistics, older years (download_stat_estonia_register_timeline.py) -> common format,
for the timeline (QUESTIONS.md Q84).

Reads   data/raw/estonia/stat_register_timeline/<year>/{RV0222U,RV068,RV069U}.{en,et}.json
Writes  data/processed/estonia_stat_register_timeline.parquet and the .labels_en.json sidecar

Same tables, categories, checks and geography as transform_stat_estonia_register.py (ethnicity by county, citizenship
by municipality, county and NUTS 3, country of birth by county), one block per year at 1 January. RV066 (citizenship
by country, whole country) starts in 2022, so `citizenship_country` has no older years.

2016: only RV0222, the closed series of RV0222U (ethnic nationality by county, 1 January 2012-2017). Same categories
and checks as RV0222U (counties + "County unknown" = country, category by category), but its counties are the ones
before the administrative reform of October 2017, so only the whole-country row is written (NUTS0 EE, NUTS2 EE00).

A place whose published items differ from its published total by more than the base tolerance (1 Jan 2021: Kohtla-Järve
city in RV068, items 32 393 vs total 32 577) gets 'no data' for that table and year (never estimated); the counties
and the country are still checked as in the base transform.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_stat_estonia_register as base  # noqa: E402

SOURCE_ID = "estonia/stat_register_timeline"
RAW = schema.RAW_DIR / "estonia" / "stat_register_timeline"
OUT = schema.PROCESSED_DIR / "estonia_stat_register_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "estonia_stat_register_timeline.labels_en.json"
SKIP = {"RV066": "citizenship_country"}
OLD_ETHNICITY = "RV0222"   # 2012-2017, counties before the 2017 reform: whole country only
inconsistent: list[tuple] = []


def lenient_partition(v, total, groups, leaves, lab_et, lab_en, tolerance):
    try:
        return strict_partition(v, total, groups, leaves, lab_et, lab_en, tolerance)
    except ValueError as e:
        if tolerance == 0:          # whole country: must add up
            raise
        inconsistent.append((v[total], str(e)))
        return None


strict_partition = base.partition


def old_ethnicity() -> tuple[pd.DataFrame, dict]:
    """Whole-country rows of the closed table RV0222 (base.RAW = the year's folder), plus the 'no data' gaps.

    The table codes its places differently from RV0222U: the whole country, "County unknown" and the two cities shown
    inside their counties are found by their published labels; base.transform_ethnicity then runs its usual checks
    (counties + unknown = country for every category, the partition adds up) and the county rows are dropped.
    """
    saved = base.TABLE, base.COUNTRY_CODE, base.UNKNOWN_COUNTY, base.SUB_ITEMS, base.county_ids
    base.TABLE = OLD_ETHNICITY
    try:
        places = {k: str(v) for k, v in base.load("en")["dimension"][base.COUNTY_DIM]["category"]["label"].items()}
        (base.COUNTRY_CODE,) = [k for k, v in places.items() if base.clean(v) == base.WHOLE_COUNTRY_EN]
        (base.UNKNOWN_COUNTY,) = [k for k, v in places.items() if base.clean(v) == base.UNKNOWN_COUNTY_EN]
        base.SUB_ITEMS = {k for k, v in places.items() if v.startswith("..")}
        counties = set(places) - base.SUB_ITEMS - {base.COUNTRY_CODE, base.UNKNOWN_COUNTY}
        if len(counties) != 15:
            raise ValueError(f"{OLD_ETHNICITY}: {len(counties)} counties")
        base.county_ids = lambda: {c: c for c in counties}
        rows, labels, _, year = base.transform_ethnicity()
    finally:
        base.TABLE, base.COUNTRY_CODE, base.UNKNOWN_COUNTY, base.SUB_ITEMS, base.county_ids = saved
    country = {rid for rid, _, _ in base.COUNTRY_REGIONS}
    rows = [r for r in rows if r["region_id"] in country]   # counties before the 2017 reform: not written
    reg = base.census.catalog()
    for rid, lv, bv in base.COUNTRY_REGIONS:
        ids = reg.loc[(reg["boundary_version"] == bv) & (reg["level"] == lv), "region_id"]
        rows += [dict(region_id=other, level=lv, boundary_version=bv, year=year, layer=base.LAYER,
                      variable=base.VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID) for other in ids if other not in country]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {base.VARIABLE: labels}


def transform() -> tuple[pd.DataFrame, dict]:
    frames, labels = [], {}
    saved = base.RAW, base.SOURCE_ID, base.TABLES, base.GAP_LEVELS
    base.partition = lenient_partition
    base.TABLES = {k: v for k, v in base.TABLES.items() if k not in SKIP}
    base.GAP_LEVELS = {k: v for k, v in base.GAP_LEVELS.items() if k not in SKIP.values()}
    try:
        for folder in sorted(p for p in RAW.iterdir() if p.is_dir() and p.name.isdigit()):
            base.RAW, base.SOURCE_ID = folder, SOURCE_ID
            if (folder / f"{OLD_ETHNICITY}.et.json").is_file():
                df, lab = old_ethnicity()
            else:
                df, lab, _, _ = base.transform()
            if set(df["year"]) != {int(folder.name)}:
                raise ValueError(f"{folder}: years {sorted(set(df['year']))}")
            frames.append(df)
            for variable, names in lab.items():
                labels.setdefault(variable, {}).update(names)
    finally:
        base.RAW, base.SOURCE_ID, base.TABLES, base.GAP_LEVELS = saved
        base.partition = strict_partition
    return schema.coerce(pd.concat(frames, ignore_index=True)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False, compression="zstd")   # annual years: mostly "no data" rows, compress well
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions per year", d.groupby(["variable", "level", "year"])["region_id"].nunique().to_dict())
    print("places set to 'no data' (items do not add up to the total):", inconsistent)
    return 0


if __name__ == "__main__":
    sys.exit(main())
