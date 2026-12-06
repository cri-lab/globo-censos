"""Bosnia and Herzegovina Census 2013 (BHAS, Book 2, Bosnian/English edition) -> common format.

Tables T2 (ethnicity/national affiliation), T5 (religion) and T6 (mother tongue) by entity and canton,
and Book 8 (Migrations) Table 5, place of birth (mother's residence at the time of the person's birth)
by entity, and Book 8 Table 10, foreign citizens by citizenship (FOREIGN RESIDENTS ONLY, variable
`foreign_citizenship_country`, base = the foreign citizens; QUESTIONS.md Q82 answered 2026-12-06: citizens of BiH
are not in the table and are never derived): ten European countries, "Ostale evropske države", "Vanevropske
države", "Nepoznato", under the same two-row header (no subtotal column). Place of birth categories = Republika Srpska, Brčko District, the ten cantons of the Federation, "BiH -
unknown municipality/settlement", "Other country", "Unknown". Its two-row header (Bosnian rows, then
English rows) puts the cantons under "Federacija Bosne i Hercegovine"; the Federation's own "Svega /
Total" column is a subtotal, checked against the sum of the cantons and not written.
Rows used (Q13 = A): sex "Total" of BiH (NUTS0 BA) and of the two entities and Brčko District
(NUTS2 BA01-BA03; cantons have no geometry yet). Every column after Total is a published category;
'-' means zero. The partition must add up exactly to the published Total (checked); share = value / Total.
`category` keeps the Bosnian-edition label (two-line "male/female" forms joined with '/'), and the
sidecar .labels_en.json keeps the English label published in the same table. All other NUTS0/NUTS2
regions of NUTS2024 get 'no data'.

Writes data/processed/bih_bhas_census2013.csv and data/processed/bih_bhas_census2013.labels_en.json.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "bih/bhas_census2013"
RAW = schema.RAW_DIR / "bih" / "bhas_census2013"
OUT = schema.PROCESSED_DIR / "bih_bhas_census2013.csv"
LABELS_OUT = schema.PROCESSED_DIR / "bih_bhas_census2013.labels_en.json"
VERSION = "NUTS2024"
YEAR = 2013
TABLES = {
    "K2_T2_B": ("culture", "ethnicity"),
    "K2_T5_B": ("religion", "religion"),
    "K2_T6_B": ("language", "mother_tongue"),
}
# Level column -> (NUTS level); level 2 rows are cantons (not used).
AREAS = {
    "BOSNA I HERCEGOVINA": ("BA", "NUTS0"),
    "FEDERACIJA BOSNE I HERCEGOVINE": ("BA01", "NUTS2"),
    "REPUBLIKA SRPSKA": ("BA02", "NUTS2"),
    "BRČKO DISTRIKT BOSNE I HERCEGOVINE": ("BA03", "NUTS2"),
}
TOTAL_COL, FIRST_CAT_COL = 3, 4
BIRTHPLACE_TABLE = "K8_T5_B"
FOREIGN_TABLE = "K8_T10_B"


def clean(s) -> str:
    """'Bošnjak/\\nBošnjakinja' -> 'Bošnjak/Bošnjakinja'; whitespace collapsed."""
    s = unicodedata.normalize("NFC", str(s))
    s = re.sub(r"\s*/\s*", "/", s.strip())
    return re.sub(r"\s+", " ", s)


def num(v) -> int:
    if v in (None, "-", ""):
        return 0
    return int(v)


def read_table(path: Path, layer: str, variable: str, labels: dict) -> list[dict]:
    ws = openpyxl.load_workbook(path, read_only=True).worksheets[0]
    rows = [r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)]
    h = next(i for i, r in enumerate(rows) if r[0] == "Nivo")
    bs, en = rows[h], rows[h + 1]
    if en[TOTAL_COL] != "Total":
        raise ValueError(f"{path.name}: unexpected header {en[:5]}")
    cats = [(i, clean(bs[i])) for i in range(FIRST_CAT_COL, len(bs)) if bs[i] is not None]
    for i, b in cats:
        labels.setdefault(variable, {})[b] = clean(en[i])
    out, seen = [], set()
    for r in rows[h + 2:]:
        if r[0] not in (0, 1) or not str(r[2]).startswith("Ukupno"):
            continue
        area = clean(str(r[1]).split("\n")[0])
        rid, level = AREAS[area]  # KeyError = unexpected area, fail loudly
        total = num(r[TOTAL_COL])
        vals = {b: num(r[i]) for i, b in cats}
        if sum(vals.values()) != total:
            raise ValueError(f"{path.name} {area}: partition {sum(vals.values())} != total {total}")
        seen.add(rid)
        for b, v in vals.items():
            if v:
                out.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                layer=layer, variable=variable, category=b, value=v,
                                share=v / total, source_id=SOURCE_ID))
    if seen != {rid for rid, _ in AREAS.values()}:
        raise ValueError(f"{path.name}: regions found {sorted(seen)}")
    return out


def birthplace_header(rows: list) -> tuple[int, list[tuple[int, str, str]], int | None]:
    """K8_T5 header -> (index of the first data row, [(column, Bosnian, English)], subtotal column).

    Non-empty rows: Bosnian top, Bosnian sub (cantons), English top, English sub. A column with a
    sub-label is a canton; "Svega"/"Total" under the Federation is its subtotal."""
    h = next(i for i, r in enumerate(rows) if r[0] == "Nivo")
    top_bs, sub_bs, top_en, sub_en = rows[h:h + 4]
    if top_en[0] != "Level" or top_en[TOTAL_COL] != "Total":
        raise ValueError(f"{BIRTHPLACE_TABLE}: unexpected header {top_en[:5]}")
    cats, subtotal = [], None
    for i in range(FIRST_CAT_COL, len(top_bs)):
        if sub_bs[i] is not None:
            if clean(sub_bs[i]) == "Svega":
                subtotal = i
                continue
            cats.append((i, clean(sub_bs[i]), clean(sub_en[i])))
        elif top_bs[i] is not None:
            cats.append((i, clean(top_bs[i]), clean(top_en[i])))
    return h + 4, cats, subtotal


def read_birthplace(path: Path, labels: dict) -> list[dict]:
    ws = openpyxl.load_workbook(path, read_only=True).worksheets[0]
    rows = [r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)]
    first, cats, subtotal = birthplace_header(rows)
    cantons = [i for i, b, _ in cats if b.endswith("kanton") or b.startswith("Kanton")]
    if len(cantons) != 10 or subtotal is None:
        raise ValueError(f"{path.name}: expected 10 cantons and a Federation subtotal, got {len(cantons)}")
    for _, b, e in cats:
        labels.setdefault("place_of_birth", {})[b] = e
    out, seen = [], set()
    for r in rows[first:]:
        if r[0] not in (0, 1) or not str(r[2]).startswith("Ukupno"):
            continue
        area = clean(str(r[1]).split("\n")[0])
        rid, level = AREAS[area]
        total = num(r[TOTAL_COL])
        if num(r[subtotal]) != sum(num(r[i]) for i in cantons):
            raise ValueError(f"{path.name} {area}: Federation subtotal != sum of cantons")
        vals = {b: num(r[i]) for i, b, _ in cats}
        if sum(vals.values()) != total:
            raise ValueError(f"{path.name} {area}: partition {sum(vals.values())} != total {total}")
        seen.add(rid)
        out += [dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                     layer="culture", variable="place_of_birth", category=b, value=v,
                     share=v / total, source_id=SOURCE_ID) for b, v in vals.items() if v]
    if seen != {rid for rid, _ in AREAS.values()}:
        raise ValueError(f"{path.name}: regions found {sorted(seen)}")
    return out


def read_foreign(path: Path, labels: dict) -> list[dict]:
    """K8_T10: foreign citizens by citizenship, BiH and entities (same header layout as K8_T5, no subtotal)."""
    ws = openpyxl.load_workbook(path, read_only=True).worksheets[0]
    rows = [r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)]
    first, cats, subtotal = birthplace_header(rows)
    if subtotal is not None or len(cats) != 13:
        raise ValueError(f"{path.name}: expected 13 citizenship columns and no subtotal, got {len(cats)}")
    for _, b, e in cats:
        labels.setdefault("foreign_citizenship_country", {})[b] = e
    out, seen = [], set()
    for r in rows[first:]:
        if r[0] not in (0, 1) or not str(r[2]).startswith("Ukupno"):
            continue
        area = clean(str(r[1]).split("\n")[0])
        rid, level = AREAS[area]
        total = num(r[TOTAL_COL])
        vals = {b: num(r[i]) for i, b, _ in cats}
        if sum(vals.values()) != total:
            raise ValueError(f"{path.name} {area}: partition {sum(vals.values())} != total {total}")
        seen.add(rid)
        out += [dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                     layer="culture", variable="foreign_citizenship_country", category=b, value=v,
                     share=v / total, source_id=SOURCE_ID) for b, v in vals.items() if v]
    if seen != {rid for rid, _ in AREAS.values()}:
        raise ValueError(f"{path.name}: regions found {sorted(seen)}")
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    labels: dict = {}
    rows: list[dict] = []
    for table, (layer, variable) in TABLES.items():
        rows += read_table(RAW / f"{table}.xlsx", layer, variable, labels)
    rows += read_birthplace(RAW / f"{BIRTHPLACE_TABLE}.xlsx", labels)
    rows += read_foreign(RAW / f"{FOREIGN_TABLE}.xlsx", labels)
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable in [*TABLES.values(), ("culture", "place_of_birth"), ("culture", "foreign_citizenship_country")]:
        for level in ("NUTS0", "NUTS2"):
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if (variable, rid) not in have:
                    gaps.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                     value=None, share=None, source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
