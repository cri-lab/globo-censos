"""North Macedonia 2002 Census (State Statistical Office) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/severna_makedonija/makstat_census2002_timeline/   (download_makstat_north_macedonia_census2002_timeline.py)
Writes  data/processed/severna_makedonija_makstat_census2002_timeline.csv and the .labels_en.json sidecar

Variables and geography (year 2002, census moment 31 October 2002):
- culture/ethnicity — MakStat PxWeb table 03 (2002 census recalculated to the 84 municipalities of the 2004
  territorial organisation, Book XIII). Categories = Macedonian (Cyrillic) labels of the `mk` table, English labels =
  same position in the `en` table (checked: same figures). The rows "Вкупно" (Republic) and "Скопје" (City of
  Skopje, = its 10 municipalities, checked) are aggregates. Written to:
    * LAU 2024: today's 80 municipalities. 79 have the same territory as in 2004 (matched by Macedonian name, exact,
      except three spelling variants listed in SPELLING: Дебарца/Дебрца, Маврово и Ростуша/Ростуше, Чучер Сандево);
      Kičevo absorbed Drugovo, Zajas, Oslomej and Vraneštica in 2013, so today's Kičevo = the exact sum of those five
      2004 municipalities. Checked with the SSO's own population estimates based on the 2002 census: for every year
      published for both divisions, Kičevo of the 80-municipality table equals the sum of the five in the
      84-municipality table (the estimates are used for this check only).
    * NUTS3 (8 statistical regions) = sum of the LAU units with Eurostat's LAU 2024 -> NUTS 2024 table, as for 2021.
    * NUTS0 MK and NUTS2 MK00 = Republic row (checked: = sum of the 84 municipalities, category by category).
- language/mother_tongue and religion/religion — Book X, Tables 3 and 4, Republic row (sex = total). Only national:
  Book X gives the 1996 municipalities and their settlements, and no official settlement -> 2004 municipality
  correspondence was found, so no figure below the country is written (nothing is split or re-assigned).
- culture/citizenship — Book IX, Table 13 (ethnic affiliation and citizenship), Republic row, column "Total". National
  only, for the same reason.
The book labels are printed in the legacy MAC C fonts (Latin codes drawn as Cyrillic letters); they are read from
the PDF text (`pdftotext -table`) and decoded with the MAC C code table (DECODE). The column headers are split over
two lines with a hyphen ("make-" / "donski"): the pieces of a column are joined and the hyphen dropped. Check of the
decoding: Book X Table 2 (ethnicity) headers decode to exactly the Cyrillic labels of the PxWeb `mk` table, and its
Republic row equals the PxWeb Republic row. English labels = the English header / row label of the same book.
Every partition adds up exactly to its published total (checked); no residual is hidden in 2002 (categories
"останати" / "Other" are published). The national ethnicity row is also checked against Book IX Table 13.
Every NUTS0/2/3 region (all variables) and every LAU 2024 unit (ethnicity) without a figure gets 'no data'.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "severna_makedonija/makstat_census2002_timeline"
RAW = schema.RAW_DIR / "severna_makedonija" / "makstat_census2002_timeline"
OUT = schema.PROCESSED_DIR / "severna_makedonija_makstat_census2002_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "severna_makedonija_makstat_census2002_timeline.labels_en.json"
YEAR = 2002
VERSION = "NUTS2024"
LAU_VERSION = "LAU2024"
COUNTRY = {"MK": "NUTS0", "MK00": "NUTS2"}
GAP_LEVELS = ("NUTS0", "NUTS2", "NUTS3")
AGGREGATES = ("Вкупно", "Скопје")                      # Republic, City of Skopje
SKOPJE_PARTS = 10
# today's municipality (LAU 2024 name) -> the 2004 municipalities merged into it in 2013 (Macedonian / English names)
MERGED_2013 = {"Кичево": ("Кичево", "Другово", "Зајас", "Осломеј", "Вранештица")}
MERGED_2013_EN = {"Kichevo": ("Kichevo", "Drugovo", "Zajas", "Oslomej", "Vraneshtica")}
# 2004 municipalities spelt differently in the 2002 table and in GISCO LAU 2024 (same municipality, territory unchanged
# since 2004): PxWeb name -> LAU 2024 name
SPELLING = {"Дебарца": "Дебрца", "Маврово и Ростуша": "Маврово и Ростуше", "Чучер Сандево": "Чучер - Сандево"}

# MAC C legacy font: Latin code -> Cyrillic letter drawn (Macedonian alphabet).
DECODE = str.maketrans(
    "abvgdezijklmnoprstufhcABVGDEZIJKLMNOPRSTUFHC`~{}|qwxy@^[]\\QWXY",
    "абвгдезијклмнопрстуфхцАБВГДЕЗИЈКЛМНОПРСТУФХЦжчшќѓљњџѕЖЧШЌЃЉЊЏЅ")
NUM = re.compile(r"\d+|-")
# Dated official English labels of 2002 replaced by today's usual names (QUESTIONS.md Q90.2, approved 2026-12-06):
# variable -> {Macedonian category: (English label published in 2002, English label shown)}
APPROVED_ENGLISH = {
    "ethnicity": {"Роми": ("Rhomas", "Roma")},
    "mother_tongue": {"ромски": ("Rhoma", "Romani"), "бошњачки": ("Bosniac", "Bosniak")},
    "religion": {"муслимани (ислам)": ("Moslems (Islamic)", "Muslims (Islam)")},
    "citizenship": {"Државјанин на Република Македонија": ("Citizen of the Republic of Macedonia",
                                                            "Citizen of the Republic of Macedonia (now North Macedonia)")},
}
REPUBLIC_MK, REPUBLIC_EN = "Republika Makedonija", "Republic of Macedonia"


def clean(s) -> str:
    return " ".join(str(s).split())


def load(name: str) -> dict:
    return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8-sig"))


# --------------------------------------------------------------------------------------------- PxWeb (ethnicity)

def cube(js: dict) -> tuple[list[str], list[str], dict]:
    """JSON-stat 2 with two dimensions (area, category): (area labels, category labels, {(area, cat): value})."""
    if len(js["id"]) != 2:
        raise ValueError(f"unexpected dimensions {js['id']}")
    dims = []
    for d in js["id"]:
        cat = js["dimension"][d]["category"]
        dims.append([clean(cat["label"][c]) for c, _ in sorted(cat["index"].items(), key=lambda kv: kv[1])])
    areas, cats = dims
    vals = {(a, c): int(js["value"][i * len(cats) + j]) for i, a in enumerate(areas) for j, c in enumerate(cats)}
    return areas, cats, vals


def lau_units() -> tuple[dict[str, str], dict[str, str]]:
    """({Macedonian LAU name: LAU id}, {LAU id: NUTS3}) for North Macedonia's 80 LAU 2024 units."""
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    mk = cat[cat["country"] == "MK"]
    names = {clean(n): rid for n, rid in zip(mk["name"], mk["region_id"])}
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str).set_index("lau_id")["nuts3"]
    if len(names) != 80:
        raise ValueError(f"expected 80 North Macedonian LAU units, got {len(names)}")
    return names, {rid: corr[rid] for rid in names.values()}


