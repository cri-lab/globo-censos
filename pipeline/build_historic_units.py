r"""Derived boundaries for figures published on units that no longer match today's NUTS 2024 regions.

User decision 2026-12-10 ("either it covers the whole country or nothing", hybrid option): where a region was really
redrawn since the figure's reference date (Mazowieckie split into PL91/PL92 in 2018, Portugal's NUTS 2 of 2002-2023,
the Sardinian provinces before 2016...), the published figure is drawn over the territory it covered, rebuilt from
today's official polygons; nothing is split or estimated. Small changes (a few municipalities moved, < 1 % of the
people) are not handled here: those figures go on today's region with a territory note (config/territory_notes/).

Each country lists its units in config/historic_units/<cc>.yaml:

    version: PLHIST               # boundary version of the derived file (data rows use it)
    country: PL
    definition: >-                # where the membership comes from (official source, cited)
      ...
    units:
      - id: PL-HIST-14            # region_id used by the data rows
        level: NUTS2              # NUTS level the unit is drawn with (NUTS2 or NUTS3)
        name: Mazowieckie         # official name as published
        nuts2024: [PL91, PL92]    # union of NUTS 2024 regions (any level), or
        # lau2024: [PT_1001, ...] # union of LAU 2024 units (list written by a script from an official file), or
        # lau2024_csv: data/boundaries/sources/x.csv   (columns unit_id, lau_id: one row per LAU unit)

The outer boundary of each unit is official (GISCO NUTS 2024 / LAU 2024); only internal lines disappear. Every unit
lists as `components` the NUTS 2024 regions of its level that it overlaps (more than 2 % of their area, GISCO NUTS and LAU
outlines differing by slivers, or the region holding most of the unit): the web draws
the unit instead of them while it has the figures, and hides it as soon as they have figures as new as its own
(web/src/unified.ts). Features are marked `derived` and `historic`.

Writes data/boundaries/<version>.geojson and <version>.regions.csv.

Usage:  .venv\Scripts\python.exe pipeline/build_historic_units.py [cc ...]   (default: every config file)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config" / "historic_units"
NUTS_GEOJSON = schema.BOUNDARIES_DIR / "NUTS2024.geojson"
LAU_GEOJSON = schema.BOUNDARIES_DIR / "LAU2024.geojson"
COORD_DECIMALS = 5
MIN_OVERLAP = 0.02    # share of a NUTS region's area covered by a unit for it to count as one of its components
MIN_UNIT_SHARE = 0.5  # ... or share of the unit's own area lying in that region (a small old town inside a large Kreis)
EQUAL_AREA = 3035     # ETRS89-LAEA, for areas


def round_coords(obj, nd: int = COORD_DECIMALS):
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), nd) for x in obj]
        return [round_coords(o, nd) for o in obj]
    return obj


def load_config(cc: str) -> dict:
    return yaml.safe_load((CONFIG_DIR / f"{cc.lower()}.yaml").read_text(encoding="utf-8"))


def _lau_members(unit: dict) -> list[str] | None:
    if "lau2024" in unit:
        return [str(x) for x in unit["lau2024"]]
    if "lau2024_csv" in unit:
        df = pd.read_csv(ROOT / unit["lau2024_csv"], dtype=str)
        return sorted(df.loc[df["unit_id"] == unit["id"], "lau_id"])
    return None


def nuts_english_names(path: Path = schema.BOUNDARIES_DIR / "NUTS2024.regions.csv") -> dict[str, tuple[str, str, str]]:
    """region_id -> (level, official name, English name) of the NUTS 2024 catalogue (name_en from Wikidata)."""
    if not path.is_file():
        return {}
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {r.region_id: (r.level, r.name, r.name_en) for r in df.itertuples()}


def inherited_name_en(unit: dict, catalog: dict[str, tuple[str, str, str]]) -> str:
    """English name of the NUTS 2024 region a unit is exactly, under the same official name (Bayern = DE2 = Bavaria).

    A unit defined as `nuts2024: [DE21, ..., DE27]` covers exactly the region DE2 when its members are all the regions
    of its level whose code starts with "DE2" (or the members are that one region); the English name is only taken
    when the official names match too, so no exonym is ever made up for a unit with its own name."""
    members = sorted(str(x) for x in unit.get("nuts2024") or [])
    if not members:
        return ""
    for rid, (_level, name, name_en) in catalog.items():
        if not name_en or name.strip() != str(unit["name"]).strip():
            continue
        children = sorted(k for k, (lv, _, _) in catalog.items() if lv == unit["level"] and k.startswith(rid) and k != rid)
        if members == [rid] or members == children:
            return name_en[:1].upper() + name_en[1:]  # Wikidata labels may start in lower case
    return ""


def build(cfg: dict, nuts: gpd.GeoDataFrame, lau: gpd.GeoDataFrame | None) -> tuple[dict, pd.DataFrame]:
    english = nuts_english_names()
    version, country = cfg["version"], cfg["country"]
    if not version.endswith("HIST"):
        raise ValueError(f"{version}: historic versions end in HIST (build_dev_geojson finds them by name)")
    own = nuts[nuts["region_id"].str.startswith(country)]
    features, catalog = [], []
    for unit in cfg["units"]:
        level = unit["level"]
        if level not in ("NUTS2", "NUTS3"):
            raise ValueError(f"{unit['id']}: level must be NUTS2 or NUTS3")
        if "nuts2024" in unit:
            members = [str(x) for x in unit["nuts2024"]]
            parts = own[own["region_id"].isin(members)]
            found = set(parts["region_id"])
        else:
            members = _lau_members(unit)
            if not members:
                raise ValueError(f"{unit['id']}: no nuts2024 / lau2024 / lau2024_csv members")
            if lau is None:
                raise ValueError("LAU 2024 geometry needed")
            parts = lau[lau["region_id"].isin(members)]
            found = set(parts["region_id"])
        if found != set(members):
            raise ValueError(f"{unit['id']}: members not in the geometry: {sorted(set(members) - found)[:10]}")
        union = parts.geometry.union_all()
        area_parts = parts.to_crs(EQUAL_AREA).area.sum()
        area_union = gpd.GeoSeries([union], crs=parts.crs).to_crs(EQUAL_AREA).area.iloc[0]
        if abs(area_union - area_parts) / area_parts > 0.002:
            raise ValueError(f"{unit['id']}: members overlap (dissolved area {area_union:.0f} vs {area_parts:.0f})")
        same_level = own[own["level"] == level].to_crs(EQUAL_AREA)
        u = gpd.GeoSeries([union], crs=parts.crs).to_crs(EQUAL_AREA).iloc[0]
        comps = []
        for r in same_level.itertuples():
            if not r.geometry.intersects(u):
                continue
            shared = r.geometry.intersection(u).area
            if shared / r.geometry.area > MIN_OVERLAP or shared / u.area > MIN_UNIT_SHARE:
                comps.append(r.region_id)
        comps.sort()
        if not comps:
            raise ValueError(f"{unit['id']}: overlaps no NUTS 2024 {level} region")
        name_en = unit.get("name_en") or inherited_name_en(unit, english)
        props = dict(region_id=unit["id"], level=level, boundary_version=version, name=unit["name"],
                     name_en=name_en, country=country, derived=True, historic=True, components=comps)
        geom = json.loads(gpd.GeoSeries([union], crs=parts.crs).to_json())["features"][0]["geometry"]
        geom["coordinates"] = round_coords(geom["coordinates"])
        features.append({"type": "Feature", "geometry": geom, "properties": props})
        catalog.append(dict(boundary_version=version, level=level, region_id=unit["id"], name=unit["name"],
                            name_en=name_en, country=country))
    ids = [c["region_id"] for c in catalog]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{version}: duplicate unit ids")
    return {"type": "FeatureCollection", "features": features}, pd.DataFrame(catalog)


def main(argv: list[str]) -> int:
    ccs = argv or sorted(p.stem for p in CONFIG_DIR.glob("*.yaml"))
    configs = [load_config(cc) for cc in ccs]
    nuts = gpd.read_file(NUTS_GEOJSON)
    needs_lau = any("nuts2024" not in u for c in configs for u in c["units"])
    lau = gpd.read_file(LAU_GEOJSON) if needs_lau else None
    for cfg in configs:
        fc, catalog = build(cfg, nuts, lau)
        out = schema.BOUNDARIES_DIR / f"{cfg['version']}.geojson"
        out.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        catalog.to_csv(schema.BOUNDARIES_DIR / f"{cfg['version']}.regions.csv", index=False)
        print(out, f"{len(catalog)} units")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
