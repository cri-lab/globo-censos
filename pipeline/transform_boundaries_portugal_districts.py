"""Derived boundaries: Portugal's 18 mainland districts and the 11 islands of the Azores and Madeira, dissolved from
the official GISCO LAU 2024 civil parishes, for INE's historical census series (1991 census, year-2000 step of the
timeline, QUESTIONS.md Q125).

INE's historical census series are published by "district / island" (geographic codes 101-118 for the districts,
241-249 for the Azores islands, 331-332 for the Madeira islands). The 6-digit DICOFRE of the parishes (LAU 2024 code)
starts with the same 2-digit district / island code of the official administrative map (CAOP): 01-18 the districts,
31-32 Madeira and Porto Santo, 41-49 the Azores islands. Each unit is the union of the parishes whose first two
digits are its code (the outer boundary is official; nothing is split). Checked: the 29 two-digit prefixes of the
3,092 parishes are exactly the 29 places of the series (INE code minus 100, 200 or 300), and the names match.
District boundaries have not changed since 1991 (the municipalities created in 1998, Odivelas, Trofa and Vizela, lie
inside one district each).

region_id: `PT_<DI>` (2 digits; the concelhos are `PT_<DICO>`, 4, and the parishes `PT_<DICOFRE>`, 6, so ids never
collide); level NUTS3 (drawn with the NUTS 3 regions, Detail option "Regions", as the derived DEAZR2025 units);
boundary_version PTDIS2024; name = INE's place name; name_en empty. `derived` = True, `components` = the NUTS 2024
NUTS 3 regions the unit overlaps (by more than 1 % of the unit's area), so the web draws the district / island
instead of those regions only in the modes and years it has figures for, and the regions everywhere else
(web/src/unified.ts).

Reads   data/boundaries/LAU2024.geojson, data/boundaries/NUTS2024.geojson,
        data/raw/portugal/ine_census_historical_timeline/0014361.PT.json (names)
Writes  data/boundaries/PTDIS2024.geojson, data/boundaries/PTDIS2024.regions.csv

Usage: python transform_boundaries_portugal_districts.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import mapping

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BOUNDARY_VERSION = "PTDIS2024"
LEVEL = "NUTS3"
LAU_GEOJSON = schema.BOUNDARIES_DIR / "LAU2024.geojson"
NUTS_GEOJSON = schema.BOUNDARIES_DIR / "NUTS2024.geojson"
NAMES = schema.RAW_DIR / "portugal" / "ine_census_historical_timeline" / "0014361.PT.json"
N_UNITS = 29
GRID = 1e-5
MIN_OVERLAP = 0.01


def place_names(path: Path = NAMES) -> dict[str, str]:
    """{2-digit DI: INE place name} of the districts and islands (3-digit geocod) of an INE historical series."""
    j = json.loads(path.read_text(encoding="utf-8"))[0]
    (year,) = j["Dados"].keys()
    out = {r["geocod"][1:]: r["geodsg"].strip() for r in j["Dados"][year] if len(r["geocod"]) == 3}
    if len(out) != N_UNITS:
        raise ValueError(f"{len(out)} districts/islands in {path.name}, expected {N_UNITS}")
    return out


def main() -> int:
    if not NAMES.is_file():
        print(f"Missing {NAMES}; run pipeline/download_ine_portugal_census_historical_timeline.py first")
        return 1
    names = place_names()
    lau = gpd.read_file(LAU_GEOJSON, where="region_id LIKE 'PT_%'").set_index("region_id")
    lau["geometry"] = shapely.set_precision(lau.geometry.values, GRID)
    lau["di"] = [r[3:5] for r in lau.index]
    if set(lau["di"]) != set(names):
        raise ValueError(f"parish prefixes and INE places differ: {sorted(set(lau['di']) ^ set(names))}")
    nuts = gpd.read_file(NUTS_GEOJSON)
    nuts = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("PT")].set_index("region_id")
    features, catalog = [], []
    for di in sorted(names):
        geom = shapely.set_precision(lau[lau["di"] == di].geometry.union_all(), GRID)
        area = geom.area
        comps = sorted(r for r, g in nuts.geometry.items() if g.intersection(geom).area > MIN_OVERLAP * area)
        if not comps:
            raise ValueError(f"{di} {names[di]}: no NUTS 3 region under it")
        rid = f"PT_{di}"
        features.append({"type": "Feature", "geometry": mapping(geom),
                         "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                                        "name": names[di], "name_en": "", "country": "PT", "derived": True,
                                        "components": comps}})
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, names[di], "", "PT"))
        print(rid, names[di], comps)
    geo_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({len(features)} features, {geo_path.stat().st_size / 1e6:.2f} MB)")
    cat_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerows(catalog)
    print(f"Saved: {cat_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