def check_kicevo_merger() -> None:
    """Today's Kičevo = union of five 2004 municipalities: the SSO estimates (2002 census base) of the 80-municipality
    division equal the sum of the five in the 84-municipality division, for every year published for both."""
    tabs = {}
    for name in ("est_ops84", "est_ops80"):
        js = load(name)
        dims = {d: js["dimension"][d]["category"] for d in js["id"]}
        mdim = next(d for d in js["id"] if d.startswith("Municipality"))
        ydim = next(d for d in js["id"] if d.startswith("Year"))
        if any(js["size"][i] != 1 for i, d in enumerate(js["id"]) if d not in (mdim, ydim)):
            raise ValueError(f"{name}: sex/age not fixed to one value")
        strides, s = {}, 1
        for d, n in zip(reversed(js["id"]), reversed(js["size"])):
            strides[d] = s
            s *= n
        tab = {}
        for mc, mi in dims[mdim]["index"].items():
            for yc, yi in dims[ydim]["index"].items():
                v = js["value"][mi * strides[mdim] + yi * strides[ydim]]
                tab[(clean(dims[mdim]["label"][mc]), dims[ydim]["label"][yc])] = v
        tabs[name] = tab
    (merged, parts), = MERGED_2013_EN.items()
    years = {y for (m, y), v in tabs["est_ops84"].items() if m in parts and v is not None}
    checked = 0
    for y in sorted(years):
        vals84 = [tabs["est_ops84"].get((p, y)) for p in parts]
        v80 = tabs["est_ops80"].get((merged, y))
        if None in vals84 or v80 is None:
            continue
        if sum(vals84) != v80:
            raise ValueError(f"Kičevo {y}: {v80} != sum of the five 2004 municipalities {vals84}")
        checked += 1
    if checked < 3:
        raise ValueError(f"Kičevo merger checked for only {checked} years")


