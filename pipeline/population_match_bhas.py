r"""Total population of Bosnia and Herzegovina and its entities at the 2013 census, as the same-date population of
the census table of foreign citizens (bih/bhas_census2013, foreign_citizenship_country, Book 8 Table 10).

User decision 2026-12-07: a foreign-only table's uncovered people (citizens of BiH) are shown as the population minus
the people counted, only with a population of the SAME reference date: here the census's own total (census of
1-15 October 2013). It is read from the processed ethnicity table of the same census (transform_bhas_bih.py checks
that its categories add up exactly to the published Total of each area), so it is the published Total.

Reads   data/processed/bih_bhas_census2013.csv
Writes  data/processed/population_matched/bih_bhas_census2013.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "bih/bhas_census2013"
IN = schema.PROCESSED_DIR / "bih_bhas_census2013.csv"
OUT = schema.PROCESSED_DIR / "population_matched" / "bih_bhas_census2013.csv"
COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id", "for_source"]


def main() -> int:
    df = pd.read_csv(IN, dtype={"region_id": str})
    df = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["source_id"] == SOURCE_ID)]
    totals = {v: g.groupby(["region_id", "level", "boundary_version", "year"])["value"].sum()
              for v, g in df.groupby("variable") if v in ("ethnicity", "religion", "mother_tongue")}
    eth = totals["ethnicity"]
    for v, t in totals.items():   # the three whole-population tables must give the same totals
        if not t.equals(eth):
            raise SystemExit(f"{v} totals differ from ethnicity totals")
    foreign = df[df["variable"] == "foreign_citizenship_country"]["region_id"].unique()
    out = pd.DataFrame([{"region_id": rid, "level": lvl, "boundary_version": bv, "year": int(y),
                         "population": int(v), "source_id": SOURCE_ID, "for_source": SOURCE_ID}
                        for (rid, lvl, bv, y), v in eth.items() if rid in foreign], columns=COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions; {out[['region_id', 'population']].values.tolist()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
