"""Ukraine and Andorra as one unit each (union of their first-level units) -> country-level geometry and catalog.

Usage:  .venv/Scripts/python.exe pipeline/transform_boundaries_country_units.py

User request 2026-12-10: at the Countries level Ukraine and Andorra must be one country, not their oblasts and
parishes (as Belarus's BYADM2019 and Russia's RUADM2017 already are). Each unit is the union of the units of an
existing geometry, snapped to the same 5-decimal grid:

    UAADM2017 (NUTS0, "UA")  = the 27 units of UAOBL2017 (24 oblasts, Crimea, Kyiv city, Sevastopol)
    ADADM2007 (NUTS0, "AD")  = the 7 parishes of ADPAR2007

They carry only national figures as published (census 2001 Ukraine line; Andorra register lines checked against the
published Andorra total; Political Regimes of the World country values) and are drawn at the Countries level; the
first-level units stay for the finer levels (web/src/main.ts, hideCoveredAlways).

Writes data/boundaries/{UAADM2017,ADADM2007}.geojson + .regions.csv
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

GRID = 1e-5
# version -> (source geometry, region_id, name as the national statistics office prints it, English name)
UNITS = {
    "UAADM2017": ("UAOBL2017", "UA", "Україна", "Ukraine"),
    "ADADM2007": ("ADPAR2007", "AD", "Andorra", "Andorra"),
}
LEVEL = "NUTS0"


def main() -> int:
    for version, (src, rid, name, name_en) in UNITS.items():
        g = gpd.read_file(schema.BOUNDARIES_DIR / f"{src}.geojson")
        geom = shapely.set_precision(shapely.union_all(g.geometry.values), GRID)
        feature = {"type": "Feature", "geometry": mapping(geom),
                   "properties": {"region_id": rid, "level": LEVEL, "boundary_version": version,
                                  "name": name, "name_en": name_en, "country": rid}}
        geo_path = schema.BOUNDARIES_DIR / f"{version}.geojson"
        geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": [feature]},
                                       ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        cat_path = schema.BOUNDARIES_DIR / f"{version}.regions.csv"
        with cat_path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
            w.writerow((version, LEVEL, rid, name, name_en, rid))
        print(f"Saved: {geo_path} ({len(g)} units -> 1, {geo_path.stat().st_size / 1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
