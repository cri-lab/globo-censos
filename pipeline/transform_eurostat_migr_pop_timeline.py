"""Eurostat migr_pop1ctz / migr_pop3ctb older years (download_eurostat_migr_pop_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/europa/eurostat_<dataset>_timeline/<dataset>.json
Writes  data/processed/europa_eurostat_migr_pop_timeline.parquet

Same partition and checks as transform_eurostat_migr_pop.py (NAT + every country + former countries + published
residuals, adding up exactly to the published TOTAL; national level, NUTS 0), one block per year at 1 January, for
every country of the NUTS 2024 catalogue Eurostat publishes, except:
  - a country and year whose published items do not add up to the total (e.g. only broad groups published): skipped;
  - a country, variable and year that another source already gives at national level (a national register, census
    or timeline source, which wins: two sources with data for one region and mode are never mixed);
  - Türkiye: the map covers only Eastern Thrace, so a figure for the whole country is never drawn on it.
Skipped countries and years are left out (`no data` in that year's block for the variable).
Variables keep the base names (citizenship_country, country_of_birth); build_dev_geojson.py gives them the
"__national" keys like the newest Eurostat figures.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_eurostat_migr_pop as base  # noqa: E402

OUT = schema.PROCESSED_DIR / "europa_eurostat_migr_pop_timeline.parquet"   # Parquet: one block per year 2001-2025
EXCLUDED = {"TR"}
HUB_PREFIX = "europa_eurostat_cens_"   # Eurostat census hub (NUTS 2021): its own modes


def taken() -> set[tuple[str, str, int]]:
    """(country, variable, year) given at NUTS 0 with data by any other source."""
    out = set()
    variables = {v for _, v in base.DIMS.values()}
    for path in sorted(schema.PROCESSED_DIR.glob("*")):
        if path.suffix not in (".csv", ".parquet") or path.name.startswith(HUB_PREFIX) or path == OUT:
            continue
        cols = ["region_id", "level", "variable", "year", "category"]
        df = pd.read_parquet(path, columns=cols) if path.suffix == ".parquet" else pd.read_csv(path, usecols=cols, dtype=str)
        df = df[(df["level"].astype(str) == "NUTS0") & df["variable"].astype(str).isin(variables)
                & (df["category"].astype(str) != schema.NO_DATA_CATEGORY)]
        out |= {(str(r), str(v), int(float(y))) for r, v, y in df[["region_id", "variable", "year"]].drop_duplicates().itertuples(index=False)}
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / (base.VERSION + ".regions.csv"), dtype=str, keep_default_na=False)
    countries = set(nuts.loc[nuts["level"] == "NUTS0", "region_id"]) - EXCLUDED
    busy = taken()
    rows, report = [], {}
    for dataset, (dim, variable) in base.DIMS.items():
        source_id = f"europa/eurostat_{dataset}_timeline"
        d = json.loads((schema.RAW_DIR / source_id / f"{dataset}.json").read_text(encoding="utf-8"))
        ids, size = d["id"], d["size"]
        cat = {k: d["dimension"][k]["category"] for k in ids}
        for k in ids:
            if k not in (dim, "geo", "time") and size[ids.index(k)] != 1:
                raise ValueError(f"unexpected dimension {k}: {size}")
        labels, cidx, gidx, tidx = cat[dim]["label"], cat[dim]["index"], cat["geo"]["index"], cat["time"]["index"]
        stride = {k: 1 for k in ids}
        for i in range(len(ids) - 2, -1, -1):
            stride[ids[i]] = stride[ids[i + 1]] * size[i + 1]
        vals = d["value"]
        for time, ti in sorted(tidx.items()):
            year = int(time)
            covered, skipped = set(), []
            for geo, gi in gidx.items():
                if geo not in countries:
                    continue
                if (geo, variable, year) in busy:
                    skipped.append(f"{geo} (other source)")
                    continue
                get = lambda code: vals.get(str(cidx[code] * stride[dim] + gi * stride["geo"] + ti * stride["time"]))  # noqa: E731
                total = get("TOTAL")
                leaves = ["NAT"] + [k for k in labels if len(k) == 2 and k != geo] + base.FORMER + base.RESIDUALS
                data = {k: get(k) for k in leaves if k in cidx}
                data = {k: v for k, v in data.items() if v}
                if not total or not data.get("NAT"):
                    continue
                if sum(data.values()) != total:
                    skipped.append(f"{geo} (items {sum(data.values()):.0f} != total {total:.0f})")
                    continue
                covered.add(geo)
                rows += [dict(region_id=geo, level="NUTS0", boundary_version=base.VERSION, year=year, layer="culture",
                              variable=variable, category=labels[k], value=float(v), share=v / total,
                              source_id=source_id) for k, v in data.items()]
            rows += [dict(region_id=rid, level="NUTS0", boundary_version=base.VERSION, year=year, layer="culture",
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=source_id)
                     for rid in nuts.loc[nuts["level"] == "NUTS0", "region_id"] if rid not in covered]
            report[(variable, year)] = (sorted(covered), skipped)
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), report


def main() -> int:
    df, report = transform()
    df.to_parquet(OUT, index=False, compression="zstd")   # annual years: mostly "no data" rows, compress well
    for (variable, year), (covered, skipped) in report.items():
        print(variable, year, len(covered), "countries:", " ".join(covered))
        print("   skipped:", "; ".join(skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
