"""Eurostat migr_pop1ctz / migr_pop3ctb (population on 1 January by citizenship / country of birth) -> common format.

Reads   data/raw/europa/eurostat_<dataset>/<dataset>.json   (download_eurostat_migr_pop.py)
Writes  data/processed/europa_eurostat_<dataset>.csv

Newest official national breakdown for the countries listed in download_eurostat_migr_pop.COUNTRIES (Q58): whole
population, nationals included, national level (NUTS 0) only; the regions keep their census figures.
Partition (no overlaps): NAT («Reporting country») + every 2-letter country except the reporting country itself
(which is NAT) + former countries published as such (Czechoslovakia, Serbia and Montenegro, Yugoslavia, Soviet
Union: country of birth) + published residuals (recognised non-citizens, stateless, others, unknown). Aggregates
(TOTAL, continents, EU/EFTA groups, FOR...) are excluded. The partition must add up exactly to the published TOTAL
(checked), so share = value / TOTAL. Every other NUTS 0 region: explicit `no data`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

DIMS = {"migr_pop1ctz": ("citizen", "citizenship_country"), "migr_pop3ctb": ("c_birth", "country_of_birth")}
FORMER = ["CZ_SK", "RS_ME", "EX_YU", "EX_SU"]
RESIDUALS = ["RNC", "STLS", "OTH", "UNK"]
VERSION = "NUTS2024"
# Countries downloaded for one dataset only: the other one comes from the national office (same reference date),
# so here they get the explicit `no data` row like every uncovered country.
# SI citizenship: SURS 05E1008S (transform_surs_slovenia_register.py); LU citizenship: STATEC DF_B1113, 1 Jan 2026
# (transform_statec_luxembourg.py), newer than Eurostat's year.
# NO citizenship: SSB 11366, 1 Jan 2026 (transform_ssb_norway.py); LV country of birth: CSP register, 1 Jan 2026.
# IT both: ISTAT RCS, same 1 Jan 2025 register figures down to the municipality (transform_istat_rcs.py).
# BE citizenship: Statbel popstranger, 1 Jan 2025 in its timeline and 1 Jan 2026 as current (transform_statbel_popstranger.py).
SKIP = {"migr_pop1ctz": {"SI", "LU", "NO", "IT", "BE"}, "migr_pop3ctb": {"LV", "IT"}}


def raw_path(dataset: str) -> Path:
    return schema.RAW_DIR / "europa" / ("eurostat_" + dataset) / (dataset + ".json")


def transform(dataset: str) -> pd.DataFrame:
    dim, variable = DIMS[dataset]
    source_id = "europa/eurostat_" + dataset
    d = json.loads(raw_path(dataset).read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    cat = {k: d["dimension"][k]["category"] for k in ids}
    for k in ids:
        if k not in (dim, "geo") and size[ids.index(k)] != 1:
            raise ValueError(f"unexpected dimension {k}: {size}")
    (year,) = (int(y) for y in cat["time"]["index"])
    labels, cidx, gidx = cat[dim]["label"], cat[dim]["index"], cat["geo"]["index"]
    n_geo = size[ids.index("geo")]
    if ids.index(dim) > ids.index("geo"):
        raise ValueError("dimension order changed")
    vals = d["value"]

    def get(code: str, geo: str):
        return vals.get(str(cidx[code] * n_geo + gidx[geo]))

    rows, covered = [], set()
    for geo in gidx:
        if geo in SKIP.get(dataset, ()):
            continue
        total = get("TOTAL", geo)
        leaves = ["NAT"] + [k for k in labels if len(k) == 2 and k != geo] + FORMER + RESIDUALS
        data = {k: get(k, geo) for k in leaves if k in cidx}
        data = {k: v for k, v in data.items() if v}
        if not total or not data.get("NAT"):
            continue
        if sum(data.values()) != total:
            raise ValueError(f"{dataset} {geo}: partition {sum(data.values())} != TOTAL {total}")
        covered.add(geo)
        rows += [dict(region_id=geo, level="NUTS0", boundary_version=VERSION, year=year, layer="culture",
                      variable=variable, category=labels[k], value=float(v), share=v / total, source_id=source_id)
                 for k, v in data.items()]
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / (VERSION + ".regions.csv"), dtype=str, keep_default_na=False)
    others = nuts.loc[(nuts["level"] == "NUTS0") & ~nuts["region_id"].isin(covered), "region_id"]
    rows += [dict(region_id=rid, level="NUTS0", boundary_version=VERSION, year=year, layer="culture",
                  variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=source_id)
             for rid in others]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    for dataset in sys.argv[1:] or list(DIMS):
        df = transform(dataset)
        out = schema.PROCESSED_DIR / f"europa_eurostat_{dataset}.csv"
        df.to_csv(out, index=False)
        d = df[df["category"] != schema.NO_DATA_CATEGORY]
        print(out, len(df), "rows; year", sorted(df["year"].unique()), "; countries", sorted(d["region_id"].unique()),
              "; categories", d["category"].nunique())
        print(d.nlargest(5, "value")[["region_id", "category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
