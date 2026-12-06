"""Greenland population by place of birth (Statistics Greenland, population register) -> common format, by
municipality (GLMUN2018).

File: see data/raw/greenland/statgl_bexst8g/SOURCE.md (JSON-stat 2 extract of table BEXST8G, English edition,
1 January of the latest year, gender = Total, all ages).

Mode (rule 3: categories as published, gaps never estimated):
  - culture/country_of_birth   place of birth: Greenland, Faroe Islands, Denmark, Nordics, Rest of Europe, Africa,
                               America, Asia, Oceania (as published; "Total" left out)
The categories must add up exactly to the published total of each unit, and the six units to Greenland's total.
Zero cells are left out, as for the other sources. Shares are over the population of the unit. The variable name is
shared with the Eurostat census hub, so build_dev_geojson.py gives it the "__national" suffix (own mode).

Labels are already English (Statistics Greenland's English edition), so `category` = the published label.

Geography: Statistics Greenland municipality label -> GLMUN2018 unit (STATGL_NAMES of
transform_boundaries_greenland_municipalities.py); "Outside municipalities" (National Park and Pituffik) -> GL-UO.
The published "Total" unit (Greenland as a whole; checked to equal the sum of the six units) -> "GL" at level NUTS0
on the whole-country polygon GLADM2026, drawn at the Countries level.
Year = the reference year of the extract (population on 1 January).

Writes data/processed/greenland_statgl_register.csv.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_greenland_municipalities import (  # noqa: E402
    BOUNDARY_VERSION, COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION, LEVEL, STATGL_NAMES)

RAW = schema.RAW_DIR / "greenland" / "statgl_bexst8g"
OUT = schema.PROCESSED_DIR / "greenland_statgl_register.csv"
SOURCE_ID = "greenland/statgl_bexst8g"
LAYER, VARIABLE = "culture", "country_of_birth"
CAT_DIM, UNIT_DIM = "place of birth", "district"


def labels(ds: dict, dim: str) -> list[tuple[str, str]]:
    cat = ds["dimension"][dim]["category"]
    return [(code, cat["label"][code].strip()) for code in sorted(cat["index"], key=cat["index"].get)]


def cells(ds: dict) -> tuple[list, list, dict, int]:
    """Places of birth, units, {(unit code, place code): value} and the year (other dimensions must be single)."""
    ids, size = ds["id"], ds["size"]
    if CAT_DIM not in ids or UNIT_DIM not in ids:
        raise ValueError(f"unexpected dimensions {ids}")
    for dim, n in zip(ids, size):
        if dim not in (CAT_DIM, UNIT_DIM) and n != 1:
            raise ValueError(f"{dim}: {n} values, expected 1")
    gender = labels(ds, "gender")
    if gender[0][1] != "Total":
        raise ValueError(f"gender is not Total: {gender}")
    year = int(labels(ds, "time")[0][0])
    places, units = labels(ds, CAT_DIM), labels(ds, UNIT_DIM)
    status = ds.get("status") or {}
    out = {}
    for u_i, (u, _) in enumerate(units):
        for p_i, (p, _) in enumerate(places):
            pos = {CAT_DIM: p_i, UNIT_DIM: u_i}
            i = 0
            for dim, n in zip(ids, size):
                i = i * n + pos.get(dim, 0)
            v = ds["value"][i]
            if (isinstance(status, dict) and status.get(str(i))) or not isinstance(v, (int, float)) or v < 0:
                raise ValueError(f"cell {u}/{p}: unexpected {v!r}")
            out[u, p] = float(v)
    return places, units, out, year


def transform(ds: dict, source_id: str = SOURCE_ID, gap: int = 0) -> tuple[pd.DataFrame, float, int, int]:
    """One extract -> (common-format rows, Greenland's total, year, number of places of birth).

    gap: largest accepted shortfall of the places of birth against a published total, in persons (0 = exact; only
    where the user accepted it, QUESTIONS.md Q128.1). With a shortfall the shares are over the sum of the published
    places of birth (nothing is added or estimated)."""
    places, units, val, year = cells(ds)
    if places[0][1] != "Total" or units[0][1] != "Total":
        raise ValueError("first place of birth / unit is not the total")
    rid = {name: code for code, name in STATGL_NAMES.items()}
    names = {u: name for u, name in units[1:]}
    if set(names.values()) != set(rid):
        raise ValueError(f"units {sorted(names.values())} != {sorted(rid)}")
    rows, sums = [], 0.0
    targets = [(units[0][0], COUNTRY_ID, COUNTRY_LEVEL, COUNTRY_VERSION, "Greenland")] + [
        (u, rid[name], LEVEL, BOUNDARY_VERSION, name) for u, name in names.items()]
    for u, code, level, version, name in targets:
        total = val[u, places[0][0]]
        items = [(pname, val[u, p]) for p, pname in places[1:] if val[u, p] > 0]
        added = sum(v for _, v in items)
        if total <= 0 or not 0 <= total - added <= gap:
            raise ValueError(f"{name}: categories add up to {added}, total {total}")
        if code != COUNTRY_ID:
            sums += total
        rows += [{"region_id": code, "level": level, "boundary_version": version, "year": year,
                  "layer": LAYER, "variable": VARIABLE, "category": pname, "value": v, "share": v / added,
                  "source_id": source_id} for pname, v in items]
    country = val[units[0][0], places[0][0]]
    if sums != country:
        raise ValueError(f"units add up to {sums}, Greenland {country}")
    return pd.DataFrame(rows, columns=schema.COLUMNS), country, year, len(places) - 1


def main() -> int:
    files = sorted(RAW.glob("BEXST8G_*.json"))
    if not files:
        print(f"Missing extract in {RAW}; run pipeline/download_statgl_greenland.py first")
        return 1
    ds = json.loads(files[-1].read_bytes().decode("utf-8-sig"))
    df, country, year, n_places = transform(ds)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Greenland {country:.0f} on 1 January {year}, {n_places} places of birth")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
