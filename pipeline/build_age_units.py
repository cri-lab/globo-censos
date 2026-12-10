r"""Country units of the data-age marks: which country-level features make up each country, and where its badge goes.

Reads   web/public/dev/<file>.geojson of the country-level files (pipeline/build_dev_geojson.py)
Writes  web/public/dev/age_units.json

The map outlines every country whose figures in the current map mode are old, in the age colour, and puts a small
badge with their year inside it (user request 2026-12-10: old data visible without hovering). The web works out the
ages at run time from the figures it draws; this file only gives it geometry:
  - one unit per country, keyed as web/src/agemarks.ts `unitKey` keys the drawn regions: "us", "canada", one key per
    UK nation ("uk:E", "uk:S", "uk:W", "uk:N", first letter of the ONS code), and the country code elsewhere in
    Europe;
  - `members`: [file stem, feature index] of the country-level features that are outlined (feature index = tile
    feature id, build_dev_tiles.py). European countries use their NUTS 0 feature whose code is the country code
    (not the separate units of Bender, Transnistria, Abkhazia or South Ossetia); countries without one (Guernsey,
    Gibraltar, the Isle of Man, Jersey, Monaco) use their features of the first-level file;
  - `point`: [lon, lat] of the badge, the pole of inaccessibility (polylabel) of the largest polygon of the unit, so
    it lies well inside the mainland (not on Corsica or in French Guiana for France).
No figure of any map mode is in the file.

Usage:
  .venv\Scripts\python.exe pipeline/build_age_units.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import shape
from shapely.ops import polylabel

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "web" / "public" / "dev"
OUT = DEV / "age_units.json"
# Country-level files the units come from (build_dev_tiles.py rebuilds the units when one of them is rebuilt).
SOURCES = {"us_nation", "canada_country", "uk_nation", "europe_NUTS0", "europe_ADM1"}


def load(stem: str) -> list[dict]:
    return json.loads((DEV / f"{stem}.geojson").read_text(encoding="utf-8"))["features"]


def units() -> dict[str, list[tuple[str, int, dict]]]:
    """unit key -> [(file stem, feature index, geometry)]."""
    out: dict[str, list[tuple[str, int, dict]]] = {}

    def add(key: str, stem: str, i: int, f: dict) -> None:
        if f.get("geometry"):
            out.setdefault(key, []).append((stem, i, f["geometry"]))

    for i, f in enumerate(load("us_nation")):
        add("us", "us_nation", i, f)
    for i, f in enumerate(load("canada_country")):
        add("canada", "canada_country", i, f)
    for i, f in enumerate(load("uk_nation")):
        add(f"uk:{str(f['properties']['region_id'])[:1]}", "uk_nation", i, f)
    main: set[str] = set()
    for i, f in enumerate(load("europe_NUTS0")):
        p = f["properties"]
        if p.get("region_id") and p.get("region_id") == p.get("country"):
            main.add(p["country"])
            add(p["country"], "europe_NUTS0", i, f)
    for i, f in enumerate(load("europe_ADM1")):
        c = f["properties"].get("country")
        if c and c not in main:
            add(c, "europe_ADM1", i, f)
    return out


def badge_point(geoms: list[dict]) -> list[float]:
    # Largest single polygon of the unit (the members overlap only where a country has two NUTS versions), then
    # simplified to ~1 km: the badge needs no detail, and repairing or merging Canada's islands took minutes.
    parts = [p for g in geoms for p in getattr(shape(g), "geoms", [shape(g)])]
    big = max(parts, key=lambda p: p.area).simplify(0.01).buffer(0)
    big = max(getattr(big, "geoms", [big]), key=lambda p: p.area)
    # Tolerance about 1 % of the polygon's size: precise enough for a badge, fast on Russia or the United States.
    minx, miny, maxx, maxy = big.bounds
    pt = polylabel(big, tolerance=max(maxx - minx, maxy - miny) / 100)
    return [round(pt.x, 3), round(pt.y, 3)]


def main() -> int:
    rows = []
    for key, members in sorted(units().items()):
        rows.append({"key": key, "members": [[stem, i] for stem, i, _ in members],
                     "point": badge_point([g for _, _, g in members])})
    OUT.write_text(json.dumps({"v": 1, "units": rows}, separators=(",", ":")), encoding="utf-8")
    print(f"{OUT.name}: {len(rows)} units")
    return 0


if __name__ == "__main__":
    sys.exit(main())
