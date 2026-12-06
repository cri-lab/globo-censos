"""ONS boundaries -> the 21 two-tier counties of England (December 2023), for the figures published by upper-tier
local authority (DfE school census). QUESTIONS.md Q85 = A (answered 2026-12-06): official ONS geometry.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_uk_counties.py

Reads (data/raw/uk/ons_geography/, pipeline/download_boundaries_uk.py):
  CTYUA_DEC_2023_UK_BGC.geojson   Counties and Unitary Authorities (December 2023): the E10 features are used (the
                                  unitary authorities, metropolitan districts and London boroughs are LADs already)
  LAD23_CTY23_EN_LU.json          Local Authority District to County (December 2023) Lookup in England
Writes:
  data/boundaries/UKCTY2023.geojson / .regions.csv   boundary_version UKCTY2023, level "local_authority" (drawn in
                                                     the local authority level, web Detail option Municipalities)

region_id = ONS GSS county code (E10...), name = CTYUA23NM (English, as published), name_en empty. Each county is a
derived unit over its districts: `derived` = True, `components` = the LAD23 codes of its districts (from the ONS
lookup), so the web draws either the county or its districts, whichever has figures in the current mode
(web/src/unified.ts). Checked: 21 counties, each listed in the lookup, every district of the lookup a UKLAD2023 area
and in exactly one county. The geometry is the ONS one (BGC, generalised 20 m), snapped to the output grid and
cleaned into a coverage with the same simplification step as the LADs (transform_boundaries_uk.simplify_level).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_boundaries_uk as uk  # noqa: E402

CTYUA_GEO = uk.RAW / "CTYUA_DEC_2023_UK_BGC.geojson"
LOOKUP = uk.RAW / "LAD23_CTY23_EN_LU.json"
VERSION = "UKCTY2023"
N_COUNTIES = 21


def main() -> int:
    geo = json.loads(CTYUA_GEO.read_text(encoding="utf-8"))
    lookup = json.loads(LOOKUP.read_text(encoding="utf-8"))["features"]
    lad = set(pd.read_csv(schema.BOUNDARIES_DIR / f"{uk.LAD_VERSION}.regions.csv", dtype=str)["region_id"])
    districts: dict[str, list[str]] = {}
    for r in lookup:
        if not r["CTY23CD"].startswith("E10"):   # metropolitan counties (E11) and Inner/Outer London (E13): not drawn
            continue
        if r["LAD23CD"] not in lad:
            raise ValueError(f"district {r['LAD23CD']} of the lookup is not a {uk.LAD_VERSION} area")
        districts.setdefault(r["CTY23CD"], []).append(r["LAD23CD"])
    all_lads = [c for v in districts.values() for c in v]
    if len(all_lads) != len(set(all_lads)):
        raise ValueError("a district is listed under two counties")
    feats = [f for f in geo["features"] if f["properties"]["CTYUA23CD"].startswith("E10")]
    if len(feats) != N_COUNTIES or {f["properties"]["CTYUA23CD"] for f in feats} != set(districts):
        raise ValueError(f"{len(feats)} E10 counties; lookup counties {len(districts)}")
    features, catalog = [], []
    for f in feats:
        code, name = f["properties"]["CTYUA23CD"], uk.clean(f["properties"]["CTYUA23NM"])
        features.append(uk.feature(f["geometry"], {
            "region_id": code, "level": uk.LAD_LEVEL, "boundary_version": VERSION, "name": name, "name_en": "",
            "country": uk.COUNTRY, "derived": True, "components": sorted(districts[code])}))
        catalog.append((VERSION, uk.LAD_LEVEL, code, name, "", uk.COUNTRY))
    uk.simplify_level(features)
    uk.write(VERSION, features, catalog)
    return 0


if __name__ == "__main__":
    sys.exit(main())
