"""Federal subjects of European Russia (geoBoundaries RUS ADM1) -> geometry and region catalog.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_boundaries_russia_subjects.py

Reads   data/raw/russia/geoboundaries_adm1/geoBoundaries-RUS-ADM1.geojson      (83 subjects, OSM via geoBoundaries)
        data/raw/russia/geoboundaries_adm1/ne_10m_geography_regions_polys.zip  (Natural Earth, "URAL MOUNTAINS")
Writes  data/boundaries/RUSUBJ2017.geojson       (region_id, level, boundary_version, name, name_en, country)
        data/boundaries/RUSUBJ2017.regions.csv   (catalog for validate.py)
        data/boundaries/RUADM2017.geojson + .regions.csv   (country level, see below)

Which subjects (CLAUDE.md: Russia up to the Urals, including whole the federal subjects that touch the Urals,
never splitting a region):
  1. every subject of the Central, Northwestern, Southern, North Caucasian and Volga federal districts (the
     grouping Rosstat uses in its census tables; European Russia west of the Urals), except Crimea and
     Sevastopol, which geoBoundaries does not include (the map draws them with Ukraine);
  2. plus the subjects of the Ural federal district whose territory touches Natural Earth's "URAL MOUNTAINS"
     polygon: Sverdlovsk, Chelyabinsk, Khanty-Mansi and Yamalo-Nenets. Kurgan and Tyumen oblasts lie wholly east
     of the range and stay out, like Siberia and the Far East ("not covered").
The script checks the criterion: every subject that touches the Ural polygon must be in the list (Komi, Perm,
Bashkortostan and Orenburg are in by step 1), and the Ural-district additions must be exactly those touching it.

region_id = ISO 3166-2 code (geoBoundaries `shapeISO`); level = subject; boundary_version RUSUBJ2017 (the
federal subjects as they have been since the last merger, Zabaykalsky Krai in 2008; geoBoundaries builds the
layer from OpenStreetMap). Arkhangelsk Oblast (RU-ARK) is the oblast without the Nenets Autonomous Okrug, which
is its own unit (RU-NEN), as in the Rosstat sheets «Архангельская область без АО» / «Ненецкий автономный округ».
name = the subject's name as Rosstat prints it in the 2020 census workbooks (sheet names, Russian); name_en = the
geoBoundaries `shapeName` (English, as published there).

Country level (RUADM2017, level NUTS0; as Belarus's BYADM2019): Russia as one unit "RU" = the union of the subjects
above, the part of Russia the map draws. It carries the «Российская Федерация» lines Rosstat publishes in the same
census tables (the whole Federation), so that the Countries level shows Russia as one country (user request
2026-12-07) instead of its subjects.

Coordinates are snapped to a 5-decimal grid with shapely.set_precision, as for the other geoBoundaries layers.
"""
from __future__ import annotations

import csv
import json
import sys
import zipfile
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import mapping

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "russia" / "geoboundaries_adm1"
RAW_GEO = RAW / "geoBoundaries-RUS-ADM1.geojson"
NE_ZIP = RAW / "ne_10m_geography_regions_polys.zip"
BOUNDARY_VERSION = "RUSUBJ2017"
LEVEL = "subject"
COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID = "RUADM2017", "NUTS0", "RU"
COUNTRY_NAME, COUNTRY_NAME_EN = "Российская Федерация", "Russia"
GRID = 1e-5

# ISO 3166-2 -> sheet name in the Rosstat VPN-2020 workbooks, by federal district.
EUROPEAN_DISTRICTS = {
    "Central": {
        "RU-BEL": "Белгородская область", "RU-BRY": "Брянская область", "RU-VLA": "Владимирская область",
        "RU-VOR": "Воронежская область", "RU-IVA": "Ивановская область", "RU-KLU": "Калужская область",
        "RU-KOS": "Костромская область", "RU-KRS": "Курская область", "RU-LIP": "Липецкая область",
        "RU-MOS": "Московская область", "RU-ORL": "Орловская область", "RU-RYA": "Рязанская область",
        "RU-SMO": "Смоленская область", "RU-TAM": "Тамбовская область", "RU-TVE": "Тверская область",
        "RU-TUL": "Тульская область", "RU-YAR": "Ярославская область", "RU-MOW": "г. Москва",
    },
    "Northwestern": {
        "RU-KR": "Республика Карелия", "RU-KO": "Республика Коми", "RU-ARK": "Архангельская область без АО",
        "RU-NEN": "Ненецкий автономный округ", "RU-VLG": "Вологодская область",
        "RU-KGD": "Калининградская область", "RU-LEN": "Ленинградская область", "RU-MUR": "Мурманская область",
        "RU-NGR": "Новгородская область", "RU-PSK": "Псковская область", "RU-SPE": "г. Санкт-Петербург",
    },
    "Southern": {
        "RU-AD": "Республика Адыгея", "RU-KL": "Республика Калмыкия", "RU-KDA": "Краснодарский край",
        "RU-AST": "Астраханская область", "RU-VGG": "Волгоградская область", "RU-ROS": "Ростовская область",
    },
    "North Caucasian": {
        "RU-DA": "Республика Дагестан", "RU-IN": "Республика Ингушетия", "RU-KB": "Кабардино-Балкарская Республика",
        "RU-KC": "Карачаево-Черкесская Республика", "RU-SE": "РСО-Алания", "RU-CE": "Чеченская Республика",
        "RU-STA": "Ставропольский край",
    },
    "Volga": {
        "RU-BA": "Республика Башкортостан", "RU-ME": "Республика Марий Эл", "RU-MO": "Республика Мордовия",
        "RU-TA": "Республика Татарстан", "RU-UD": "Удмуртская Республика", "RU-CU": "Чувашская Республика",
        "RU-PER": "Пермский край", "RU-KIR": "Кировская область", "RU-NIZ": "Нижегородская область",
        "RU-ORE": "Оренбургская область", "RU-PNZ": "Пензенская область", "RU-SAM": "Самарская область",
        "RU-SAR": "Саратовская область", "RU-ULY": "Ульяновская область",
    },
}
URAL_DISTRICT = {
    "RU-KGN": "Курганская область", "RU-SVE": "Свердловская область", "RU-TYU": "Тюменская область без АО",
    "RU-KHM": "ХМАО", "RU-YAN": "ЯНАО", "RU-CHE": "Челябинская область",
}
URAL_ADDITIONS = {"RU-SVE", "RU-CHE", "RU-KHM", "RU-YAN"}
SUBJECTS = {code: name for district in EUROPEAN_DISTRICTS.values() for code, name in district.items()}
SUBJECTS.update({code: URAL_DISTRICT[code] for code in sorted(URAL_ADDITIONS)})


