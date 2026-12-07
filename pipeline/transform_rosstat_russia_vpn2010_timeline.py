"""Russia, All-Russian Population Census 2010 (VPN-2010; Rosstat Volume 4) -> common format, by federal subject.

Timeline source (older year) of russia/rosstat_vpn2020. Files: see data/raw/russia/rosstat_vpn2010_timeline/SOURCE.md.
  pub-04-04.xlsx (+ _M)  Table 4 «Население по национальности и владению русским языком по субъектам РФ»
                         -> culture/ethnicity (nationality; column 1, all persons of the nationality)
  pub-04-09.rar  (+ _M)  Table 9 «Население наиболее многочисленных национальностей по родному языку по субъектам
                         РФ», one workbook per subject inside a RAR archive -> language/mother_tongue («родной язык»)
  pub-04-18.xlsx (+ _M)  Table 18 «Население по гражданству и возрастным группам по субъектам РФ», column «Всего»
                         -> culture/citizenship_country («гражданство»)
The "_M" files are Rosstat's recalculation of the census for Moscow and Moscow Oblast in their boundaries of
1 July 2012 (after the enlargement of Moscow), which are the boundaries of the map's layer: RU-MOW and RU-MOS are
read from them, every other subject from the main files.

Geography: the same federal subjects of European Russia and the same layer as the 2020 census
(pipeline/transform_boundaries_russia_subjects.py, data/boundaries/RUSUBJ2017, ISO 3166-2 codes). Arkhangelsk
Oblast (RU-ARK) is, on the map, the oblast without the Nenets Autonomous Okrug; these 2010 tables publish the
oblast including the okrug and the okrug on its own (RU-NEN), not the oblast without it, so RU-ARK is written as
`no data` for every variable (nothing is subtracted or estimated). Crimea and Sevastopol are not in the 2010 census.

Partitions (rule 3: categories as published, nothing estimated or redistributed; every sum checked):
  - nationality (Table 4): total = «Указавшие национальную принадлежность» + «Лица, в переписных листах которых не
    указана национальная принадлежность»; the stated part = every nationality one indent level below it, including
    «Указавшие другие ответы о национальной принадлежности (не перечисленные выше)». Rows one level deeper are
    sub-groups already counted in the nationality above them (e.g. «Казаки» under «Русские») and are not read.
    Labels span several rows of the sheet (wrapped text, the figure on the last row): they are joined. Names are
    kept as printed, including their own parenthesis («Якуты (саха)», «Эвены (ламуты)»).
  - mother tongue (Table 9): each subject's workbook has two population rows that together make up the whole
    population: «Указавшие национальную принадлежность» and «Лица, в переписных листах которых не указана
    национальная принадлежность» (the rows of the individual nationalities in between are subsets of the first and
    are not read). For each of the two rows: population = «Указавшие родной язык» + «Не указавшие родной язык», and
    «Указавшие родной язык» = the languages listed under «в том числе назвали родным языком» (Russian, the languages
    of the subject's most numerous nationalities, «другой язык»). Each category's value is the sum of its two
    published cells (people with and without a stated nationality: disjoint groups, the sum is exact); the base is
    checked against the Table 4 total. Column headers carry typesetting hyphens («украин-\\nский»): they are removed,
    except after the first part of a compound name («кабардино-», «карачаево-», «коми-», «мокша-», «эрзя-»).
  - citizenship (Table 18, column «Всего»): total = «Указавшие гражданство» + «Не указавшие гражданство»; stated =
    «граждане России» (dual citizens included; the «из них имеющие два гражданства» row is a subset, not read) +
    «иностранные граждане» + «Без гражданства»; foreign = «стран СНГ» + «стран Европы» + «стран Азии» + «стран
    Америки» + «стран Африки» + «прочих стран мира»; each of the first four = its countries + its «других стран …»
    residual. Categories: граждане России, every country (genitive, as printed), the «других стран …» residuals,
    стран Африки, прочих стран мира, Без гражданства, Не указавшие гражданство; the group subtotals are dropped.
    The Table 18 total is checked against the Table 4 total.
`category` = the label as printed by Rosstat, whitespace collapsed. Categories with zero persons are not written.
English labels (sidecar): only those already reviewed for the same Russian label in russia/rosstat_vpn2020
(config/categories.yaml; for mother tongues, whose 2010 headers are lower-case, ignoring case); every other label is
left for review (build_categories.py marks it needs_review).

The RAR archives are read with 7-Zip (7z.exe on PATH or in Program Files), member by member to memory.
Year 2010 (reference date 14 October 2010).

Writes data/processed/russia_rosstat_vpn2010_timeline.csv and its .labels_en.json sidecar.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

import openpyxl
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_russia_subjects import (BOUNDARY_VERSION, COUNTRY_ID, COUNTRY_LEVEL,  # noqa: E402
                                                  COUNTRY_VERSION, LEVEL, SUBJECTS)

SOURCE_ID = "russia/rosstat_vpn2010_timeline"
LABEL_SOURCE = "russia/rosstat_vpn2020"   # reviewed English labels reused for identical Russian labels
RAW = schema.RAW_DIR / "russia" / "rosstat_vpn2010_timeline"
NAT, NAT_M = RAW / "pub-04-04.xlsx", RAW / "pub-04-04_M.xlsx"
LANG, LANG_M = RAW / "pub-04-09.rar", RAW / "pub-04-09_M.rar"
CIT, CIT_M = RAW / "pub-04-18.xlsx", RAW / "pub-04-18_M.xlsx"
RAW_FILES = (NAT, NAT_M, LANG, LANG_M, CIT, CIT_M)
OUT = schema.PROCESSED_DIR / "russia_rosstat_vpn2010_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "russia_rosstat_vpn2010_timeline.labels_en.json"
YEAR = 2010

# ISO code -> subject label as printed in the 2010 tables, where it differs from the 2020 sheet name.
NAME_2010 = {"RU-SE": "Республика Северная Осетия - Алания", "RU-KHM": "Ханты-Мансийский автономный округ - Югра",
             "RU-YAN": "Ямало-Ненецкий автономный округ"}
NOT_PUBLISHED = {"RU-ARK"}          # oblast without the Nenets AO: not published in these tables
FROM_M = {"RU-MOW", "RU-MOS"}       # read from the _M files (boundaries of 1 July 2012)

STATED_NAT = "Указавшие национальную принадлежность"
NOT_STATED_NAT = "Лица, в переписных листах которых не указана национальная принадлежность"
STATED_LANG, NOT_STATED_LANG = "Указавшие родной язык", "Не указавшие родной язык"
KEEP_HYPHEN = {"кабардино", "карачаево", "коми", "мокша", "эрзя"}
STATED_CIT, NOT_STATED_CIT = "Указавшие гражданство", "Не указавшие гражданство"
RUSSIAN_CITIZENS, FOREIGN, STATELESS = "граждане России", "иностранные граждане", "Без гражданства"
GROUPS = ("стран СНГ", "стран Европы", "стран Азии", "стран Америки")
FOREIGN_LEAVES = ("стран Африки", "прочих стран мира")
SKIPPED_CIT = {"в том числе:", "из них имеющие два гражданства", "из них имеющие гражданство:"}


def clean(value) -> str:
    return " ".join(str(value).split())


def key(name: str) -> str:
    """Subject names compared with dashes normalised (the tables mix «–» and «-»)."""
    return clean(name).replace("–", "-").replace("—", "-")


def number(value) -> int:
    if isinstance(value, str) and value.strip() in {"-", "–", "—"}:
        return 0
    if isinstance(value, bool) or value is None:
        raise ValueError(f"unexpected cell {value!r}")
    if isinstance(value, (int, float)):
        if value != int(value):
            raise ValueError(f"non-integer cell {value!r}")
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value)
    raise ValueError(f"unexpected cell {value!r}")


def empty(value) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def workbook(source) -> openpyxl.Workbook:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return openpyxl.load_workbook(source, data_only=True)


# ---------------------------------------------------------------- Table 4: nationality
def logical_rows(ws):
    """(label, indent, bold, value) with wrapped labels joined (the figure is on the label's last row)."""
    buf: list[str] = []
    for row in ws.iter_rows(min_row=6, min_col=3, max_col=4):
        cell, val = row[0], row[1].value
        if empty(cell.value) and empty(val):
            continue
        if not empty(cell.value):
            buf.append(str(cell.value))
        if empty(val):
            continue
        yield clean(" ".join(buf)), int(cell.alignment.indent or 0), bool(cell.font.b), val
        buf = []


def nationality_blocks(path: Path) -> dict[str, tuple[int, list[tuple[str, int]]]]:
    """{subject key: (total, [(nationality, persons), ..., (not stated, persons)])} with every sum checked."""
    blocks: dict[str, tuple[int, list[tuple[str, int]]]] = {}
    cur = None
    for label, indent, bold, val in logical_rows(workbook(path).worksheets[0]):
        if label == STATED_NAT:
            if cur is None or cur["stated"] is not None or indent != cur["base"]:
                raise ValueError(f"{path.name}: unexpected stated row near {cur and cur['name']}")
            cur["stated"] = number(val)
        elif label == NOT_STATED_NAT:
            if cur is None or cur["stated"] is None or indent != cur["base"]:
                raise ValueError(f"{path.name}: unexpected not-stated row near {cur and cur['name']}")
            name, total, stated, not_stated, items = (cur["name"], cur["total"], cur["stated"], number(val),
                                                      cur["items"])
            if total != stated + not_stated:
                raise ValueError(f"{name}: total {total} != stated {stated} + not stated {not_stated}")
            if sum(v for _, v in items) != stated:
                raise ValueError(f"{name}: nationalities sum {sum(v for _, v in items)} != stated {stated}")
            names = [n for n, _ in items]
            if len(set(names)) != len(names):
                raise ValueError(f"{name}: duplicate nationality labels")
            if key(name) in blocks:
                raise ValueError(f"{path.name}: subject {name} twice")
            blocks[key(name)] = (total, items + [(NOT_STATED_NAT, not_stated)])
            cur = None
        elif bold:
            if cur is not None:
                raise ValueError(f"{path.name}: block {cur['name']} not closed before {label}")
            name = re.sub(r"^.*?федеральный округ\s+", "", label)
            cur = {"name": name, "total": number(val), "base": indent, "stated": None, "items": []}
        elif cur is not None and cur["stated"] is not None:
            if indent == cur["base"] + 1:
                cur["items"].append((label, number(val)))
            elif indent < cur["base"] + 1:
                raise ValueError(f"{cur['name']}: unexpected row {label!r} (indent {indent})")
            # deeper rows: sub-groups counted in the nationality above them
        else:
            raise ValueError(f"{path.name}: row outside a block: {label!r}")
    if cur is not None:
        raise ValueError(f"{path.name}: last block {cur['name']} not closed")
    return blocks


# ---------------------------------------------------------------- Table 9: mother tongue
def seven_zip() -> str:
    for cand in (shutil.which("7z"), shutil.which("7za"),
                 os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "7-Zip", "7z.exe"),
                 os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "7-Zip", "7z.exe")):
        if cand and os.path.isfile(cand):
            return cand
    raise FileNotFoundError("7-Zip (7z.exe) is needed to read the RAR archives of Table 9")


