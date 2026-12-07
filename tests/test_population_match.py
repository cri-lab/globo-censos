"""Same-date populations of the foreign-only tables (data/processed/population_matched/, user decision 2026-12-07):
each population must be at least the people its table counts in that region and year."""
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
    sources = {e[3] for m in match.values() for e in m}
    sources |= {f"{s}_timeline" for s in sources}
    data = _counted()
    data = data[data["source_id"].isin(sources)]
    sums = data.groupby(["boundary_version", "region_id", "source_id", "variable", "year"])["value"].sum()
    checked = 0
    for (bv, rid, sid, var, year), value in sums.items():
        r = {"year": year, "value": value}
        if var not in FOREIGN_ONLY:
            continue
        base = sid.removesuffix("_timeline")
        entries = [e for e in match.get((bv, rid), []) if e[3] == base]
        if not entries:
            continue
        m = next((e for e in entries if e[1] == r["year"]), None)
        if m is None:
            continue
        assert m[0] >= r["value"], f"{bv} {rid} {sid} {r['year']}: population {m[0]} < counted {r['value']}"
        checked += 1
    assert checked > 3000


def test_matched_population_sources_have_a_source_md_and_a_label():
    import json
    match = load_population_match(schema.PROCESSED_DIR / "population_matched")
    en = json.loads((ROOT / "web" / "src" / "i18n" / "en.json").read_text(encoding="utf-8"))
    for sid in {e[2] for m in match.values() for e in m}:
        assert (schema.RAW_DIR / sid / "SOURCE.md").is_file(), sid
        assert f"popsource.{sid}" in en or f"popsource.{sid}_match" in en, sid