def ethnicity_rows(labels: dict) -> tuple[list[dict], dict[str, int], dict[str, str]]:
    areas, cats, vals = cube(load("eth2002.mk"))
    areas_en, cats_en, vals_en = cube(load("eth2002.en"))
    if list(vals.values()) != list(vals_en.values()) or len(areas) != len(areas_en):
        raise ValueError("ethnicity: en and mk extracts differ")
    if cats[0] != "Вкупно" or cats_en[0] != "Total":
        raise ValueError(f"ethnicity: first category is not the total: {cats[0]} / {cats_en[0]}")
    total_cat, items = cats[0], cats[1:]
    for m, e in zip(items, cats_en[1:]):
        labels.setdefault("ethnicity", {})[m] = e

    def part(area: str) -> dict[str, int]:
        p = {c: vals[(area, c)] for c in items}
        if sum(p.values()) != vals[(area, total_cat)]:
            raise ValueError(f"ethnicity {area}: partition {sum(p.values())} != total {vals[(area, total_cat)]}")
        return p

    if areas[0] != AGGREGATES[0] or AGGREGATES[1] not in areas:
        raise ValueError(f"ethnicity: unexpected aggregate rows {areas[:3]}")
    munis = [a for a in areas if a not in AGGREGATES]
    if len(munis) != 84:
        raise ValueError(f"expected 84 municipalities of 2004, got {len(munis)}")
    republic = part(AGGREGATES[0])
    sk = areas.index(AGGREGATES[1])
    skopje_parts = areas[sk + 1: sk + 1 + SKOPJE_PARTS]
    if {c: sum(vals[(a, c)] for a in skopje_parts) for c in cats} != {c: vals[(AGGREGATES[1], c)] for c in cats}:
        raise ValueError("ethnicity: the City of Skopje row is not the sum of its 10 municipalities")
    if {c: sum(vals[(a, c)] for a in munis) for c in cats} != {c: vals[(AGGREGATES[0], c)] for c in cats}:
        raise ValueError("ethnicity: the 84 municipalities do not add up to the Republic row")

    lau_names, lau_nuts3 = lau_units()
    merged_from = {old: new for new, olds in MERGED_2013.items() for old in olds}
    by_lau: dict[str, dict[str, int]] = {}
    for a in munis:
        name = merged_from.get(a, SPELLING.get(a, a))
        if name not in lau_names:
            raise ValueError(f"2004 municipality without LAU 2024 match: {a}")
        acc = by_lau.setdefault(lau_names[name], {c: 0 for c in items})
        for c, v in part(a).items():
            acc[c] += v
    if set(by_lau) != set(lau_names.values()):
        raise ValueError(f"LAU units without 2002 data: {sorted(set(lau_names.values()) - set(by_lau))}")
    check_kicevo_merger()

    rows = []

    def emit(rid: str, level: str, bv: str, p: dict[str, int]) -> None:
        tot = sum(p.values())
        rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer="culture",
                         variable="ethnicity", category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                    for c, v in p.items() if v)

    by_nuts3: dict[str, dict[str, int]] = {}
    for rid, p in sorted(by_lau.items()):
        emit(rid, "LAU", LAU_VERSION, p)
        acc = by_nuts3.setdefault(lau_nuts3[rid], {c: 0 for c in items})
        for c, v in p.items():
            acc[c] += v
    for rid, p in sorted(by_nuts3.items()):
        emit(rid, "NUTS3", VERSION, p)
    for rid, level in COUNTRY.items():
        emit(rid, level, VERSION, republic)
    return rows, republic, dict(zip(items, cats_en[1:]))


# ------------------------------------------------------------------------------------------- books (PDF text)

def pages(book: str) -> list[str]:
    return (RAW / f"{book}.txt").read_text(encoding="utf-8").split("\f")


