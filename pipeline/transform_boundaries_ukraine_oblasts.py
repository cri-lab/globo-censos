"""Ukraine first-level units (geoBoundaries UKR ADM1) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_ukraine_oblasts.py

Reads   data/raw/ukraine/geoboundaries_adm1/geoBoundaries-UKR-ADM1.geojson   (27 units, OpenStreetMap via geoBoundaries)
Writes  data/boundaries/UAOBL2017.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/UAOBL2017.regions.csv   (catalog for validate.py)

region_id = ISO 3166-2 code (geoBoundaries `shapeISO`: UA-05, UA-43, ...); level = oblast (the Autonomous
Republic of Crimea, Kyiv city and Sevastopol city are first-level units like the 24 oblasts); boundary_version
UAOBL2017 (geoBoundaries "year represented" 2017: the same 27 units as in the 2001 census tables). name = the
territory's name as Ukrstat prints it in the territory selector of the English census website (2001 census);
name_en = the geoBoundaries `shapeName` (English, as published there).

Land only (user request 2026-12-09): geoBoundaries' units include the territorial sea (Sevastopol, Crimea and the
southern oblasts reached far into the Black Sea and the Sea of Azov), so they are clipped to land: Ukraine's GISCO
NUTS 2024 outline (1:1 million, the coastline used for the rest of Europe) plus the land of its neighbours (GISCO
NUTS 0 of Poland, Slovakia, Hungary and Romania; Natural Earth 1:10m for Moldova, Belarus and Russia), so that land
which OSM and GISCO draw slightly differently along the land borders is kept and no gap opens there.

Coordinates are snapped to a 5-decimal grid with shapely.set_precision; the result must be a valid coverage
(no gaps or overlaps; checked) for the shared-border simplification of build_dev_geojson.py.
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

RAW_GEO = schema.RAW_DIR / "ukraine" / "geoboundaries_adm1" / "geoBoundaries-UKR-ADM1.geojson"
BOUNDARY_VERSION = "UAOBL2017"
LEVEL = "oblast"
GRID = 1e-5
NUTS_FILE = schema.BOUNDARIES_DIR / "NUTS2024.geojson"
NE_ADMIN0 = schema.RAW_DIR / "world" / "natural_earth_admin0" / "ne_10m_admin_0_countries.zip"
NUTS_NEIGHBOURS = {"UA", "PL", "SK", "HU", "RO"}
NE_NEIGHBOURS = {"MDA", "BLR", "RUS"}
# ISO 3166-2 -> name as printed by Ukrstat in the territory selector of the 2001 census website (English edition).
UKRSTAT_NAMES = {
    "UA-43": "Autonomouse Republic of Crimea",
    "UA-05": "Vinnytsia region",
    "UA-07": "Volyn' region",
    "UA-12": "Dnipropetrovs'k region",
    "UA-14": "Donets'k region",
    "UA-18": "Zhytomyr region",
    "UA-21": "Zakarpattia region",
    "UA-23": "Zaporizhzhia region",
    "UA-26": "Ivano-Frankivs'k region",
    "UA-32": "Kyiv region",
    "UA-35": "Kirovohrad region",
    "UA-09": "Luhans'k region",
    "UA-46": "L'viv region",
    "UA-48": "Mykolaiv region",
    "UA-51": "Odesa region",
    "UA-53": "Poltava region",
    "UA-56": "Rivne region",
    "UA-59": "Sumy region",
    "UA-61": "Ternopil' region",
    "UA-63": "Kharkiv region",
    "UA-65": "Kherson region",
    "UA-68": "Khmel'nyts'kyi region",
    "UA-71": "Cherkasy region",
    "UA-77": "Chernivtsi region",
    "UA-74": "Chernihiv region",
    "UA-30": "The city of Kyiv",
    "UA-40": "The city of Sevastopol' (city council)",
}


def land_mask():
    """Ukraine's land outline plus its neighbours' land (see the module docstring)."""
    nuts = gpd.read_file(NUTS_FILE)
    parts = list(nuts[(nuts["level"] == "NUTS0") & nuts["region_id"].isin(NUTS_NEIGHBOURS)].geometry)
    if len(parts) != len(NUTS_NEIGHBOURS):
        raise ValueError("land mask: a NUTS 0 outline is missing")
    ne = gpd.read_file(f"zip://{NE_ADMIN0}")
    ne_parts = list(ne[ne["ADM0_A3"].isin(NE_NEIGHBOURS)].geometry)
    if len(ne_parts) != len(NE_NEIGHBOURS):
        raise ValueError("land mask: a Natural Earth country is missing")
    return shapely.union_all(parts + ne_parts)


def clip_to_land(geoms):
    """Each unit without its sea: polygons only (lines and points of the intersection dropped)."""
    mask = land_mask()
    shapely.prepare(mask)
    out = []
    for geom in geoms:
        clipped = shapely.intersection(geom, mask)
        polys = [p for p in shapely.get_parts(clipped) if p.geom_type == "Polygon" and p.area > 0]
        out.append(shapely.MultiPolygon(polys) if len(polys) != 1 else polys[0])
    return out


def main() -> int:
    if not RAW_GEO.is_file():
        print(f"Missing {RAW_GEO}; run pipeline/download_boundaries_ukraine_oblasts.py first")
        return 1
    g = gpd.read_file(RAW_GEO)
    if sorted(g["shapeISO"]) != sorted(UKRSTAT_NAMES):
        raise ValueError(f"unexpected units: {sorted(g['shapeISO'])}")
    g["geometry"] = clip_to_land(g.geometry.values)
    g["geometry"] = shapely.set_precision(g.geometry.values, GRID)
    if not shapely.coverage_is_valid(g.geometry.values):
        raise ValueError("the first-level units are not a valid coverage after snapping")

    features, catalog = [], []
    for row in g.sort_values("shapeISO").itertuples():
        rid, name, name_en = row.shapeISO, UKRSTAT_NAMES[row.shapeISO], row.shapeName
        features.append({
            "type": "Feature",
            "geometry": mapping(row.geometry),
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": "UA"},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, name_en, "UA"))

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