def rar_members(path: Path) -> list[bytes]:
    """The bytes of every .xlsx member of a RAR archive (file names are CP866 inside the archive)."""
    exe = seven_zip()
    listing = subprocess.run([exe, "l", "-slt", "-ba", "-mcp=866", "-sccUTF-8", str(path)],
                             capture_output=True, check=True).stdout.decode("utf-8")
    names = [line[7:] for line in listing.splitlines() if line.startswith("Path = ")]
    names = [n for n in names if n.lower().endswith(".xlsx")]
    if not names:
        raise ValueError(f"{path.name}: no workbook inside")
    out = []
    for n in names:
        data = subprocess.run([exe, "e", "-so", "-mcp=866", "-sccUTF-8", str(path), n],
                              capture_output=True, check=True).stdout
        if not data.startswith(b"PK"):
            raise ValueError(f"{path.name}: member {n!r} is not an xlsx file")
        out.append(data)
    return out


def header_label(value) -> str:
    """A column header without its typesetting hyphens: «азер-\\nбайд-\\nжан-\\nский» -> «азербайджанский»,
    «коми-\\nпермяц-\\nкий» -> «коми-пермяцкий»."""
    parts = [clean(p) for p in str(value).split("-")]
    out = parts[0]
    for prev, part in zip(parts, parts[1:]):
        out += ("-" if prev.lower() in KEEP_HYPHEN else "") + part
    return clean(out)


