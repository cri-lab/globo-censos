"""Eurostat population on 1 January by broad groups of citizenship / country of birth (Croatia, Greece, Cyprus,
Poland, Malta, Ireland, Liechtenstein) -> common format.

Reads   data/raw/europa/eurostat_migr_pop_groups/migr_pop{1ctz,3ctb}.json   (download_eurostat_migr_pop_groups.py)
Writes  data/processed/europa_eurostat_migr_pop_groups.csv

QUESTIONS.md Q68 (answered 2026-11-26): a variant of the nationality and country-of-birth modes, never the main
variable (the 2021 census by country stays main). Variables citizenship_group / country_of_birth_group, whole
population, national level. Partition (no overlaps): NAT + EU27_2020_FOR + NEU27_2020_FOR + STLS + UNK (STLS only
for citizenship); it must add up exactly to the published TOTAL (checked). Categories as published by Eurostat.
Every other NUTS 0 region: explicit 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "europa/eurostat_migr_pop_groups"
RAW = schema.RAW_DIR / "europa" / "eurostat_migr_pop_groups"
OUT = schema.PROCESSED_DIR / "europa_eurostat_migr_pop_groups.csv"
DIMS = {"migr_pop1ctz": ("citizen", "citizenship_group"), "migr_pop3ctb": ("c_birth", "country_of_birth_group")}
LEAVES = ["NAT", "EU27_2020_FOR", "NEU27_2020_FOR", "STLS", "UNK"]
VERSION = "NUTS2024"


def transform() -> pd.DataFrame:
    rows, nuts = [], pd.read_csv(schema.BOUNDARIES_DIR / (VERSION + ".regions.csv"), dtype=str, keep_default_na=False)
    for ds, (dim, variable) in DIMS.items():
        d = json.loads((RAW / f"{ds}.json").read_text(encoding="utf-8"))
        ids, size = d["id"], d["size"]
        cat = {k: d["dimension"][k]["category"] for k in ids}
        if any(size[ids.index(k)] != 1 for k in ids if k not in (dim, "geo")) or ids.index(dim) > ids.index("geo"):
            raise ValueError(f"{ds}: unexpected dimensions {ids} {size}")
        (year,) = (int(y) for y in cat["time"]["index"])
        labels, cidx, gidx = cat[dim]["label"], cat[dim]["index"], cat["geo"]["index"]
        n_geo = size[ids.index("geo")]
        covered = set()
        for geo in gidx:
            get = lambda k: d["value"].get(str(cidx[k] * n_geo + gidx[geo])) if k in cidx else None  # noqa: E731
            total = get("TOTAL")
            data = {k: get(k) for k in LEAVES if get(k)}
            if not total or sum(data.values()) != total:
                raise ValueError(f"{ds} {geo}: groups {sum(data.values())} != TOTAL {total}")
            covered.add(geo)
            rows += [dict(region_id=geo, level="NUTS0", boundary_version=VERSION, year=year, layer="culture",
                          variable=variable, category=labels[k], value=float(v), share=v / total, source_id=SOURCE_ID)
                     for k, v in data.items()]
        rows += [dict(region_id=rid, level="NUTS0", boundary_version=VERSION, year=year, layer="culture",
                      variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in nuts.loc[(nuts["level"] == "NUTS0") & ~nuts["region_id"].isin(covered), "region_id"]]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows")
    print(d[["region_id", "variable", "category", "share"]].round(4).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
