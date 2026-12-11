"""Saint-Pierre-et-Miquelon outline (geoBoundaries SPM ADM0) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_spm_territory.py

Reads   data/raw/saint_pierre_miquelon/geoboundaries_adm0/geoBoundaries-SPM-ADM0.geojson   (Sentinel-2 land cover
        via geoBoundaries, CC BY 4.0)
Writes  data/boundaries/PMADM2022.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/PMADM2022.regions.csv   (catalog for validate.py)

Saint-Pierre-et-Miquelon, overseas collectivity of France outside NUTS, is one unit (user request 2026-12-10).
region_id = ISO 3166-1 alpha-2 "PM"; level = country (drawn with the first-level regions of the units outside NUTS,
under every Detail option, as Monaco and the Isle of Man). `country` is "PM", not "FR": the France NUTS 0 polygon
does not include it, and with "FR" the web would hide it behind that unit (web/src/main.ts, hideCoveredAlways).
boundary_version PMADM2022 (geoBoundaries says "year represented 2022"). name = "Saint-Pierre-et-Miquelon" (official
French name, as INSEE prints it), name_en = "Saint Pierre and Miquelon".

Coordinates are snapped to a 5-decimal grid with shapely.set_precision (as the other ADM1 layers).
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

RAW_GEO = schema.RAW_DIR / "saint_pierre_miquelon" / "geoboundaries_adm0" / "geoBoundaries-SPM-ADM0.geojson"
BOUNDARY_VERSION = "PMADM2022"
LEVEL = "country"
REGION_ID = "PM"
NAME = "Saint-Pierre-et-Miquelon"
NAME_EN = "Saint Pierre and Miquelon"
GRID = 1e-5


def main() -> int:
    if not RAW_GEO.is_file():
        print(f"Missing {RAW_GEO}; run pipeline/download_boundaries_spm_territory.py first")
        return 1
    g = gpd.read_file(RAW_GEO)
    if len(g) != 1 or g.iloc[0]["shapeGroup"] != "SPM":
        raise ValueError(f"expected one SPM feature, got {list(g.get('shapeGroup', []))}")
    geom = shapely.set_precision(g.geometry.values, GRID)[0]
    if not geom.is_valid or geom.is_empty:
        raise ValueError("invalid Saint-Pierre-et-Miquelon outline after snapping")

    props = {"region_id": REGION_ID, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
             "name": NAME, "name_en": NAME_EN, "country": REGION_ID}
    geo_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection",
                                    "features": [{"type": "Feature", "geometry": mapping(geom), "properties": props}]},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({geo_path.stat().st_size / 1e3:.1f} kB)")
    cat_path = schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerow([BOUNDARY_VERSION, LEVEL, REGION_ID, NAME, NAME_EN, REGION_ID])
    print(f"Saved: {cat_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
