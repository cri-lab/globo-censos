r"""Census population of Canada, its provinces and territories and its census divisions in 1996, 2001, 2006, 2011 and
2016, the same-date population of the older years of the immigrants' place of birth (canada/census_timeline,
variable immigrant_place_of_birth, foreign-only). User decision 2026-12-07: the people not counted (non-immigrants
and non-permanent residents) are shown as this population minus the immigrants counted, only with a population of
the same date. As population_statcan_census2021.py does for 2021, the population is the census count itself, read
from the same profile files (data/raw/canada/census_timeline/, nothing new downloaded): "Population, 2016",
"Population in 2011" (the 2011 census, same census day as the National Household Survey's reference date),
"Population, 2006 - 100% data", "Population, 2001 - 100% Data", "Population, 1996 (100% data)" — each geography's
own published count (never summed), only for the regions and years the timeline carries.

Writes  data/processed/population_matched/canada_statcan_census_timeline.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statcan_census_timeline as tl  # noqa: E402

SOURCE_ID = "canada/census_timeline"
FOR_SOURCE = "canada/census"   # web: baseSource of canada/census_timeline
VARIABLE = "immigrant_place_of_birth"
TIMELINE = schema.PROCESSED_DIR / "canada_statcan_census_timeline.parquet"
OUT = schema.PROCESSED_DIR / "population_matched" / "canada_statcan_census_timeline.csv"
COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id", "for_source"]


def main() -> int:
    d = pd.read_parquet(TIMELINE)
    d = d[(d["category"] != schema.NO_DATA_CATEGORY) & (d["variable"] == VARIABLE)]
    want = d[["region_id", "level", "boundary_version", "year"]].drop_duplicates()
    rows = []
    for key, (label, _) in tl.POP_LABELS.items():
        year = tl.YEAR_OF[key]
        p = tl.read(key)
        cid = p.find(label)
        for r in want[want["year"] == year].itertuples():
            v = p.values.get(r.region_id, {}).get(cid)
            if v is None or v <= 0 or v != int(v):
                raise SystemExit(f"{year} {r.region_id}: population {v!r}")
            rows.append({"region_id": r.region_id, "level": r.level, "boundary_version": r.boundary_version,
                         "year": year, "population": int(v), "source_id": SOURCE_ID, "for_source": FOR_SOURCE})
    out = pd.DataFrame(rows, columns=COLUMNS).sort_values(["year", "level", "region_id"])
    if len(out) != len(want):
        raise SystemExit(f"{len(want) - len(out)} regions without a census population")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} rows;",
          out[out["level"] == "country"][["year", "population"]].values.tolist())
    return 0


if __name__ == "__main__":
    sys.exit(main())
