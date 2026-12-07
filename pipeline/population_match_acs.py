r"""Total population of the ACS releases on the map (B05012 "Nativity in the United States", total), as the same-date
population of their foreign-born table (B05006, variable foreign_born_place_of_birth).

User decision 2026-12-07: a foreign-only table's uncovered people (here the people born in the United States) are
shown as the population minus the people counted, only with a population of the SAME reference date. For the ACS
the population of the same survey and period is published with the table: B05012_E001 (total population) of the
same release, whose foreign-born row equals B05006's total, so the difference is B05012's "Native" row.

Reads   data/raw/eeuu/acs5_2024/acsdt5y2024-b05012.dat (5-year 2020-2024) and data/raw/eeuu/acs1_2025/acsdt1y2025-b05012.dat
        (1-year 2025), Table-Based Summary Files downloaded by download_acs.py (see their SOURCE.md)
Writes  data/processed/population_matched/eeuu_acs.csv for the counties, states and nation (CB2024) that have
        B05006 figures of that release in data/processed/eeuu_acs_B05006.parquet
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_acs import LEVELS, NATION_ID  # noqa: E402

RELEASES = {  # source id of the B05006 figures -> (raw B05012 file, year)
    "eeuu/acs5_2024": (schema.RAW_DIR / "eeuu" / "acs5_2024" / "acsdt5y2024-b05012.dat", 2024),
    "eeuu/acs1_2025": (schema.RAW_DIR / "eeuu" / "acs1_2025" / "acsdt1y2025-b05012.dat", 2025),
}
FOREIGN_BORN = schema.PROCESSED_DIR / "eeuu_acs_B05006.parquet"
OUT = schema.PROCESSED_DIR / "population_matched" / "eeuu_acs.csv"
COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id", "for_source"]


def main() -> int:
    fb = pd.read_parquet(FOREIGN_BORN)
    fb = fb[fb["category"] != schema.NO_DATA_CATEGORY]
    rows = []
    for source_id, (path, year) in RELEASES.items():
        raw = pd.read_csv(path, sep="|", dtype=str, usecols=["GEO_ID", "B05012_E001", "B05012_E003"])
        mine = fb[fb["source_id"] == source_id]
        for (level, version), g in mine.groupby(["level", "boundary_version"]):
            prefix = LEVELS[level]
            sub = raw[raw["GEO_ID"].str.startswith(prefix)].copy()
            sub["region_id"] = NATION_ID if level == "nation" else sub["GEO_ID"].str[len(prefix):]
            if level == "nation":
                sub = sub[sub["GEO_ID"] == prefix]
            sub = sub.set_index("region_id")
            for rid, gg in g.groupby("region_id"):
                if rid not in sub.index:
                    raise SystemExit(f"{source_id} {level} {rid}: not in {path.name}")
                total, foreign = int(sub.at[rid, "B05012_E001"]), int(sub.at[rid, "B05012_E003"])
                counted = int(round(gg["value"].sum()))
                if counted > foreign:   # B05006's countries never exceed B05012's foreign-born
                    raise SystemExit(f"{source_id} {rid}: B05006 adds up to {counted} > foreign-born {foreign}")
                rows.append({"region_id": rid, "level": level, "boundary_version": version, "year": year,
                             "population": total, "source_id": source_id, "for_source": source_id})
    out = pd.DataFrame(rows, columns=COLUMNS)
    if out.duplicated(["boundary_version", "region_id"]).any():
        raise SystemExit("a region has foreign-born figures from both releases")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
