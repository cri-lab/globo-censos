"""Same-date populations of the foreign-only tables (data/processed/population_matched/, user decision 2026-12-07):
each row must have the year of its table in that region, and at least the people the table counts."""
from __future__ import annotations

import glob
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import schema  # noqa: E402
from build_dev_geojson import load_population_match  # noqa: E402


# the foreign-only variables of config/natives.yaml (`foreign_only: true`)
FOREIGN_ONLY = {"foreign_born_place_of_birth", "foreign_citizenship_country", "residence_permit_citizenship_country",
                "foreign_born_country_of_birth", "immigrant_place_of_birth"}


def _counted() -> pd.DataFrame:
    frames = []
    for f in glob.glob(str(schema.PROCESSED_DIR / "*.csv")) + glob.glob(str(schema.PROCESSED_DIR / "*.parquet")):
        cols = ["region_id", "boundary_version", "year", "source_id", "category", "value", "variable"]
        try:
            d = pd.read_parquet(f, columns=cols) if f.endswith(".parquet") else pd.read_csv(f, usecols=cols, dtype={"region_id": str})
        except (ValueError, KeyError):
            continue
        frames.append(d[d["category"] != schema.NO_DATA_CATEGORY])
    return pd.concat(frames, ignore_index=True)


def test_matched_population_has_the_tables_year_and_covers_its_count():
    match = load_population_match(schema.PROCESSED_DIR / "population_matched")
    assert match, "no same-date population loaded"
    sources = {m[3] for m in match.values()}
    data = _counted()
    data = data[data["source_id"].isin(sources)]
    sums = data.groupby(["boundary_version", "region_id", "source_id", "variable"]).agg(year=("year", "first"),
                                                                                      value=("value", "sum"))
    checked = 0
    for (bv, rid, sid, var), r in sums.iterrows():
        m = match.get((bv, rid))
        if m is None or m[3] != sid or var not in FOREIGN_ONLY:
            continue
        assert m[1] == r["year"], f"{bv} {rid} {sid}: population {m[1]} for a table of {r['year']}"
        assert m[0] >= r["value"], f"{bv} {rid} {sid}: population {m[0]} < counted {r['value']}"
        checked += 1
    assert checked > 3000