def parse_language(data: bytes) -> tuple[str, int, list[tuple[str, int]]]:
    """(subject, population, [(language, persons), ..., (not stated, persons)]) of one Table 9 workbook."""
    rows = [list(r) for r in workbook(io.BytesIO(data)).worksheets[0].iter_rows(values_only=True)]
    subject = next(clean(r[0]) for r in rows[:10]   # the first lone label below the numbered table title
                   if isinstance(r[0], str) and r[0].strip() and not re.match(r"\s*\d+\.", r[0])
                   and all(empty(v) for v in r[1:]))
    h = next(i for i, r in enumerate(rows) if any(not empty(v) and header_label(v) == STATED_LANG for v in r))
    heads = [header_label(v) if not empty(v) else "" for v in rows[h]]
    c_stated, c_not = heads.index(STATED_LANG), heads.index(NOT_STATED_LANG)
    langs = [(c, header_label(rows[h + 1][c])) for c in range(c_stated + 1, c_not)]
    if any(empty(rows[h + 1][c]) for c, _ in langs):
        raise ValueError(f"{subject}: empty language header")
    totals = {name: 0 for _, name in langs}
    if len(totals) != len(langs):
        raise ValueError(f"{subject}: duplicate language headers")
    population = not_stated = 0
    found = set()
    for r in rows[h + 2:]:
        label = clean(r[0]) if not empty(r[0]) else ""
        if label not in (STATED_NAT, NOT_STATED_NAT):
            continue
        found.add(label)
        pop, stated, nst = number(r[c_stated - 1]), number(r[c_stated]), number(r[c_not])
        vals = {name: number(r[c]) for c, name in langs}
        if pop != stated + nst:
            raise ValueError(f"{subject} / {label}: population {pop} != stated {stated} + not stated {nst}")
        if sum(vals.values()) != stated:
            raise ValueError(f"{subject} / {label}: languages sum {sum(vals.values())} != stated {stated}")
        population += pop
        not_stated += nst
        for name, v in vals.items():
            totals[name] += v
    if found != {STATED_NAT, NOT_STATED_NAT}:
        raise ValueError(f"{subject}: population rows missing ({found})")
    return subject, population, list(totals.items()) + [(NOT_STATED_LANG, not_stated)]


