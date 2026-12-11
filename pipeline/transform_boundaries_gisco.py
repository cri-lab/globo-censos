r"""GISCO NUTS boundaries (raw) -> geometry + region catalog (data/boundaries/).

Usage:  .venv\Scripts\python.exe pipeline/transform_boundaries_gisco.py [2024|2021]

Reads:  the file written by download_boundaries_gisco.py for that year
Writes:
  data/boundaries/NUTS<year>.geojson        (region_id, level, name -> for build_tiles.py)
  data/boundaries/NUTS<year>.regions.csv    (boundary_version, level, region_id -> for validate.py)

Both versions are 1:1M; coordinates are rounded to 5 decimals (~1 m) to keep the files
manageable. The geometries are not versioned (regenerate with the two scripts); the catalogs are.

English names (`name_en`): sub-national regions use the Wikidata labels by NUTS code
(pipeline/download_wikidata_nuts.py; best-rank codes first, then codes of any non-deprecated statement held by a
single item); country-level (NUTS0) rows use the EU short country names of the
EU Vocabularies authority table / Interinstitutional Style Guide (pipeline/download_euvoc_countries.py,
pipeline/country_names.py), e.g. "Czechia", "Bosnia and Herzegovina", "Kosovo".
A region whose official name is not in the Latin alphabet and that has no Wikidata label (the Greek NUTS 3
regions, Cyprus at NUTS 3) takes the English name of its parent when it has the same official name (CY000 ->
CY00 -> "Cyprus"), else GISCO's own Latin-script name (`NAME_LATN`, e.g. "Thessaloniki"): the map is published in
English and shows no Greek or Cyrillic region names.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOUNDARIES_DIR = ROOT / "data" / "boundaries"
LEVEL_BY_CODE = {0: "NUTS0", 1: "NUTS1", 2: "NUTS2", 3: "NUTS3"}


LABELS_PATH = ROOT / "data" / "raw" / "wikidata" / "nuts_labels" / "nuts_labels_en.json"
ALLRANKS_PATH = LABELS_PATH.with_name("nuts_labels_en_allranks.csv")


def load_english_labels() -> dict[str, str]:
    """{NUTS code: English label} from the Wikidata download (empty if missing)."""
    if not LABELS_PATH.is_file():
        print(f"Warning: {LABELS_PATH} missing; name_en left empty")
        return {}
    labels: dict[str, str] = {}
    for b in json.loads(LABELS_PATH.read_text(encoding="utf-8"))["results"]["bindings"]:
        labels.setdefault(b["code"]["value"], b["label"]["value"])
    # Codes Wikidata keeps only at normal rank (a newer code preferred beside them: Brittany FRH0, Canary Islands
    # ES70), from the all-ranks file, when a single item carries the code (two items, e.g. the city and the state of
    # Vienna on AT130, leave it out: there is no telling which one the region is).
    if ALLRANKS_PATH.is_file():
        with ALLRANKS_PATH.open(encoding="utf-8") as fh:
            by_code: dict[str, dict[str, str]] = {}
            for r in csv.DictReader(fh):
                by_code.setdefault(r["code"], {})[r["item"]] = r["label"]
        for code, items in by_code.items():
            if code not in labels and len(items) == 1:
                labels[code] = next(iter(items.values()))
    return labels


NON_LATIN = re.compile(r"[\u0370-\u03FF\u0400-\u052F\u0530-\u058F\u10A0-\u10FF]")


def latin_fallback(region_id: str, name: str, latin: str, official: dict[str, str], english: dict[str, str]) -> str:
    """English name of a region with a non-Latin official name and no label of its own (see the docstring)."""
    parent = region_id[:-1]
    while len(parent) >= 2:
        if official.get(parent, "").strip() == name.strip() and english.get(parent):
            return english[parent]
        parent = parent[:-1]
    return " ".join((latin or "").split())


def _round(coords, nd: int):
    if isinstance(coords[0], (int, float)):
        return [round(c, nd) for c in coords]
    return [_round(c, nd) for c in coords]


def _snap(geometry: dict, nd: int) -> dict:
    """Snap to a 10**-nd grid keeping the polygon valid (plain rounding can collapse small rings
    into invalid ones, which breaks the coverage simplification of pipeline/simplify.py)."""
    import shapely
    from shapely.geometry import mapping, shape

    g = shapely.set_precision(shape(geometry), 10 ** -nd)
    m = mapping(g)
    return {"type": m["type"], "coordinates": _round(m["coordinates"], nd)}


def main(argv: list[str]) -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from country_names import load_country_names
    from download_boundaries_gisco import VERSIONS, raw_path

    year = argv[0] if argv else "2024"
    if year not in VERSIONS:
        print(__doc__)
        return 2
    RAW_PATH = raw_path(year)
    BOUNDARY_VERSION = f"NUTS{year}"
    digits = 5
    if not RAW_PATH.is_file():
        print(f"Missing {RAW_PATH}; run pipeline/download_boundaries_gisco.py {year} first")
        return 1

    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    labels = load_english_labels()
    country_names = load_country_names()
    official = {f["properties"]["NUTS_ID"]: f["properties"].get("NUTS_NAME") or f["properties"].get("NAME_LATN") or ""
                for f in raw["features"]}
    english = dict(labels)
    english.update({k: v for k, v in country_names.items() if k in official})
    out_features = []
    catalog_rows = []
    for f in raw["features"]:
        p = f["properties"]
        level = LEVEL_BY_CODE.get(p["LEVL_CODE"])
        if level is None:
            continue
        region_id = p["NUTS_ID"]
        name = p.get("NUTS_NAME") or p.get("NAME_LATN")
        en = labels.get(region_id, "")
        if level == "NUTS0" and region_id in country_names:
            en = country_names[region_id]  # EU short country name overrides Wikidata at country level
        if not en and NON_LATIN.search(name or ""):
            en = latin_fallback(region_id, name, p.get("NAME_LATN"), official, english)
        name_en = en if en and en != name else ""  # only when it differs from the official name
        out_features.append({
            "type": "Feature",
            "geometry": _snap(f["geometry"], digits),
            "properties": {
                "region_id": region_id,
                "level": level,
                "boundary_version": BOUNDARY_VERSION,
                "name": name,
                "name_en": name_en,
                "country": p.get("CNTR_CODE"),
            },
        })
        catalog_rows.append((BOUNDARY_VERSION, level, region_id, name, name_en))

    BOUNDARIES_DIR.mkdir(parents=True, exist_ok=True)
    geo_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": out_features}, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Saved: {geo_path} ({len(out_features)} features)")

    csv_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en"])
        w.writerows(catalog_rows)
    print(f"Saved: {csv_path} ({len(catalog_rows)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
