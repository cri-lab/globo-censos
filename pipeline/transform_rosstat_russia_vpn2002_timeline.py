"""Russia, All-Russian Population Census 2002 (VPN-2002; Volume 4) -> common format, by federal subject.

Timeline source (older year) of russia/rosstat_vpn2020, after russia/rosstat_vpn2010_timeline. Files: see
data/raw/russia/rosstat_vpn2002_timeline/SOURCE.md.
  TOM_04_03.xls    Table 3  «Население по национальности и владению русским языком по субъектам РФ», column
                            «Численность лиц соответствующей национальности» -> culture/ethnicity
  TOM_04_2_08.xls  Table 15 «Население по гражданству и возрастным группам по субъектам РФ», column «Всего»
                            -> culture/citizenship_country
  TOM_04_01.xls    Table 1  «Национальный состав населения»: its national total, checked against the sum of
                            all subjects of Table 3 (and of Table 15), and its nationalities: Russia as one unit at
                            the Countries level (RUADM2017 / NUTS0 / "RU", user request 2026-12-07; citizenship of
                            the whole Federation is not in these files: 'no data').
No language variable: the 2002 census asked which languages a person speaks (multiple answers), not a mother
tongue (2010's «родной язык»), so no published table partitions the population by language.

Geography: the federal subjects of European Russia of the 2010/2020 layer (pipeline/transform_boundaries_russia_
subjects.py, data/boundaries/RUSUBJ2017, ISO 3166-2 codes). A 2002 unit is used only where its territory is the
map's subject (rule: never split, never subtract):
  - RU-PER (Perm Krai, formed 2005 by merging Perm Oblast and the Komi-Permyak AO): the 2002 row «Пермская
    область» includes the okrug (published inside it, and on its own below it), i.e. exactly Perm Krai's territory.
  - RU-ARK (Arkhangelsk Oblast without the Nenets AO on the map): 2002 publishes the oblast including the okrug and
    the okrug on its own (RU-NEN), not the oblast without it -> `no data` (nothing subtracted), as in 2010.
  - RU-MOW, RU-MOS: Moscow was enlarged on 1 July 2012 at the expense of Moscow Oblast. The map uses the
    boundaries after 2012 (the 2010 source reads Rosstat's recalculation in those boundaries); no such
    recalculation exists for 2002, so both are `no data`.
  - RU-KHM, RU-YAN, RU-NEN: published on their own (inside Tyumen / Arkhangelsk oblasts) -> read directly.
  Crimea and Sevastopol are not in the layer (nor in the 2002 census).

Partitions (rule 3: categories as published, nothing estimated or redistributed; every sum checked):
  - nationality (Table 3): each subject block = a bold header row with the total, then one row per nationality one
    indent level deeper, ending with «Лица других национальностей (не перечисленных выше)» and «Лица, не
    указавшие национальность в переписном листе»; the rows of that level add up to the total (checked). Rows one
    level deeper still are sub-groups already counted in the nationality above them (e.g. «Казаки» under
    «Русские») and are not read. Names are kept as printed (2002 spelling, e.g. «Евреи горские», «Татары
    крымские»), whitespace collapsed.
  - citizenship (Table 15, column «Всего»): total («Все население», or «Городское население» for the wholly urban
    Moscow and St Petersburg) = граждане России (dual citizens included; «из них имеющие два гражданства» is a
    subset, not read) + иностранные граждане + без гражданства + гражданство не указано; иностранные граждане =
    стран СНГ + других стран мира; стран СНГ = its listed countries (checked). Under «других стран мира» Rosstat
    lists only a selection of countries: the rest of that published group, its total minus the listed countries
    (an exact difference of two published figures of the same table, never negative), is written as
    «других стран мира (не перечисленных отдельно)» (OTHER_REST), like the "not listed separately" residuals of
    other sources. Categories: граждане России, every country (genitive, as printed), OTHER_REST, без
    гражданства, гражданство не указано; the group subtotals are dropped. The Table 15 total of every subject is
    checked against Table 3.
Categories with zero persons are not written.
English labels (sidecar): only those already reviewed for the same Russian label (case-insensitive) in
russia/rosstat_vpn2010_timeline or russia/rosstat_vpn2020 (config/categories.yaml, status ok) or in the 2010
sidecar; every other label is left for review (build_categories.py marks it needs_review).

Year 2002 (reference date 9 October 2002).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_rosstat_russia_vpn2002_timeline.py [--out-dir DIR]
Writes  <out-dir>/russia_rosstat_vpn2002_timeline.csv and its .labels_en.json sidecar (default out-dir:
        data/processed).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd
import xlrd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_russia_subjects import (BOUNDARY_VERSION, COUNTRY_ID, COUNTRY_LEVEL,  # noqa: E402
                                                  COUNTRY_VERSION, LEVEL, SUBJECTS)

SOURCE_ID = "russia/rosstat_vpn2002_timeline"
NAME = "russia_rosstat_vpn2002_timeline"
LABEL_SOURCES = ("russia/rosstat_vpn2010_timeline", "russia/rosstat_vpn2020")
LABEL_SIDECAR = schema.PROCESSED_DIR / "russia_rosstat_vpn2010_timeline.labels_en.json"
RAW = schema.RAW_DIR / "russia" / "rosstat_vpn2002_timeline"
NAT_RF, NAT, CIT = RAW / "TOM_04_01.xls", RAW / "TOM_04_03.xls", RAW / "TOM_04_2_08.xls"
RAW_FILES = (NAT_RF, NAT, CIT)
YEAR = 2002

# ISO code -> subject label as printed in the 2002 tables, where it differs from the 2020 sheet name.
NAME_2002 = {"RU-SE": "Республика Северная Осетия - Алания", "RU-KHM": "Ханты-Мансийский автономный округ - Югра",
             "RU-YAN": "Ямало-Ненецкий автономный округ", "RU-PER": "Пермская область"}
# Map subjects whose territory is not a 2002 unit (see the module docstring): written as 'no data'.
NOT_PUBLISHED = {"RU-ARK", "RU-MOW", "RU-MOS"}
VARIABLES = (("culture", "ethnicity"), ("culture", "citizenship_country"))

ALL_POPULATION = "Все население"
OTHER_NAT = "Лица других национальностей (не перечисленных выше)"
NOT_STATED_NAT = "Лица, не указавшие национальность в переписном листе"
TOTAL_ROWS = {"Все население", "Городское население", "Сельское население"}
RUSSIAN_CITIZENS, FOREIGN = "граждане России", "иностранные граждане"
STATELESS, NOT_STATED_CIT = "без гражданства", "гражданство не указано"
CIS, OTHER = "стран СНГ", "других стран мира"
OTHER_REST = "других стран мира (не перечисленных отдельно)"
SKIPPED_CIT = {"в том числе:", "из них имеющие два гражданства", "из них имеющие гражданство:"}


def clean(value) -> str:
    return " ".join(str(value).split())


def key(name: str) -> str:
    """Subject names compared with dashes normalised (the tables mix «–» and «-»)."""
    return clean(name).replace("–", "-").replace("—", "-")


def number(value) -> int:
    if isinstance(value, str) and value.strip() in {"-", "–", "—"}:
        return 0
    if isinstance(value, float):
        if value != int(value):
            raise ValueError(f"non-integer cell {value!r}")
        return int(value)
    raise ValueError(f"unexpected cell {value!r}")


def empty(value) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def rows(path: Path):
    """(label, indent, bold, first figure) of every non-empty row of the first sheet."""
    book = xlrd.open_workbook(str(path), formatting_info=True)
    ws = book.sheet_by_index(0)
    for r in range(ws.nrows):
        label, val = ws.cell_value(r, 0), ws.cell_value(r, 1)
        if empty(label) and empty(val):
            continue
        if empty(label) and isinstance(val, str):
            continue            # column headings
        if empty(label):
            raise ValueError(f"{path.name} row {r + 1}: figure without a label")
        xf = book.xf_list[ws.cell_xf_index(r, 0)]
        yield clean(label), int(xf.alignment.indent_level), bool(book.font_list[xf.font_index].bold), val


def national_nationality(subject_labels: set[str], path: Path = NAT_RF) -> tuple[int, list[tuple[str, int]]]:
    """Russia as a whole from Table 1: every nationality at the top indent (deeper rows are sub-groups counted in
    the nationality above them), sum checked against «Все население». Table 1 prints each nationality with its
    parenthesised self-designations; the label used is the one Table 3 prints for the same nationality (matched on
    the text before the first parenthesis, one-to-one), so that the country and its subjects share categories."""
    total, items = None, []
    for label, indent, _, val in rows(path):
        if label == ALL_POPULATION:
            total = number(val)
        elif total is not None and indent == 0:
            items.append((label, number(val)))
    stem = lambda x: x.split(" (")[0]  # noqa: E731
    by_stem = {stem(c): c for c in subject_labels}
    if len(by_stem) != len(subject_labels) or total is None:
        raise ValueError(f"{path.name}: Table 3 labels are not one-to-one on their stems")
    out = [(by_stem[stem(n)], v) for n, v in items]
    if sum(v for _, v in out) != total or len({n for n, _ in out}) != len(out):
        raise ValueError(f"{path.name}: nationalities do not add up to the total or repeat")
    return total, out


def national_total(path: Path = NAT_RF) -> int:
    for label, _, _, val in rows(path):
        if label == ALL_POPULATION:
            return number(val)
    raise ValueError(f"{path.name}: no «{ALL_POPULATION}» row")


# ---------------------------------------------------------------- Table 3: nationality
def nationality_blocks(path: Path = NAT) -> dict[str, tuple[int, int, list[tuple[str, int]]]]:
    """{subject key: (header indent, total, [(nationality, persons), ...])} with every sum checked."""
    blocks: dict[str, tuple[int, int, list[tuple[str, int]]]] = {}
    cur = None

    def close():
        if cur is None:
            return
        name, total, items = cur["name"], cur["total"], cur["items"]
        if sum(v for _, v in items) != total:
            raise ValueError(f"{name}: nationalities sum {sum(v for _, v in items)} != total {total}")
        if not items or items[-1][0] != NOT_STATED_NAT or items[-2][0] != OTHER_NAT:
            raise ValueError(f"{name}: block does not end with the other / not-stated rows")
        names = [n for n, _ in items]
        if len(set(names)) != len(names):
            raise ValueError(f"{name}: duplicate nationality labels")
        if key(name) in blocks:
            raise ValueError(f"{path.name}: subject {name} twice")
        blocks[key(name)] = (cur["base"], total, items)

    for label, indent, bold, val in rows(path):
        if bold:
            if empty(val):          # title, column headers, federal districts
                close()
                cur = None
                continue
            close()
            cur = {"name": label, "total": number(val), "base": indent, "items": []}
        elif cur is None:
            raise ValueError(f"{path.name}: row outside a block: {label!r}")
        elif indent == cur["base"] + 1:
            cur["items"].append((label, number(val)))
        elif indent <= cur["base"]:
            raise ValueError(f"{cur['name']}: unexpected row {label!r} (indent {indent})")
        # deeper rows: sub-groups counted in the nationality above them
    close()
    return blocks


# ---------------------------------------------------------------- Table 15: citizenship
def citizenship_blocks(path: Path = CIT) -> dict[str, tuple[int, list[tuple[str, int]]]]:
    """{subject key: (total, [(category, persons), ...])} with every sum checked."""
    raw: dict[str, list[tuple[str, int, object]]] = {}
    name = None
    for label, indent, bold, val in rows(path):
        if bold and empty(val):
            name = None if "федеральный округ" in label or re.match(r"\d+\.", label) else label
            if name is not None:
                if key(name) in raw:
                    raise ValueError(f"{path.name}: subject {name} twice")
                raw[key(name)] = []
        elif name is not None:
            raw[key(name)].append((label, indent, val))
    return {k: parse_citizenship(k, body) for k, body in raw.items()}


def parse_citizenship(name: str, body: list[tuple[str, int, object]]) -> tuple[int, list[tuple[str, int]]]:
    if not body or body[0][0] not in TOTAL_ROWS:
        raise ValueError(f"{name}: block does not start with a population row")
    total = number(body[0][2])
    values: dict[str, int] = {}
    members: dict[str, list[tuple[str, int]]] = {CIS: [], OTHER: []}
    group = None
    for label, _, val in body[1:]:
        if label in SKIPPED_CIT:
            continue
        if label in (RUSSIAN_CITIZENS, FOREIGN, STATELESS, NOT_STATED_CIT):
            values[label] = number(val)
            group = None
        elif label in members:
            values[label] = number(val)
            group = label
        elif group is not None:
            members[group].append((label, number(val)))
        else:
            raise ValueError(f"{name}: unexpected row {label!r}")
    for opt in (FOREIGN, CIS, OTHER, STATELESS, NOT_STATED_CIT):
        values.setdefault(opt, 0)       # a group with nobody may be left out of a block
    if RUSSIAN_CITIZENS not in values:
        raise ValueError(f"{name}: no «{RUSSIAN_CITIZENS}» row")
    rest = values[OTHER] - sum(v for _, v in members[OTHER])
    checks = [(total, values[RUSSIAN_CITIZENS] + values[FOREIGN] + values[STATELESS] + values[NOT_STATED_CIT],
               "total"),
              (values[FOREIGN], values[CIS] + values[OTHER], "foreign"),
              (values[CIS], sum(v for _, v in members[CIS]), CIS)]
    for want, got, what in checks:
        if want != got:
            raise ValueError(f"{name}: {what} {want} != sum {got}")
    if rest < 0:
        raise ValueError(f"{name}: listed countries exceed «{OTHER}»")
    items = [(RUSSIAN_CITIZENS, values[RUSSIAN_CITIZENS])] + members[CIS] + members[OTHER]
    items += [(OTHER_REST, rest), (STATELESS, values[STATELESS]), (NOT_STATED_CIT, values[NOT_STATED_CIT])]
    names = [n for n, _ in items]
    if len(set(names)) != len(names):
        raise ValueError(f"{name}: duplicate citizenship rows")
    return total, items


# ---------------------------------------------------------------- assembly
def have_raw() -> bool:
    return all(p.is_file() for p in RAW_FILES)


def english_labels(df: pd.DataFrame) -> dict[str, dict[str, str]]:
    """Reviewed English labels of the 2010/2020 sources for the same Russian label (case-insensitive)."""
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8")) or {}
    known: dict[str, dict[str, str]] = {}
    for src in LABEL_SOURCES:
        for var, entries in (cats.get(src) or {}).items():
            for e in entries:
                if e.get("status") == "ok" and e.get("en"):
                    known.setdefault(var, {}).setdefault(clean(e["original"]).casefold(), e["en"])
    if LABEL_SIDECAR.is_file():
        for var, m in json.loads(LABEL_SIDECAR.read_text(encoding="utf-8")).items():
            for orig, en in m.items():
                known.setdefault(var, {}).setdefault(clean(orig).casefold(), en)
    labels: dict[str, dict[str, str]] = {}
    for var in df["variable"].unique():
        for cat in sorted(set(df.loc[df["variable"] == var, "category"]) - {schema.NO_DATA_CATEGORY}):
            en = known.get(var, {}).get(cat.casefold())
            if en:
                labels.setdefault(var, {})[cat] = en
    return labels


def transform() -> tuple[pd.DataFrame, dict]:
    if not have_raw():
        raise FileNotFoundError(f"raw files missing in {RAW}; run pipeline/download_rosstat_russia_vpn2002_timeline.py")
    nat, cit = nationality_blocks(), citizenship_blocks()
    rf = national_total()
    # Every subject of Russia = the bold blocks at the shallowest indent (autonomous okrugs are nested inside).
    top = min(b for b, _, _ in nat.values())
    nat_sum = sum(t for b, t, _ in nat.values() if b == top)
    if nat_sum != rf:
        raise ValueError(f"Table 3: subjects add up to {nat_sum}, Table 1 publishes {rf}")
    if set(cit) != set(nat):
        raise ValueError(f"subjects differ between Table 3 and Table 15: {sorted(set(cit) ^ set(nat))}")
    for k, (_, total, _) in nat.items():
        if cit[k][0] != total:
            raise ValueError(f"{k}: Table 15 total {cit[k][0]} != Table 3 total {total}")
    print(f"  Table 3: {sum(b == top for b, _, _ in nat.values())} subjects, sum {nat_sum} = Table 1 total {rf}")

    rows_out: list[dict] = []

    def add(code: str, layer: str, variable: str, total: int, items: list[tuple[str, int]]) -> None:
        rows_out.extend({"region_id": code, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": YEAR,
                         "layer": layer, "variable": variable, "category": c, "value": float(v),
                         "share": v / total, "source_id": SOURCE_ID} for c, v in items if v > 0)

    for code, name in SUBJECTS.items():
        if code in NOT_PUBLISHED:
            continue
        k = key(NAME_2002.get(code, name))
        if k not in nat:
            raise ValueError(f"{code}: {k!r} not found in Table 3")
        _, total, nat_items = nat[k]
        cit_total, cit_items = cit[k]
        add(code, "culture", "ethnicity", total, nat_items)
        add(code, "culture", "citizenship_country", cit_total, cit_items)
    for code in sorted(NOT_PUBLISHED):
        rows_out.extend({"region_id": code, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": YEAR,
                         "layer": layer, "variable": variable, "category": schema.NO_DATA_CATEGORY, "value": None,
                         "share": None, "source_id": SOURCE_ID} for layer, variable in VARIABLES)
    # Russia as one unit at the Countries level (RUADM2017): nationality from Table 1; no published whole-Federation
    # citizenship in the files used, so 'no data'.
    rf_total, rf_items = national_nationality({c for _, _, items in nat.values() for c, _ in items})
    rows_out.extend({"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION, "year": YEAR,
                     "layer": "culture", "variable": "ethnicity", "category": c, "value": float(v),
                     "share": v / rf_total, "source_id": SOURCE_ID} for c, v in rf_items if v > 0)
    rows_out.append({"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION, "year": YEAR,
                     "layer": "culture", "variable": "citizenship_country", "category": schema.NO_DATA_CATEGORY,
                     "value": None, "share": None, "source_id": SOURCE_ID})
    df = schema.coerce(pd.DataFrame(rows_out, columns=schema.COLUMNS))
    labels = english_labels(df)
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var, g in data.groupby("variable"):
        print(f"  {var}: {g['region_id'].nunique()} subjects, {g['category'].nunique()} categories, "
              f"{len(labels.get(var, {}))} English labels reused")
    return df, labels


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args()
    if not have_raw():
        print(f"Missing raw files in {RAW}; run pipeline/download_rosstat_russia_vpn2002_timeline.py first")
        return 1
    df, labels = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"{NAME}.csv"
    df.to_csv(out, index=False)
    (args.out_dir / f"{NAME}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {out} ({len(df)} rows, {df['region_id'].nunique()} subjects)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