def numbers(line: str, start: int) -> list[tuple[int, int]]:
    """[(column offset, value)] of the number cells of `line` from offset `start` ('-' = 0)."""
    return [(m.start(), 0 if m.group() == "-" else int(m.group())) for m in NUM.finditer(line, start)]


def republic_page(book: str, table: str) -> tuple[list[str], int]:
    """(lines of the page, index of the Republic row) of the first page of `table` ('Tabela 3.') with that row."""
    for pg in pages(book):
        lines = pg.splitlines()
        if not any(clean(l).startswith(table) for l in lines[:8]):
            continue
        for i, l in enumerate(lines):
            if re.match(rf"^{REPUBLIC_MK}\s+\d", l):
                return lines, i
    raise ValueError(f"{book}: no Republic row for {table}")


def headers(lines: list[str], row: int, ncols: int, first_mk: str, first_en: str) -> tuple[list[str], list[str]]:
    """Macedonian and English column headers of a book table: the two lines starting with `first_mk` and the two
    starting with `first_en` above the Republic row. The first line has one word group per column (checked against
    the number of cells of the Republic row); each word group of the next non-empty line goes to the column whose first-line
    group starts nearest to it (within 3 characters)."""
    def find(word: str) -> int:
        idx = [i for i in range(row) if clean(lines[i]).split(" ")[0].lower() == word.lower()]
        if len(idx) != 1:
            raise ValueError(f"header line '{word}' found {len(idx)} times")
        return idx[0]

    def groups(line: str) -> list[tuple[int, str]]:
        return [(m.start(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", line)]

    out = []
    for word in (first_mk, first_en):
        i = find(word)
        anchors = groups(lines[i])
        if len(anchors) != ncols:
            raise ValueError(f"header '{lines[i].strip()}': {len(anchors)} groups for {ncols} columns")
        pieces = [[w] for _, w in anchors]
        second = next(l for l in lines[i + 1:row] if l.strip())
        for start, w in groups(second):
            k = min(range(ncols), key=lambda c: abs(anchors[c][0] - start))
            if abs(anchors[k][0] - start) > 3:
                raise ValueError(f"header word '{w}' not aligned with a column")
            pieces[k].append(w)
        joined = []
        for p in pieces:
            s = ""
            for w in p:
                s = s[:-1] + w if s.endswith("-") else (s + " " + w if s else w)
            joined.append(re.sub(r"(?<=[^\W\d_])-(?=[^\W\d_])", "", s))
        out.append(joined)
    return out[0], out[1]


def book_table(book: str, table: str, first_mk: str, first_en: str) -> tuple[dict[str, int], dict[str, str], int]:
    """({Cyrillic category: value}, {Cyrillic: English}, total) from the Republic row of a book table whose columns
    are total + categories."""
    lines, row = republic_page(book, table)
    line = lines[row]
    if not line.rstrip().endswith(REPUBLIC_EN):
        raise ValueError(f"{book} {table}: Republic row without its English label")
    cells = numbers(line[:line.rindex(REPUBLIC_EN)], len(REPUBLIC_MK))
    mk, en = headers(lines, row, len(cells), first_mk, first_en)
    if mk[0].lower() != "vkupno" or en[0] != "Total":
        raise ValueError(f"{book} {table}: first column is not the total: {mk[0]} / {en[0]}")
    total = cells[0][1]
    part = {m.translate(DECODE): v for m, (_, v) in zip(mk[1:], cells[1:])}
    if len(part) != len(cells) - 1 or sum(part.values()) != total:
        raise ValueError(f"{book} {table}: partition {sum(part.values())} != total {total}")
    return part, {m.translate(DECODE): e for m, e in zip(mk[1:], en[1:])}, total


def citizenship() -> tuple[dict[str, int], dict[str, str], int, list[int]]:
    """Book IX Table 13, Republic block: rows (multi-line labels, Macedonian left, English right) until the next area.
    Returns ({Cyrillic category: total-column value}, {Cyrillic: English}, total, ethnicity row of the Republic)."""
    lines, row = republic_page("knigaIX", "Tabela 13")
    head = lines[row]
    rep = [v for _, v in numbers(head[:head.rindex(REPUBLIC_EN)], len(REPUBLIC_MK))]
    total = rep[0]
    part, labels = {}, {}
    mk_acc: list[str] = []
    en_acc: list[str] = []
    for line in lines[row + 1:]:
        if not line.strip():
            continue
        m = re.search(r"\s{2,}(\d+|-)(\s+(\d+|-))*(\s{2,}|\s*$)", line)
        if m is None:
            # label-only line: Macedonian text from the left margin, English text after a wide gap
            left, _, right = (line.strip() + " ").partition("   ")
            if line[:1].isspace() and not left:
                right = line.strip()
            mk_acc.append(left.strip())
            en_acc.append(right.strip())
            continue
        label = line[:m.start()].strip()
        if not mk_acc and not label.startswith(("Dr`avjanin", "Bez")):
            break                                                          # next area (Skopje)
        mk_acc.append(label)
        en_acc.append(line[m.end():].strip())
        vals = [int(x) if x != "-" else 0 for x in m.group().split()]
        if len(vals) != len(rep):
            raise ValueError(f"citizenship: row with {len(vals)} cells, expected {len(rep)}")
        mk_label = clean(" ".join(x for x in mk_acc if x)).translate(DECODE)
        part[mk_label] = vals[0]
        labels[mk_label] = clean(" ".join(x for x in en_acc if x))
        mk_acc, en_acc = [], []
        if sum(part.values()) == total:
            break
    if sum(part.values()) != total:
        raise ValueError(f"citizenship: partition {sum(part.values())} != total {total}")
    return part, labels, total, rep


def national_rows(layer: str, variable: str, part: dict[str, int]) -> list[dict]:
    tot = sum(part.values())
    return [dict(region_id=rid, level=lv, boundary_version=VERSION, year=YEAR, layer=layer, variable=variable,
                 category=c, value=v, share=v / tot, source_id=SOURCE_ID)
            for rid, lv in COUNTRY.items() for c, v in part.items() if v]


def have_raw() -> bool:
    return all((RAW / f).is_file() for f in ("eth2002.mk.json", "eth2002.en.json", "est_ops84.json",
                                             "est_ops80.json", "knigaX.txt", "knigaIX.txt"))


def transform() -> tuple[pd.DataFrame, dict]:
    labels: dict = {}
    rows, republic, eth_en = ethnicity_rows(labels)
    # Check of the decoding and of the books against PxWeb: Book X Table 2 = PxWeb ethnicity (labels and figures).
    eth_x, eth_x_en, _ = book_table("knigaX", "Tabela 2.", "Vkupno", "Total")
    if eth_x != republic:
        raise ValueError(f"Book X ethnicity {eth_x} != PxWeb Republic row {republic}")
    tables = {"mother_tongue": ("language", book_table("knigaX", "Tabela 3.", "vkupno", "Total")),
              "religion": ("religion", book_table("knigaX", "Tabela 4.", "vkupno", "Total"))}
    cit, cit_en, cit_total, eth_ix = citizenship()
    if eth_ix != [sum(republic.values())] + list(republic.values()):
        raise ValueError(f"Book IX Table 13 ethnicity row {eth_ix} != PxWeb Republic row")
    tables["citizenship"] = ("culture", (cit, cit_en, cit_total))
    totals = {"ethnicity": sum(republic.values())}
    for variable, (layer, (part, en, total)) in tables.items():
        rows += national_rows(layer, variable, part)
        labels[variable] = en
        totals[variable] = total
    if len(set(totals.values())) != 1:
        raise ValueError(f"unexpected population bases: {totals}")
    covered = {(r["variable"], r["level"], r["region_id"]) for r in rows}
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    gaps = [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, layer in (("ethnicity", "culture"), ("mother_tongue", "language"),
                                    ("religion", "religion"), ("citizenship", "culture"))
            for bv, level, rid in zip(reg["boundary_version"], reg["level"], reg["region_id"])
            if (level in GAP_LEVELS or (level == "LAU" and variable == "ethnicity"))
            and (variable, level, rid) not in covered]
    print("totals", totals)
    for variable, names in APPROVED_ENGLISH.items():
        for mk, (published, shown) in names.items():
            if labels[variable].get(mk) != published:
                raise ValueError(f"{variable} {mk}: published English label is {labels[variable].get(mk)!r}")
            labels[variable][mk] = shown
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
