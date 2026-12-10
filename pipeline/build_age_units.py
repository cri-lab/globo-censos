r"""Country units of the data-age marks: which country-level features make up each country.

Reads   web/public/dev/<file>.geojson of the country-level files (pipeline/build_dev_geojson.py)
Writes  web/public/dev/age_units.json

The map outlines every country whose figures in the current map mode are old, in the age colour (user request
2026-12-10: old data visible without hovering; the year badges were dropped after review the same day). The web
works out the ages at run time from the figures it draws; this file only says which features to outline:
  - one unit per country, keyed as web/src/agemarks.ts `unitKey` keys the drawn regions: "us", "canada", one key per
    UK nation ("uk:E", "uk:S", "uk:W", "uk:N", first letter of the ONS code), and the country code elsewhere in
    Europe;
  - `members`: [file stem, feature index] of the country-level features that are outlined (feature index = tile
    feature id, build_dev_tiles.py). European countries use their NUTS 0 feature whose code is the country code
    (not the separate units of Bender, Transnistria, Abkhazia or South Ossetia); countries without one (Guernsey,
    Gibraltar, the Isle of Man, Jersey, Monaco) use their features of the first-level file.
No figure of any map mode is in the file.

Usage:
  .venv\Scripts\python.exe pipeline/build_age_units.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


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


def main() -> int:
    rows = []
    for key, members in sorted(units().items()):
        rows.append({"key": key, "members": [[stem, i] for stem, i, _ in members]})
    OUT.write_text(json.dumps({"v": 1, "units": rows}, separators=(",", ":")), encoding="utf-8")
    print(f"{OUT.name}: {len(rows)} units")
    return 0


if __name__ == "__main__":
    sys.exit(main())
