"""Russia, All-Russian Population Census 2020 (held October 2021; Rosstat workbooks) -> common format, by federal subject.

Files: see data/raw/russia/rosstat_vpn2020/SOURCE.md.
  Tom5_tab1_VPN-2020.xlsx  Table 1 «Национальный состав населения»  -> culture/ethnicity   (nationality)
  Tom5_tab6_VPN-2020.xlsx  Table 6 «Население по родному языку»    -> language/mother_tongue («родной язык»)
  Tom4_tab2_VPN-2020.xlsx  Table 2 «Население по гражданству и возрастным группам по субъектам Российской
                           Федерации»                               -> culture/citizenship_country («гражданство»)

Each workbook has one sheet per federal subject; column B is the whole population (urban and rural; in Table 1
both sexes). Only the subjects of European Russia drawn by the map are read (the list and its criterion are in
pipeline/transform_boundaries_russia_subjects.py: Russia up to the Urals, including whole the subjects that touch
them; Crimea and Sevastopol, which Rosstat includes, are not read: the map draws them with Ukraine).

Partitions (rule 3: categories as published, nothing estimated or redistributed):
  - nationality: «Все население» (total) = «Указавшие национальную принадлежность» + «Лица, в переписных листах
    которых национальная принадлежность не указана». The stated part is broken down into every nationality at
    indent level 1, including «Указавшие другие ответы о национальной принадлежности» and «Нет национальной
    принадлежности»; rows at indent level 2 are sub-groups already counted in the nationality above them (e.g.
    the Andi inside the Avars) and are not read, so that nothing is counted twice. Both sums are checked on every
    sheet. The not-stated row (16.6 million people in Russia) is kept as its own category.
  - mother tongue: «Указавшие родной язык» = every language listed under «в том числе:» (including «Указавшие
    другие ответы»), plus «Не указавшие родной язык» as its own category; base = stated + not stated, which is
    checked against the total population of Table 1.
  - citizenship (Volume 4 Table 2, one sheet with a block per subject; column B = all ages): total =
    «Указавшие гражданство» + «Не указавшие гражданство»; stated = «граждане России» (dual citizens included;
    the «из них имеющие два гражданства» row is a subset and is not read) + «иностранные граждане» + «Без
    гражданства»; foreign citizens = every CIS country listed under «страны СНГ» + every country listed under
    «другие страны мира» (its last item «прочие страны мира» holds the rest) + «страна не указана» (foreign
    citizens whose country was not stated). Categories: граждане России, each country, прочие страны мира,
    страна не указана, Без гражданства, Не указавшие гражданство; every sum is checked on every block.
`category` = the label as printed by Rosstat, whitespace collapsed; for nationalities, the trailing parenthesised
list of self-designations that Rosstat's classifier counts under the nationality (e.g. «Абазины (абаза)») is
dropped from the label (it stays in the raw workbook; it is sometimes nested or left unclosed, so the name is the
text before the first parenthesis); «Якуты (саха)», whose own parenthesis is part of the name, keeps it. The
OLAP-export sheet of Ingushetia prints «Указавшие другие ответы о национальной принадлежности (не перечисленные
выше)», which also holds the nationalities it does not list: kept as printed, a category of its own. Categories with zero persons in a subject are not written.

Geography: data/boundaries/RUSUBJ2017 (ISO 3166-2 codes); Russia as a whole (the «Российская Федерация» sheet or
block) at the Countries level, RUADM2017 / NUTS0 / "RU" (the drawn part of Russia as one unit, user request 2026-12-07).
Volume 4 Table 2 prints no whole-Federation block: Russia's citizenship is the sum of its eight federal districts
(same rows in every district, and the sum equals the Federation's total population of Table 1; both checked). Year 2021 (reference date 1 October 2021).
Writes data/processed/russia_rosstat_vpn2020.csv.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_russia_subjects import (BOUNDARY_VERSION, COUNTRY_ID, COUNTRY_LEVEL,  # noqa: E402
                                                  COUNTRY_VERSION, LEVEL, SUBJECTS)

SOURCE_ID = "russia/rosstat_vpn2020"
RAW = schema.RAW_DIR / "russia" / "rosstat_vpn2020"
NATIONALITY_XLSX = RAW / "Tom5_tab1_VPN-2020.xlsx"
LANGUAGE_XLSX = RAW / "Tom5_tab6_VPN-2020.xlsx"
CITIZENSHIP_XLSX = RAW / "Tom4_tab2_VPN-2020.xlsx"
OUT = schema.PROCESSED_DIR / "russia_rosstat_vpn2020.csv"
YEAR = 2021

TOTAL = "Все население"
STATED_NAT = "Указавшие национальную принадлежность"
NOT_STATED_NAT = "Лица, в переписных листах которых национальная принадлежность не указана"
STATED_LANG = "Указавшие родной язык"
LIST_START = "в том числе:"
NOT_STATED_LANG = "Не указавшие родной язык"
# Table 6 spells out two sheet names that Table 1 (and the boundary catalog) abbreviate.
LANGUAGE_SHEET = {"ХМАО": "Ханты-Мансийский АО - Югра", "ЯНАО": "Ямало-Ненецкий АО"}
# Volume 4 Table 2 prints four subject names in full that the Volume 5 sheets abbreviate.
CITIZENSHIP_ROW = {"ЯНАО": "Ямало-Ненецкий автономный округ", "ХМАО": "Ханты-Мансийский автономный округ - Югра",
                   "РСО-Алания": "Республика Северная Осетия - Алания",
                   "Архангельская область без АО": "Архангельская область без автономного округа"}
STATED_CIT = "Указавшие гражданство"
NOT_STATED_CIT = "Не указавшие гражданство"
RUSSIAN_CITIZENS = "граждане России"
FOREIGN = "иностранные граждане"
STATELESS = "Без гражданства"
CIS, OTHER_COUNTRIES, COUNTRY_NOT_STATED = "страны СНГ", "другие страны мира", "страна не указана"
SKIPPED_CIT = {"в том числе:", "из них имеющие два гражданства", "из них имеющие гражданство:"}
# Names whose own parenthesis is part of the name (Rosstat prints the list of self-designations after it).
KEEP_PARENTHESIS = {"Якуты (саха)"}
# Labels whose list of self-designations lost its opening parenthesis in a sheet (the whole-Federation sheet prints
# «Крымские татары крымтатар, …)»): the name is the one printed everywhere else.
UNOPENED = ("Крымские татары",)


def clean(value) -> str:
    return " ".join(str(value).split())


def number(value) -> int:
    if value is None or (isinstance(value, str) and value.strip() in {"-", "–", "—", ""}):
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value)
    raise ValueError(f"unexpected cell {value!r}")


def nationality_name(label: str) -> str:
    """The nationality's name without Rosstat's parenthesised list of self-designations (which is sometimes nested
    or left unclosed in the workbook): the text before the first parenthesis, «Абазины (абаза)» -> «Абазины»,
    except for a name whose own parenthesis is part of it, «Якуты (саха) (…)» -> «Якуты (саха)»."""
    if label in {STATED_NAT, NOT_STATED_NAT} or label.startswith("Указавшие другие"):
        return label
    for name in KEEP_PARENTHESIS:
        if label.startswith(name):
            return name
    if "(" not in label and label.endswith(")"):
        for name in UNOPENED:
            if label.startswith(name + " "):
                return name
    return label.split("(", 1)[0].strip() or label


def sheets(path: Path) -> dict[str, openpyxl.worksheet.worksheet.Worksheet]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # conditional-formatting extension not supported
        wb = openpyxl.load_workbook(path)
    return {clean(name): wb[name] for name in wb.sheetnames}


def parse_nationality(ws) -> tuple[int, list[tuple[str, int]]]:
    if any(str(c.value).startswith("[") for c in ws["A"] if c.value is not None):
        return parse_nationality_olap(ws)
    total = stated = not_stated = None
    items: list[tuple[str, int]] = []
    in_list = False
    for row in ws.iter_rows(min_col=1, max_col=2):
        cell, val = row[0], row[1].value
        if cell.value is None:
            continue
        label = clean(cell.value)
        if label == TOTAL:
            total = number(val)
        elif label == STATED_NAT:
            stated, in_list = number(val), True
        elif label == NOT_STATED_NAT:
            not_stated, in_list = number(val), False
        elif in_list and cell.alignment.indent == 1:
            items.append((nationality_name(label), number(val)))
    if None in (total, stated, not_stated):
        raise ValueError(f"{ws.title}: missing total rows")
    return check_nationality(ws.title, total, stated, not_stated, items)


def parse_nationality_olap(ws) -> tuple[int, list[tuple[str, int]]]:
    """Two sheets (Ingushetia, Krasnoyarsk) are an OLAP export: column A holds the member key of Rosstat's
    nationality hierarchy, B the label, C the figure. [All] = total, [Code03] = stated a nationality, [Code02]
    and [Code01] with an undotted key (&[306] «Нет национальной принадлежности») = the nationalities, [Code01]
    with a dotted key (&[3.7], a sub-group of nationality 3) = sub-groups, not read. These sheets have no
    not-stated row: it is total - stated (by definition the same figure the other sheets print)."""
    total = stated = None
    items: list[tuple[str, int]] = []
    for key, label, val in ws.iter_rows(min_col=1, max_col=3, values_only=True):
        if key is None or not str(key).startswith("["):
            continue
        key, label = str(key), clean(label)
        if key.endswith("[All]"):
            total = number(val)
        elif "[Code03]" in key:
            stated = number(val)
        elif "[Code02]" in key or ("[Code01]" in key and "." not in key.rsplit("&[", 1)[1]):
            items.append((nationality_name(label), number(val)))
    if None in (total, stated):
        raise ValueError(f"{ws.title}: missing total rows")
    return check_nationality(ws.title, total, stated, total - stated, items)


def check_nationality(title: str, total: int, stated: int, not_stated: int,
                      items: list[tuple[str, int]]) -> tuple[int, list[tuple[str, int]]]:
    if total != stated + not_stated:
        raise ValueError(f"{title}: total {total} != stated {stated} + not stated {not_stated}")
    if sum(v for _, v in items) != stated:
        raise ValueError(f"{title}: nationalities sum {sum(v for _, v in items)} != stated {stated}")
    names = [n for n, _ in items]
    if len(set(names)) != len(names):
        raise ValueError(f"{title}: duplicate nationality names after cleaning")
    return total, items + [(NOT_STATED_NAT, not_stated)]


def parse_language(ws) -> tuple[int, list[tuple[str, int]]]:
    stated = not_stated = None
    items: list[tuple[str, int]] = []
    in_list = False
    for row in ws.iter_rows(min_col=1, max_col=2):
        cell, val = row[0], row[1].value
        if cell.value is None:
            continue
        label = clean(cell.value)
        if label == STATED_LANG:
            stated = number(val)
        elif label == LIST_START:
            in_list = True
        elif label == NOT_STATED_LANG:
            not_stated, in_list = number(val), False
        elif in_list:
            items.append((label, number(val)))
    if None in (stated, not_stated):
        raise ValueError(f"{ws.title}: missing total rows")
    if sum(v for _, v in items) != stated:
        raise ValueError(f"{ws.title}: languages sum {sum(v for _, v in items)} != stated {stated}")
    names = [n for n, _ in items]
    if len(set(names)) != len(names):
        raise ValueError(f"{ws.title}: duplicate language names")
    return stated + not_stated, items + [(NOT_STATED_LANG, not_stated)]


def citizenship_blocks(path: Path) -> dict[str, list[tuple[str, int]]]:
    """{row label of a subject: [(label, all ages), ...]} for every subject block of Volume 4 Table 2."""
    ws = next(iter(sheets(path).values()))
    rows = [(clean(a), b) for a, b in ws.iter_rows(min_col=1, max_col=2, values_only=True) if a is not None]
    blocks: dict[str, list[tuple[str, int]]] = {}
    for k, (label, val) in enumerate(rows[:-1]):
        if rows[k + 1][0] == STATED_CIT:
            body = [(label, val)]
            for lab, v in rows[k + 1:]:
                body.append((lab, v))
                if lab == NOT_STATED_CIT:
                    break
            blocks[label] = body
    return blocks


def parse_citizenship(name: str, body: list[tuple[str, int]]) -> tuple[int, list[tuple[str, int]]]:
    total = number(body[0][1])
    values: dict[str, int] = {}
    countries: dict[str, list[tuple[str, int]]] = {CIS: [], OTHER_COUNTRIES: []}
    group = None
    for label, val in body[1:]:
        if label in SKIPPED_CIT:
            continue
        if label in (STATED_CIT, NOT_STATED_CIT, RUSSIAN_CITIZENS, FOREIGN, STATELESS, COUNTRY_NOT_STATED):
            values[label] = number(val)
            group = None
        elif label in countries:
            values[label] = number(val)
            group = label
        elif group is not None:
            countries[group].append((label, number(val)))
        else:
            raise ValueError(f"{name}: unexpected row {label!r}")
    missing = {STATED_CIT, NOT_STATED_CIT, RUSSIAN_CITIZENS, FOREIGN, STATELESS, CIS, OTHER_COUNTRIES,
               COUNTRY_NOT_STATED} - set(values)
    if missing:
        raise ValueError(f"{name}: missing rows {sorted(missing)}")
    checks = [
        (total, values[STATED_CIT] + values[NOT_STATED_CIT], "total"),
        (values[STATED_CIT], values[RUSSIAN_CITIZENS] + values[FOREIGN] + values[STATELESS], "stated"),
        (values[FOREIGN], values[CIS] + values[OTHER_COUNTRIES] + values[COUNTRY_NOT_STATED], "foreign"),
        (values[CIS], sum(v for _, v in countries[CIS]), "CIS"),
        (values[OTHER_COUNTRIES], sum(v for _, v in countries[OTHER_COUNTRIES]), "other countries"),
    ]
    for want, got, what in checks:
        if want != got:
            raise ValueError(f"{name}: {what} {want} != sum {got}")
    items = [(RUSSIAN_CITIZENS, values[RUSSIAN_CITIZENS])] + countries[CIS] + countries[OTHER_COUNTRIES]
    items += [(COUNTRY_NOT_STATED, values[COUNTRY_NOT_STATED]), (STATELESS, values[STATELESS]),
              (NOT_STATED_CIT, values[NOT_STATED_CIT])]
    names = [n for n, _ in items]
    if len(set(names)) != len(names):
        raise ValueError(f"{name}: duplicate citizenship rows")
    return total, items


RUSSIA = "Российская Федерация"   # sheet / block of the whole Federation
DISTRICT_SUFFIX = "федеральный округ"


def russia_citizenship(blocks: dict[str, list[tuple[str, int]]]) -> tuple[int, list[tuple[str, int]]]:
    """Volume 4 Table 2 has no block for the whole Federation: the sum of its eight federal-district blocks, each
    a full partition with the same categories (checked), whose total the caller checks against the Federation's
    total population of Table 1."""
    parts = [parse_citizenship(k, v) for k, v in blocks.items() if k.endswith(DISTRICT_SUFFIX)]
    if len(parts) != 8 or len({tuple(n for n, _ in items) for _, items in parts}) != 1:
        raise ValueError("federal-district citizenship blocks: expected 8 with the same rows")
    names = [n for n, _ in parts[0][1]]
    return sum(t for t, _ in parts), [(n, sum(items[i][1] for _, items in parts)) for i, n in enumerate(names)]


def rows_for(code: str, layer: str, variable: str, total: int, items: list[tuple[str, int]]) -> list[dict]:
    level, version = (COUNTRY_LEVEL, COUNTRY_VERSION) if code == COUNTRY_ID else (LEVEL, BOUNDARY_VERSION)
    return [{"region_id": code, "level": level, "boundary_version": version, "year": YEAR,
             "layer": layer, "variable": variable, "category": cat, "value": float(v), "share": v / total,
             "source_id": SOURCE_ID} for cat, v in items if v > 0]


def main() -> int:
    for p in (NATIONALITY_XLSX, LANGUAGE_XLSX, CITIZENSHIP_XLSX):
        if not p.is_file():
            print(f"Missing {p}; run pipeline/download_rosstat_vpn2020.py first")
            return 1
    nat_sheets, lang_sheets = sheets(NATIONALITY_XLSX), sheets(LANGUAGE_XLSX)
    cit_blocks = citizenship_blocks(CITIZENSHIP_XLSX)
    rows = []
    # Russia as one unit at the Countries level (RUADM2017): the published whole-Federation sheet / block.
    for code, name in [(COUNTRY_ID, RUSSIA), *SUBJECTS.items()]:
        lang_name = LANGUAGE_SHEET.get(name, name)
        if name not in nat_sheets or lang_name not in lang_sheets:
            raise ValueError(f"{code}: sheet {name!r} not found")
        total, nat = parse_nationality(nat_sheets[name])
        lang_total, lang = parse_language(lang_sheets[lang_name])
        if lang_total != total:
            raise ValueError(f"{code}: mother-tongue base {lang_total} != total population {total}")
        rows += rows_for(code, "culture", "ethnicity", total, nat)
        rows += rows_for(code, "language", "mother_tongue", total, lang)
        if code == COUNTRY_ID:
            cit_total, cit = russia_citizenship(cit_blocks)
            if cit_total != total:
                raise ValueError(f"{code}: citizenship total {cit_total} != total population {total}")
            rows += rows_for(code, "culture", "citizenship_country", total, cit)
            continue
        cit_name = CITIZENSHIP_ROW.get(name, name)
        if cit_name not in cit_blocks:
            raise ValueError(f"{code}: citizenship block {cit_name!r} not found")
        cit_total, cit = parse_citizenship(cit_name, cit_blocks[cit_name])
        if cit_total != total:
            raise ValueError(f"{code}: citizenship total {cit_total} != total population {total}")
        rows += rows_for(code, "culture", "citizenship_country", total, cit)
    df = pd.DataFrame(rows, columns=schema.COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} subjects)")
    for var, g in df.groupby("variable"):
        print(f"  {var}: {g['category'].nunique()} categories")
    return 0


if __name__ == "__main__":
    sys.exit(main())
