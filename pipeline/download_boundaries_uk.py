"""Download UK boundaries from the ONS Open Geography Portal (QUESTIONS.md Q25 = A).

- Local Authority Districts (May 2023) Boundaries UK BGC (V2): the 361 local authorities of the April 2023
  code set (LAD23CD: 318 in England and Wales, 32 Scottish council areas, 11 Northern Ireland LGDs). ONS
  publishes no separate "April 2023" boundary product; the May 2023 release carries the LAD23 codes used by
  the Census 2021 tables "local authorities as of April 2023" on Nomis (checked one-to-one in the transform).
- International Territorial Level 1 (January 2021) Boundaries UK BGC: 12 regions/nations (ITL121CD).
- Countries (December 2023) Boundaries UK BGC: the 4 nations England, Wales, Scotland, Northern Ireland
  (CTRY23CD = E92000001, W92000004, S92000003, N92000002), level "nation" (default "Countries" view, QUESTIONS.md Q122).
- Local Authority District (April 2023) to LAU1 to ITL3 to ITL2 to ITL1 (January 2021) Lookup in the UK.
- Counties and Unitary Authorities (December 2023) Boundaries UK BGC and the Local Authority District to County
  (December 2023) Lookup in England: the 21 two-tier counties of the DfE school census (QUESTIONS.md Q85 = A).

All via the ArcGIS REST query endpoint (GeoJSON, EPSG:4326; BGC = generalised 20 m, clipped to the coastline).
Saves to data/raw/uk/ons_geography/ with a SOURCE.md (SHA-256 of each file). Licence: Open Government
Licence v3.0; contains OS data © Crown copyright and database right.

Usage: python download_boundaries_uk.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services"
OUT_DIR = schema.RAW_DIR / "uk" / "ons_geography"
HEADERS = {"User-Agent": "census-globe-pipeline"}
PAGE = 1000

# file name -> (service, title, expected count, order field, geometry?)
LAYERS = {
    "LAD_MAY_2023_UK_BGC.geojson": ("Local_Authority_Districts_May_2023_UK_BGC_V2",
                                    "Local Authority Districts (May 2023) Boundaries UK BGC (V2)",
                                    361, "LAD23CD", True),
    "ITL1_JAN_2021_UK_BGC.geojson": ("International_Territorial_Level_1_January_2021_UK_BGC_2022",
                                     "International Territorial Level 1 (January 2021) Boundaries UK BGC",
                                     12, "ITL121CD", True),
    "CTRY_DEC_2023_UK_BGC.geojson": ("Countries_December_2023_Boundaries_UK_BGC",
                                     "Countries (December 2023) Boundaries UK BGC",
                                     4, "CTRY23CD", True),
    # Upper-tier local authorities (QUESTIONS.md Q85 = A): the 21 two-tier counties (E10) of the DfE school census
    # are drawn from this layer (transform_boundaries_uk_counties.py); its unitary authorities are the LADs.
    "CTYUA_DEC_2023_UK_BGC.geojson": ("Counties_and_Unitary_Authorities_December_2023_Boundaries_UK_BGC",
                                      "Counties and Unitary Authorities (December 2023) Boundaries UK BGC",
                                      218, "CTYUA23CD", True),
    "LAD23_CTY23_EN_LU.json": ("LAD23_CTY23_EN_LU",
                               "Local Authority District to County (December 2023) Lookup in England",
                               None, "LAD23CD", False),
    "LAD23_LAU121_ITL321_ITL221_ITL121_UK_LU.json": (
        "LAD23_LAU121_ITL321_ITL221_ITL121_UK_LU",
        "Local Authority District (April 2023) to LAU1 to ITL3 to ITL2 to ITL1 (January 2021) Lookup in the UK",
        None, "LAD23CD,LAU121CD", False),
}

SOURCE_MD = """# UK boundaries — ONS Open Geography Portal

- **Publisher**: Office for National Statistics, Open Geography Portal (https://geoportal.statistics.gov.uk/),
  ArcGIS REST feature services of the ONSGeography_data account.
- **Layers**:
{layers}
- **Download date**: {date}
- **Licence**: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
  Attribution: "Source: Office for National Statistics licensed under the Open Government Licence v.3.0.
  Contains OS data © Crown copyright and database right {year}." (Northern Ireland LGD geometry: also
  © Crown copyright, LPS/OSNI, reproduced by ONS under the same terms.)
- **Why "May 2023"**: QUESTIONS.md Q25 (answered 2026-11-20) chose the local authorities as of April 2023
  (the geography of the Census 2021 tables on Nomis). ONS publishes no "April 2023" boundary file; the May 2023
  release has the same LAD23 code set (checked against the Nomis codes by the transform).
- **Format**: GeoJSON (EPSG:4326) from `query?where=1=1&outFields=*&outSR=4326&f=geojson`, paged by
  `resultOffset`; the lookup is the same query without geometry (JSON attributes).
- **Files** (not versioned, ~32 MB; regenerate with `pipeline/download_boundaries_uk.py`):
{files}
- **Transform**: `pipeline/transform_boundaries_uk.py` -> `data/boundaries/UKLAD2023.*`, `data/boundaries/UKITL2021.*`,
  `data/boundaries/UKCTRY2023.*`; `pipeline/transform_boundaries_uk_counties.py` -> `data/boundaries/UKCTY2023.*`
  (the 21 two-tier counties, QUESTIONS.md Q85).
"""


def fetch(service: str, order: str, geometry: bool) -> dict:
    """All features of layer 0 of a feature service, paged."""
    url = f"{BASE}/{service}/FeatureServer/0/query"
    feats, offset, first = [], 0, None
    while True:
        params = {"where": "1=1", "outFields": "*", "orderByFields": order, "resultOffset": offset,
                  "resultRecordCount": PAGE}
        if geometry:
            params.update(outSR=4326, f="geojson")
        else:
            params.update(returnGeometry="false", f="json")
        r = requests.get(url, params=params, headers=HEADERS, timeout=300)
        r.raise_for_status()
        js = r.json()
        if "error" in js:
            raise ValueError(f"{service}: {js['error']}")
        page = js["features"]
        first = first or js
        feats += page
        if len(page) < PAGE and not js.get("exceededTransferLimit") and not js.get("properties", {}).get(
                "exceededTransferLimit"):
            break
        offset += len(page)
    if geometry:
        return {"type": "FeatureCollection", "features": feats}
    return {"fields": [f["name"] for f in first.get("fields", [])],
            "features": [f["attributes"] for f in feats]}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    layers, files = [], []
    for name, (service, title, expected, order, geometry) in LAYERS.items():
        data = fetch(service, order, geometry)
        n = len(data["features"])
        if expected is not None and n != expected:
            raise ValueError(f"{service}: expected {expected} features, got {n}")
        content = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        (OUT_DIR / name).write_bytes(content)
        sha = hashlib.sha256(content).hexdigest()
        layers.append(f"  - {title}: {BASE}/{service}/FeatureServer/0 ({n} records)")
        files.append(f"  - `{name}` ({len(content)} bytes, SHA-256 {sha})")
        print(name, n, "records", len(content), "bytes")
    today = dt.date.today()
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(layers="\n".join(layers), files="\n".join(files), date=today.isoformat(),
                         year=today.year), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