def language_tables(path: Path) -> dict[str, tuple[int, list[tuple[str, int]]]]:
    out: dict[str, tuple[int, list[tuple[str, int]]]] = {}
    for data in rar_members(path):
        subject, population, items = parse_language(data)
        k = key(subject)
        if k in out and out[k] != (population, items):
            raise ValueError(f"{path.name}: two different workbooks for {subject}")
        out[k] = (population, items)   # the _M archive holds each workbook twice (identical copies)
    return out


# ---------------------------------------------------------------- Table 18: citizenship
def citizenship_blocks(path: Path) -> dict[str, list[tuple[str, object]]]:
    ws = workbook(path).worksheets[0]
    grid = [list(r) for r in ws.iter_rows(values_only=True)]
    col = next(c for r in grid for c, v in enumerate(r) if isinstance(v, str) and clean(v) == STATED_CIT)
    rows = [(clean(r[col]), r[col + 1]) for r in grid if len(r) > col + 1 and not empty(r[col])]
    blocks: dict[str, list[tuple[str, object]]] = {}
    for k, (label, val) in enumerate(rows[:-1]):
        if rows[k + 1][0] == STATED_CIT:
            body = [(label, val)]
            for lab, v in rows[k + 1:]:
                body.append((lab, v))
                if lab == NOT_STATED_CIT:
                    break
            blocks[key(label)] = body
    return blocks


