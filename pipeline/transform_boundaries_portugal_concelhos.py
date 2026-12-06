"""Derived boundaries: Portugal's 308 municipalities (concelhos), dissolved from the official GISCO LAU 2024 civil
parishes (freguesias). QUESTIONS.md Q105.1 (answered 2026-12-06: yes).

Portugal's LAU 2024 units are the civil parishes, whose code is the 6-digit DICOFRE of the official administrative
map (CAOP): district (2) + municipality (2) + parish (2). INE publishes some figures only by municipality, with the
7-digit place code NUTS 3 (3) + DICO (4). Each municipality unit is the union of the LAU 2024 parishes whose first four
digits are its DICO (the outer boundary is official; only the internal lines between parishes disappear; nothing is
split). Checked: the 308 DICO of INE's municipal rows are exactly the 308 four-digit prefixes of the 3,092 parishes.

region_id: `PT_<DICO>` (4 digits; the parishes are `PT_<DICOFRE>`, 6 digits, so the ids never collide); level =
municipality; boundary_version PTCON2024; name = INE's place name of the municipality (`geodsg`, Portuguese, as
published); name_en empty. `derived` = True, `components` = the region_ids of its parishes, which the web uses to
draw either the municipality or its parishes, whichever has figures in the current mode (web/src/unified.ts).

Reads   data/boundaries/LAU2024.geojson, data/raw/portugal/ine_foreign_residents/0013219.PT.json (names)
Writes  data/boundaries/PTCON2024.geojson, data/boundaries/PTCON2024.regions.csv

Usage: python transform_boundaries_portugal_concelhos.py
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

BOUNDARY_VERSION = "PTCON2024"
LEVEL = "municipality"
LAU_GEOJSON = schema.BOUNDARIES_DIR / "LAU2024.geojson"
NAMES = schema.RAW_DIR / "portugal" / "ine_foreign_residents" / "0013219.PT.json"
N_MUNICIPALITIES = 308
GRID = 1e-5


def municipality_names(path: Path = NAMES) -> dict[str, str]:
    """{DICO: INE place name} from the municipal rows (7-digit geocod) of an INE indicator."""
    j = json.loads(path.read_text(encoding="utf-8"))[0]
    (year,) = j["Dados"].keys()
    out = {r["geocod"][3:]: r["geodsg"].strip() for r in j["Dados"][year] if len(r["geocod"]) == 7}
    if len(out) != N_MUNICIPALITIES:
        raise ValueError(f"{len(out)} municipalities in {path.name}, expected {N_MUNICIPALITIES}")
    return out


def main() -> int:
    if not NAMES.is_file():
        print(f"Missing {NAMES}; run pipeline/download_ine_portugal_foreign_residents.py first")
        return 1
    names = municipality_names()
    lau = gpd.read_file(LAU_GEOJSON, where="region_id LIKE 'PT_%'").set_index("region_id")
    lau["geometry"] = shapely.set_precision(lau.geometry.values, GRID)
    lau["dico"] = [r[3:7] for r in lau.index]
    if set(lau["dico"]) != set(names):
        raise ValueError(f"parish prefixes and INE municipalities differ: {sorted(set(lau['dico']) ^ set(names))}")
    features, catalog = [], []
    for dico in sorted(names):
        part = lau[lau["dico"] == dico]
        geom = shapely.set_precision(part.geometry.union_all(), GRID)
        rid = f"PT_{dico}"
        features.append({"type": "Feature", "geometry": mapping(geom),
                         "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                                        "name": names[dico], "name_en": "", "country": "PT", "derived": True,
                                        "components": sorted(part.index)}})
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, names[dico], "", "PT"))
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