def ural_polygon():
    with zipfile.ZipFile(NE_ZIP) as z:
        shp = next(n for n in z.namelist() if n.endswith(".shp"))
    ne = gpd.read_file(f"zip://{NE_ZIP.as_posix()}!{shp}")
    hit = ne[ne["NAME"] == "URAL MOUNTAINS"]
    if len(hit) != 1:
        raise ValueError(f"expected one URAL MOUNTAINS polygon, got {len(hit)}")
    return hit.geometry.iloc[0]


def main() -> int:
    if not RAW_GEO.is_file() or not NE_ZIP.is_file():
        print(f"Missing files in {RAW}; run pipeline/download_boundaries_russia_subjects.py first")
        return 1
    g = gpd.read_file(RAW_GEO).to_crs(4326)
    codes = set(g["shapeISO"])
    missing = set(SUBJECTS) - codes
    if missing:
        raise ValueError(f"subjects missing from geoBoundaries: {sorted(missing)}")

    urals = ural_polygon()
    touching = set(g.loc[g.intersects(urals), "shapeISO"])
    if not touching <= set(SUBJECTS):
        raise ValueError(f"subjects touching the Urals left out: {sorted(touching - set(SUBJECTS))}")
    if touching & set(URAL_DISTRICT) != URAL_ADDITIONS:
        raise ValueError(f"Ural-district subjects touching the Urals: {sorted(touching & set(URAL_DISTRICT))}")
    print("Subjects touching the Ural polygon:", ", ".join(sorted(touching)))

    g = g[g["shapeISO"].isin(SUBJECTS)].copy()
    g["geometry"] = shapely.make_valid(shapely.set_precision(g.geometry.values, GRID))
    print("Valid coverage after snapping:", bool(shapely.coverage_is_valid(g.geometry.values)))

    features, catalog = [], []
    for row in g.sort_values("shapeISO").itertuples():
        rid, name, name_en = row.shapeISO, SUBJECTS[row.shapeISO], row.shapeName
        features.append({
            "type": "Feature",
            "geometry": mapping(row.geometry),
            "properties": {"region_id": rid, "level": LEVEL, "boundary_version": BOUNDARY_VERSION,
                           "name": name, "name_en": name_en, "country": "RU"},
        })
        catalog.append((BOUNDARY_VERSION, LEVEL, rid, name, name_en, "RU"))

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
    write_country(g)
    return 0


def write_country(g) -> None:
    """RUADM2017: the drawn part of Russia as one unit "RU" (union of the subjects, snapped to the same grid)."""
    geom = shapely.make_valid(shapely.set_precision(shapely.union_all(g.geometry.values), GRID))
    feature = {"type": "Feature", "geometry": mapping(geom),
               "properties": {"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION,
                              "name": COUNTRY_NAME, "name_en": COUNTRY_NAME_EN, "country": COUNTRY_ID}}
    geo_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.geojson"
    geo_path.write_text(json.dumps({"type": "FeatureCollection", "features": [feature]},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved: {geo_path} (1 feature, {geo_path.stat().st_size / 1e6:.2f} MB)")
    cat_path = schema.BOUNDARIES_DIR / f"{COUNTRY_VERSION}.regions.csv"
    with cat_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["boundary_version", "level", "region_id", "name", "name_en", "country"])
        w.writerow((COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID, COUNTRY_NAME, COUNTRY_NAME_EN, COUNTRY_ID))
    print(f"Saved: {cat_path}")


if __name__ == "__main__":
    sys.exit(main())