def parse_citizenship(name: str, body: list[tuple[str, object]]) -> tuple[int, list[tuple[str, int]]]:
    total = number(body[0][1])
    values: dict[str, int] = {}
    members: dict[str, list[tuple[str, int]]] = {g: [] for g in GROUPS}
    group = None
    for label, val in body[1:]:
        if label in SKIPPED_CIT:
            continue
        if label in (STATED_CIT, NOT_STATED_CIT, RUSSIAN_CITIZENS, FOREIGN, STATELESS) + FOREIGN_LEAVES:
            values[label] = number(val)
            group = None
        elif label in members:
            values[label] = number(val)
            group = label
        elif group is not None:
            members[group].append((label, number(val)))
        else:
            raise ValueError(f"{name}: unexpected row {label!r}")
    need = {STATED_CIT, NOT_STATED_CIT, RUSSIAN_CITIZENS, FOREIGN, STATELESS, *GROUPS, *FOREIGN_LEAVES}
    if need - set(values):
        raise ValueError(f"{name}: missing rows {sorted(need - set(values))}")
    checks = [(total, values[STATED_CIT] + values[NOT_STATED_CIT], "total"),
              (values[STATED_CIT], values[RUSSIAN_CITIZENS] + values[FOREIGN] + values[STATELESS], "stated"),
              (values[FOREIGN], sum(values[g] for g in GROUPS + FOREIGN_LEAVES), "foreign")]
    checks += [(values[g], sum(v for _, v in members[g]), g) for g in GROUPS]
    for want, got, what in checks:
        if want != got:
            raise ValueError(f"{name}: {what} {want} != sum {got}")
    items = [(RUSSIAN_CITIZENS, values[RUSSIAN_CITIZENS])] + [m for g in GROUPS for m in members[g]]
    items += [(leaf, values[leaf]) for leaf in FOREIGN_LEAVES]
    items += [(STATELESS, values[STATELESS]), (NOT_STATED_CIT, values[NOT_STATED_CIT])]
    names = [n for n, _ in items]
    if len(set(names)) != len(names):
        raise ValueError(f"{name}: duplicate citizenship rows")
    return total, items


# ---------------------------------------------------------------- assembly
def have_raw() -> bool:
    return all(p.is_file() for p in RAW_FILES)


def english_labels(df: pd.DataFrame) -> dict[str, dict[str, str]]:
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8")) or {}
    labels: dict[str, dict[str, str]] = {}
    for var, entries in (cats.get(LABEL_SOURCE) or {}).items():
        ok = {e["original"]: e["en"] for e in entries if e.get("status") == "ok" and e.get("en")}
        folded = {o.casefold(): en for o, en in ok.items()}
        for cat in sorted(set(df.loc[df["variable"] == var, "category"]) - {schema.NO_DATA_CATEGORY}):
            en = ok.get(cat) or (folded.get(cat.casefold()) if var == "mother_tongue" else None)
            if en:
                labels.setdefault(var, {})[cat] = en
    return labels


