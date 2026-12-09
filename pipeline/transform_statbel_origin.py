"""Belgium, Statbel "Population par origine et pays de naissance, par commune" (download_statbel_origin.py) -> common
format: 1 January 2026 (current figure) and 1 January 2001-2025 (timeline). QUESTIONS.md Q154, option A.

Reads   data/raw/belgique/statbel_origin/Origine_par_commune.xlsx (one sheet per year)
        data/raw/belgique/statbel_popstranger/Statisticaldistricts_from0101202{3,5}.xlsx (2025 mergers, see below)
Writes  data/processed/belgique_statbel_origin.parquet           (year 2026)
        data/processed/belgique_statbel_origin_timeline.parquet  (years 2001-2025)
        and a .labels_en.json sidecar for each

Same variables, categories and checks as the year-2000 source (transform_statbel_origin2000_timeline.py, whose
sheet reader and level logic are reused):
  citizenship       (layer culture)  the three origin groups as published: "Belge d'origine belge", "Belge ayant une
                                     origine étrangère", "Non-belge"; checked to add up to the published total.
  country_of_birth  (layer culture)  "Né en Belgique" / "Né hors Belgique" (no country detail).
Levels: NUTS0 (Belgium), NUTS2 (ten provinces and Brussels) and LAU 2024 communes:
  - before 2019: codes that exist in LAU 2024 (the 2019 mergers and renumbering in Hainaut stay 'no data');
  - 2019-2024: the LAU 2024 communes;
  - 2025 and later: only the LAU 2024 communes whose territory is unchanged on 1 January 2025 (the test of
    transform_statbel_popstranger.unchanged_2025 on Statbel's sector lists): the merged ones (new codes) and Antwerp
    (which absorbed Borsbeek) stay 'no data'. Nothing is summed or split.

country_of_birth is left out ('no data') where a Eurostat source already gives the country of birth BY COUNTRY for
the same region and year, which is richer than born in / outside Belgium (and two sources with data for one region,
mode and year are not allowed, build_dev_geojson.merge_sources):
  - NUTS0, 2009-2025 (Eurostat migr_pop3ctb: 2025 current file, 2009-2024 timeline);
  - NUTS2, 2021 (Eurostat Census 2021, cens_21cob_r3).
EUROSTAT_COB lists these pairs; tests/test_statbel_origin.py checks them against the processed Eurostat files.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_statbel_origin2000_timeline as y2000  # noqa: E402
import transform_statbel_popstranger as popstranger  # noqa: E402

SOURCE_ID = "belgique/statbel_origin"
TIMELINE_ID = SOURCE_ID + "_timeline"
RAW = schema.RAW_DIR / "belgique" / "statbel_origin"
FILE = RAW / "Origine_par_commune.xlsx"
NAME = "belgique_statbel_origin"
CURRENT_YEAR = 2026
TIMELINE_YEARS = range(2001, CURRENT_YEAR)
# (variable, level) pairs where Eurostat gives the country of birth by country, by year (see the docstring)
EUROSTAT_COB = {**{y: {("country_of_birth", "NUTS0")} for y in range(2009, 2026)}}
EUROSTAT_COB[2021] = {("country_of_birth", "NUTS0"), ("country_of_birth", "NUTS2")}


def have_raw() -> bool:
    return FILE.is_file() and popstranger.SECTORS.is_file() and popstranger.SECTORS_2023.is_file()


def build(years, wb, sid: str, be_lau: set[str], unchanged: set[str]) -> pd.DataFrame:
    rows = []
    for year in years:
        df = y2000.read(year, FILE, wb)
        lau_ok = {f"BE_{c}" for c in df["code"]} & be_lau
        if year >= 2025:
            lau_ok &= unchanged
        rows += y2000.year_rows(year, df, sid, lau_ok=lau_ok, drop=frozenset(EUROSTAT_COB.get(year, ())))
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def transform() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    be_lau = set(lau.loc[lau["region_id"].str.startswith("BE_"), "region_id"])
    unchanged = popstranger.unchanged_2025(be_lau)
    wb = openpyxl.load_workbook(FILE, read_only=True)
    current = build([CURRENT_YEAR], wb, SOURCE_ID, be_lau, unchanged)
    timeline = build(TIMELINE_YEARS, wb, TIMELINE_ID, be_lau, unchanged)
    return current, timeline, y2000.LABELS_EN


def main() -> int:
    current, timeline, labels = transform()
    for df, name in ((current, NAME), (timeline, NAME + "_timeline")):
        df.to_parquet(schema.PROCESSED_DIR / f"{name}.parquet", index=False)
        (schema.PROCESSED_DIR / f"{name}.labels_en.json").write_text(
            json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
        data = df[df["category"] != schema.NO_DATA_CATEGORY]
        print(name, len(df), "rows;\n", data.groupby(["year", "variable", "level"])["region_id"].nunique()
              .unstack().tail(6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
