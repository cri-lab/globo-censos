"""GISCO LAU 2024 (raw) + Eurostat LAU->NUTS table -> geometry, region catalog and correspondence.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_gisco_lau.py

Reads:
  data/raw/europa/gisco_lau/LAU_RG_01M_2024_4326.geojson
  data/raw/europa/eurostat_lau_nuts/EU-27-LAU-2024-NUTS-2024.xlsx
Writes:
  data/boundaries/LAU2024.geojson          (region_id, level, name, name_en, country, nuts3;
                                            ~100 MB -> NOT versioned, regenerate with this script)
  data/boundaries/LAU2024.regions.csv      (catalog for validate.py; versioned)
  data/boundaries/LAU2024.nuts2024.csv     (official LAU -> NUTS3 2024 correspondence; versioned)

region_id is GISCO_ID = "<country>_<national LAU code>" (unique across Europe), which is also
Eurostat's "EU LAU CODE". name is the national name as published by GISCO; name_en is the English
exonym from the Wikidata labels where one matches (pipeline/lau_exonyms.py: "Rome" for Roma, "Cologne"
for "Köln, Stadt"; data/raw/wikidata/lau_labels/, CC0), else, for names in a non-Latin script (Cyrillic,
Greek), Eurostat's published Latin name ("LAU NAME LATIN"), so the English UI can show a readable name.
Countries in the geometry but not in Eurostat's table (AL, RS, IS) get an empty nuts3.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lau_exonyms import exonyms  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
YEAR = 2024
RAW_GEO = ROOT / "data" / "raw" / "europa" / "gisco_lau" / f"LAU_RG_01M_{YEAR}_4326.geojson"
RAW_CORR = ROOT / "data" / "raw" / "europa" / "eurostat_lau_nuts" / f"EU-27-LAU-{YEAR}-NUTS-{YEAR}.xlsx"
BOUNDARIES_DIR = ROOT / "data" / "boundaries"
BOUNDARY_VERSION = f"LAU{YEAR}"
NUTS_VERSION = f"NUTS{YEAR}"
LEVEL = "LAU"
COORD_DECIMALS = 5  # ~1 m; the 1:1M source is far coarser

NON_LATIN = re.compile(r"[Ͱ-ϿЀ-ӿ]")  # Greek, Cyrillic
NUTS3_RE = re.compile(r"^[A-Z]{2}[0-9A-Z]{3}$")


def round_coords(obj, nd: int = COORD_DECIMALS):
    if isinstance(obj, float):
        return round(obj, nd)
    if isinstance(obj, list):
        return [round_coords(x, nd) for x in obj]
    return obj


def eu_lau_code(country: str, lau_code, eu_code) -> str | None:
    """Eurostat's 'EU LAU CODE'; rebuilt from the national code when the cell is a formula."""
    if isinstance(eu_code, str) and eu_code and not eu_code.startswith("="):
        return eu_code.strip()
    if lau_code is None:
        return None
    return f"{country}_{str(lau_code).strip()}"


def read_correspondence(path: Path) -> dict[str, dict]:
    """{EU LAU CODE: {"nuts3", "name_latin"}} from every country sheet."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=False)
    out: dict[str, dict] = {}
    for ws in wb.worksheets:
        if not re.fullmatch(r"[A-Z]{2}", ws.title):
            continue
        rows = ws.iter_rows(values_only=True)
        header = [str(h).strip().upper() if h is not None else "" for h in next(rows)]
        i_nuts = next(i for i, h in enumerate(header) if h.startswith("NUTS"))
        i_lau, i_eu = header.index("LAU CODE"), header.index("EU LAU CODE")
        i_latin = header.index("LAU NAME LATIN")
        for r in rows:
            nuts3 = r[i_nuts]
            if not isinstance(nuts3, str) or not NUTS3_RE.match(nuts3.strip()):
                continue
            code = eu_lau_code(ws.title, r[i_lau], r[i_eu])
            if code is None:
                continue
            latin = r[i_latin].strip() if isinstance(r[i_latin], str) else ""
            out[code] = {"nuts3": nuts3.strip(), "name_latin": latin}
    return out


def main() -> int:
    for p in (RAW_GEO, RAW_CORR):
        if not p.is_file():
            print(f"Missing {p}; run pipeline/download_boundaries_gisco_lau.py first")
            return 1

    corr = read_correspondence(RAW_CORR)
    print(f"Correspondence rows: {len(corr)}")
    nuts_catalog = ROOT / "data" / "boundaries" / f"{NUTS_VERSION}.regions.csv"
    nuts3_ids = set()
    if nuts_catalog.is_file():
        with nuts_catalog.open(encoding="utf-8") as fh:
            nuts3_ids = {r["region_id"] for r in csv.DictReader(fh) if r["level"] == "NUTS3"}

    raw = json.loads(RAW_GEO.read_text(encoding="utf-8"))
    features, catalog, corr_rows = [], [], []
    unmatched: dict[str, int] = {}
    unknown_nuts = set()
    for f in raw["features"]:
        p = f["properties"]
        rid, country, name = p["GISCO_ID"], p["CNTR_CODE"], (p.get("LAU_NAME") or "").strip()
        c = corr.get(rid)
        nuts3 = c["nuts3"] if c else ""
        if not c:
            unmatched[country] = unmatched.get(country, 0) + 1
        elif nuts3_ids and nuts3 not in nuts3_ids:
            unknown_nuts.add(nuts3)
        name_en = ""
        if c and NON_LATIN.search(name) and c["name_latin"] and c["name_latin"] != name:
            name_en = c["name_latin"]
        features.append({
            "type": "Feature",
            "geometry": {"type": f["geometry"]["type"],
                         "coordinates": round_coords(f["geometry"]["coordinates"])},
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": country, "nuts3": nuts3},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, name_en, country))
        if nuts3:
            corr_rows.append((rid, nuts3, NUTS_VERSION))

    english = exonyms(features)
    print(f"English exonyms from Wikidata: {len(english)}")
    for f in features:
        en = english.get(f["properties"]["region_id"])
        if en:
            f["properties"]["name_en"] = en
    catalog = [(v, lv, rid, name, english.get(rid) or name_en, cc) for v, lv, rid, name, name_en, cc in catalog]

    BOUNDARIES_DIR.mkdir(parents=True, exist_ok=True)
    geo_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} ({len(features)} features, {geo_path.stat().st_size / 1e6:.0f} MB)")

    cat_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerows(sorted(catalog, key=lambda r: r[2]))
    print(f"Saved: {cat_path} ({len(catalog)} rows)")

    corr_path = BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.nuts2024.csv"
    with corr_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["lau_id", "nuts3", "nuts_version"])
        w.writerows(sorted(corr_rows))
    print(f"Saved: {corr_path} ({len(corr_rows)} rows)")

    if unmatched:
        print(f"LAU without NUTS3 in Eurostat's table, by country: {dict(sorted(unmatched.items()))}")
    if unknown_nuts:
        print(f"WARNING: NUTS3 codes not in {NUTS_VERSION}: {sorted(unknown_nuts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