def transform() -> tuple[pd.DataFrame, dict]:
    if not have_raw():
        raise FileNotFoundError(f"raw files missing in {RAW}; run pipeline/download_rosstat_russia_vpn2010_timeline.py")
    nat, nat_m = nationality_blocks(NAT), nationality_blocks(NAT_M)
    lang, lang_m = language_tables(LANG), language_tables(LANG_M)
    cit, cit_m = citizenship_blocks(CIT), citizenship_blocks(CIT_M)
    rows: list[dict] = []

    def add(code: str, layer: str, variable: str, total: int, items: list[tuple[str, int]]) -> None:
        rows.extend({"region_id": code, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": YEAR,
                     "layer": layer, "variable": variable, "category": c, "value": float(v), "share": v / total,
                     "source_id": SOURCE_ID} for c, v in items if v > 0)

    for code, name in SUBJECTS.items():
        if code in NOT_PUBLISHED:
            continue
        k = key(NAME_2010.get(code, name))
        n, l, c = (nat_m, lang_m, cit_m) if code in FROM_M else (nat, lang, cit)
        for table, what in ((n, "Table 4"), (l, "Table 9"), (c, "Table 18")):
            if k not in table:
                raise ValueError(f"{code}: {k!r} not found in {what}")
        total, nat_items = n[k]
        lang_total, lang_items = l[k]
        cit_total, cit_items = parse_citizenship(k, c[k])
        if lang_total != total or cit_total != total:
            raise ValueError(f"{code}: totals differ: Table 4 {total}, Table 9 {lang_total}, Table 18 {cit_total}")
        add(code, "culture", "ethnicity", total, nat_items)
        add(code, "language", "mother_tongue", total, lang_items)
        add(code, "culture", "citizenship_country", total, cit_items)
    for code in sorted(NOT_PUBLISHED):
        rows.extend({"region_id": code, "level": LEVEL, "boundary_version": BOUNDARY_VERSION, "year": YEAR,
                     "layer": layer, "variable": variable, "category": schema.NO_DATA_CATEGORY, "value": None,
                     "share": None, "source_id": SOURCE_ID}
                    for layer, variable in (("culture", "ethnicity"), ("language", "mother_tongue"),
                                            ("culture", "citizenship_country")))
    # Russia as one unit at the Countries level (RUADM2017, user request 2026-12-07). Table 18 prints no
    # whole-Federation block: its citizenship is the sum of the eight federal-district blocks (same rows in every
    # district, checked; each district block is itself checked to add up). Tables 4 and 9 print
    # no whole-Federation figures: 'no data'.
    districts = [parse_citizenship(k, v) for k, v in cit.items() if k.endswith(key("федеральный округ"))]
    if len(districts) != 8 or len({tuple(n for n, _ in it) for _, it in districts}) != 1:
        raise ValueError("Table 18: expected 8 federal-district blocks with the same rows")
    rf_total = sum(t for t, _ in districts)
    names = [n for n, _ in districts[0][1]]
    rows.extend({"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION, "year": YEAR,
                 "layer": "culture", "variable": "citizenship_country", "category": n,
                 "value": float(v), "share": v / rf_total, "source_id": SOURCE_ID}
                for i, n in enumerate(names) if (v := sum(it[i][1] for _, it in districts)) > 0)
    rows.extend({"region_id": COUNTRY_ID, "level": COUNTRY_LEVEL, "boundary_version": COUNTRY_VERSION, "year": YEAR,
                 "layer": layer, "variable": variable, "category": schema.NO_DATA_CATEGORY, "value": None,
                 "share": None, "source_id": SOURCE_ID}
                for layer, variable in (("culture", "ethnicity"), ("language", "mother_tongue")))
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    labels = english_labels(df)
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var, g in data.groupby("variable"):
        print(f"  {var}: {g['region_id'].nunique()} subjects, {g['category'].nunique()} categories, "
              f"{len(labels.get(var, {}))} English labels reused")
    return df, labels


def main() -> int:
    if not have_raw():
        print(f"Missing raw files in {RAW}; run pipeline/download_rosstat_russia_vpn2010_timeline.py first")
        return 1
    df, labels = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} subjects)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
