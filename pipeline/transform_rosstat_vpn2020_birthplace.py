"""Russia, 2020 census (held October 2021), population by place of birth -> common format, by federal subject.

File: data/raw/russia/rosstat_vpn2020_birthplace/Tom6_tab1_VPN-2020.xlsx (Volume 6 Table 1 «Население по месту
рождения и месту проживания на территории Российской Федерации по субъектам Российской Федерации»), see its
SOURCE.md. One sheet: row 5 holds the subject of residence of every column, column A the territory of birth.

Variable culture/country_of_birth. For each subject of residence (column), partition of «Все население»:
  «Российская Федерация»     born in Russia (the published subtotal; its breakdown by federal district / subject
                             of birth is not used, so the category is the country as for every other country)
  every foreign country      the 45 countries listed under «Зарубежные страны», plus «другие страны мира»
  «Территория не указана»    territory of birth not stated (kept as its own category, never redistributed)
Checks on every column read: total = Russia + abroad + not stated, abroad = sum of the countries, Russia = sum of
the federal districts + «Субъект Российской Федерации не указан» (rows at indent 1). Categories are the labels as
printed (whitespace collapsed); zero cells are not written. Rosstat counts births in Crimea and Sevastopol inside
«Российская Федерация» and lists «Абхазия» / «Южная Осетия» as countries: kept as published.

Russia as a whole (column B «Всего», the whole Federation) is written at the Countries level (RUADM2017, level
NUTS0, region "RU": the drawn part of Russia as one unit, user request 2026-12-07). Only the subjects drawn by the map are read (pipeline/transform_boundaries_russia_subjects.py: European Russia up
to the Urals; Crimea and Sevastopol, drawn with Ukraine, are not read). Geography RUSUBJ2017 (ISO 3166-2). Year
2021 (reference date 1 October 2021).

Writes <out-dir>/russia_rosstat_vpn2020_birthplace.csv and .labels_en.json ({variable: {original: English}}).
Usage: python transform_rosstat_vpn2020_birthplace.py [--out-dir DIR]   (default data/processed)
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_russia_subjects import (BOUNDARY_VERSION, COUNTRY_ID, COUNTRY_LEVEL,  # noqa: E402
                                                  COUNTRY_VERSION, LEVEL, SUBJECTS)
from transform_rosstat_vpn2020 import CITIZENSHIP_ROW  # noqa: E402  (short subject names -> full names)

SOURCE_ID = "russia/rosstat_vpn2020_birthplace"
RAW = schema.RAW_DIR / "russia" / "rosstat_vpn2020_birthplace"
XLSX = RAW / "Tom6_tab1_VPN-2020.xlsx"
NAME = "russia_rosstat_vpn2020_birthplace"
YEAR = 2021
VARIABLE, LAYER = "country_of_birth", "culture"
HEADER_ROW = 5
NATIONAL_COL, NATIONAL_HEAD = 2, "Всего"   # column B: the whole Russian Federation (row 4 heading)

TOTAL = "Все население"
RUSSIA = "Российская Федерация"
ABROAD = "Зарубежные страны"
NOT_STATED = "Территория не указана"
OTHER = "другие страны мира"

# English labels (display only; `category` keeps the Russian label). Country names translated plainly.
# Абхазия and Южная Осетия (disputed: Georgia's territories as recognised by the UN) keep the original label here
# until the user decides how to show them (QUESTIONS.md).
LABELS_EN = {
    RUSSIA: "Russian Federation", NOT_STATED: "Territory of birth not stated", OTHER: "Other countries",
    "Абхазия": "Абхазия", "Южная Осетия": "Южная Осетия",
    "Австрия": "Austria", "Азербайджан": "Azerbaijan", "Армения": "Armenia", "Афганистан": "Afghanistan",
    "Беларусь": "Belarus", "Болгария": "Bulgaria", "Венгрия": "Hungary", "Вьетнам": "Viet Nam",
    "Германия": "Germany", "Греция": "Greece", "Грузия": "Georgia", "Египет": "Egypt", "Израиль": "Israel",
    "Индия": "India", "Ирак": "Iraq", "Иран (Исламская Республика)": "Iran (Islamic Republic of)",
    "Испания": "Spain", "Италия": "Italy", "Казахстан": "Kazakhstan", "Киргизия": "Kyrgyzstan", "Китай": "China",
    "Корея (Народно-Демократическая Республика)": "Korea (Democratic People's Republic of)",
    "Корея (Республика)": "Korea (Republic of)", "Куба": "Cuba", "Латвия": "Latvia", "Литва": "Lithuania",
    "Молдова": "Moldova", "Монголия": "Mongolia", "Польша": "Poland", "Румыния": "Romania", "Сербия": "Serbia",
    "Сирийская Арабская Республика": "Syrian Arab Republic", "Соединенное Королевство": "United Kingdom",
    "Соединенные Штаты Америки": "United States of America", "Таджикистан": "Tajikistan",
    "Туркменистан": "Turkmenistan", "Турция": "Türkiye", "Узбекистан": "Uzbekistan", "Украина": "Ukraine",
    "Финляндия": "Finland", "Франция": "France", "Чехия": "Czechia", "Эстония": "Estonia",
}


def clean(value) -> str:
    return " ".join(str(value).replace("–", "-").split())


def number(value) -> int:
    if value is None or (isinstance(value, str) and value.strip() in {"-", "–", "—", ""}):
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    raise ValueError(f"unexpected cell {value!r}")


def load(path: Path = XLSX):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        wb = openpyxl.load_workbook(path)
    return wb[wb.sheetnames[0]]


def structure(ws) -> tuple[dict[str, int], dict]:
    """({subject of residence: column}, {"total": row, "russia": row, "russia_parts": [rows], "abroad": row,
    "countries": [(label, row)], "not_stated": row})."""
    columns = {clean(ws.cell(HEADER_ROW, c).value): c for c in range(2, ws.max_column + 1)
               if ws.cell(HEADER_ROW, c).value is not None}
    rows: dict = {"russia_parts": [], "countries": []}
    section = None
    for r in range(HEADER_ROW + 1, ws.max_row + 1):
        cell = ws.cell(r, 1)
        if cell.value is None:
            continue
        label = clean(cell.value)
        if label == TOTAL:
            rows["total"] = r
        elif label == RUSSIA:
            rows["russia"], section = r, "russia"
        elif label == ABROAD:
            rows["abroad"], section = r, "abroad"
        elif label == NOT_STATED:
            rows["not_stated"], section = r, None
        elif section == "russia" and cell.alignment.indent == 1:
            rows["russia_parts"].append(r)
        elif section == "abroad":
            rows["countries"].append((label, r))
    missing = {"total", "russia", "abroad", "not_stated"} - set(rows)
    if missing:
        raise ValueError(f"rows not found: {sorted(missing)}")
    return columns, rows


def column_partition(ws, col: int, rows: dict, where: str) -> tuple[int, list[tuple[str, int]]]:
    v = lambda r: number(ws.cell(r, col).value)  # noqa: E731
    total, russia, abroad, not_stated = v(rows["total"]), v(rows["russia"]), v(rows["abroad"]), v(rows["not_stated"])
    countries = [(label, v(r)) for label, r in rows["countries"]]
    checks = [(total, russia + abroad + not_stated, "total"),
              (abroad, sum(x for _, x in countries), "abroad"),
              (russia, sum(v(r) for r in rows["russia_parts"]), "Russia")]
    for want, got, what in checks:
        if want != got:
            raise ValueError(f"{where}: {what} {want} != sum {got}")
    items = [(RUSSIA, russia)] + countries + [(NOT_STATED, not_stated)]
    if len({n for n, _ in items}) != len(items):
        raise ValueError(f"{where}: duplicate categories")
    return total, items


def transform(path: Path = XLSX) -> tuple[pd.DataFrame, dict]:
    ws = load(path)
    columns, rows = structure(ws)
    out = []
    for code, name in SUBJECTS.items():
        full = clean(CITIZENSHIP_ROW.get(name, name))
        if full not in columns:
            raise ValueError(f"{code}: column {full!r} not found")
        total, items = column_partition(ws, columns[full], rows, code)
        out += [{"region_id": code, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": YEAR,
                 "layer": LAYER, "variable": VARIABLE, "category": cat, "value": float(x), "share": x / total,
                 "source_id": SOURCE_ID} for cat, x in items if x > 0]
    # Russia as one unit at the Countries level (RUADM2017): the published whole-Federation column.
    if clean(ws.cell(HEADER_ROW - 1, NATIONAL_COL).value) != NATIONAL_HEAD:
        raise ValueError("national column not found")
    total, items = column_partition(ws, NATIONAL_COL, rows, COUNTRY_ID)
    out += [{"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION, "year": YEAR,
             "layer": LAYER, "variable": VARIABLE, "category": cat, "value": float(x), "share": x / total,
             "source_id": SOURCE_ID} for cat, x in items if x > 0]
    df = schema.coerce(pd.DataFrame(out, columns=schema.COLUMNS))
    cats = set(df["category"])
    unlabelled = cats - set(LABELS_EN)
    if unlabelled:
        raise ValueError(f"categories without an English label: {sorted(unlabelled)}")
    return df, {VARIABLE: {c: LABELS_EN[c] for c in sorted(cats)}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args()
    if not XLSX.is_file():
        print(f"Missing {XLSX}; run pipeline/download_rosstat_vpn2020_birthplace.py first")
        return 1
    df, labels = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"{NAME}.csv"
    df.to_csv(out, index=False)
    (args.out_dir / f"{NAME}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {out} ({len(df)} rows, {df['region_id'].nunique()} subjects, "
          f"{df['category'].nunique()} categories)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
