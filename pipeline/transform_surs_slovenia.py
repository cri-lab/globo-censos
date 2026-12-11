"""Slovenian Census 2002 (SURS, SiStat PxWeb tables by statistical region) -> common format.

Slovenia's 2011 and 2021 censuses were register-based and did not collect ethnicity, religion or
language, so the 2002 census is the most recent official source (Q12). Tables used (2002 statistical
regions, 12 + Slovenia):
  05W2209S ethnic affiliation (detailed)        -> culture / ethnicity
  05W2210S religion (detailed)                  -> religion / religion
  05W2207S mother tongue                        -> language / mother_tongue
  05W2211S language of conversation in family   -> language / language_at_home

Region mapping (Q12 = B for religion and language, A for ethnicity):
- The 2002 statistical regions are matched to the NUTS2024 NUTS3 regions by name; two were renamed
  later (Spodnjeposavska -> Posavska, Notranjsko-kraška -> Primorsko-notranjska).
- A region is *exact* when its 2002 population equals the 2002 population of the current NUTS3
  territory. The latter is the sum, by current NUTS3 (official LAU 2024 -> NUTS 2024 table), of the
  census 2002 population recalculated by SURS to the municipalities of 1 January 2007 (0558601S).
  The two municipalities created later were split from municipalities of the same NUTS3, checked
  with the official half-yearly population series 05C4004S (see LATER_SPLITS). Equal totals mean the
  region is made of the same 2002 municipalities as today, so the regional figure is exactly the sum
  of those municipalities (option B; the municipal tables themselves cannot be summed because most
  municipalities have confidential cells).
- religion, mother_tongue, language_at_home: exact regions on their NUTS3 code; each other region goes on its
  historic unit (SIHIST, statistical regions before 2015: pipeline/historic_members_si.py, user decision
  2026-12-10) when its 2002 population equals the 2002 population (0558601S) of that unit's municipalities (every
  region must be one or the other, checked); the NUTS 2024 regions they cover get 'no data'. Savinjska and Zasavska
  differ from their units by 7 inhabitants each (0.003 % and 0.015 %: a settlement moved between two municipalities
  in 2006), measured with SURS's own figures (05W2207S regional totals against 0558601S, the 2002 census recalculated
  to the municipalities of 2007); below 1 %, so they go on their units with a territory note (SMALL_CHANGE).
- ethnicity: all 12 regions, as a mode marked "2002 statistical regions" (option A; the panel note
  says which regions differ from today's boundaries).
Cells flagged 'z' (confidential) are never filled: the published items are kept and the explicit residual
"Not published (confidential)" = published regional total - sum of the published items is added
(QUESTIONS.md Q16 = B); a region whose total is not published gets 'no data'. '-' means zero. The partition must add up exactly to the published total.
NUTS0 (SI) uses the Slovenia row. Every other NUTS0/NUTS3 region of NUTS2024 gets 'no data'.

Municipalities (LAU, QUESTIONS.md Q119.4 / Q12 = C), tables by the 192 municipalities of 2002:
  05W1002S ethnic affiliation (Slovenes / others / undeclared / ...)  -> culture / ethnicity
  05W1006S religion (main groups)                                      -> religion / religion
  05W1007S mother tongue                                               -> language / mother_tongue
(there is no municipal table for the language of conversation in the family). A 2002 municipality is shown
on its LAU 2024 polygon only when its territory is unchanged: its 2002 population equals the census 2002
population recalculated by SURS to the municipalities of 1 January 2007 (0558601S, same official codes as
LAU 2024) and no municipality was split from it after 2007 (LATER_SPLITS). The 2006 boundary changes
therefore come out of the population comparison, not from a hand list. 2002 municipalities are matched to
LAU 2024 by name (Unicode NFC, whitespace collapsed, case-insensitive; also against the 2007 name of the same
code and the Slovene part of bilingual names); any unmatched name is an error. Municipal categories are kept
as published; a municipal label equal to a regional label of the same variable up to letter case, with the
same Slovenia figure, takes the regional spelling (it is the same category). Confidential cells are handled
as for the regions. Every other LAU 2024 region gets 'no data'; nothing is ever split or estimated.

Writes data/processed/slovenija_surs_census2002.parquet (or --out-dir) and .labels_en.json (Slovenian label -> English
label published by SURS in the same table).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import historic_members_si as hist  # noqa: E402

SOURCE_ID = "eslovenia/surs_census2002"
RAW = schema.RAW_DIR / "eslovenia" / "surs_census2002"
OUT = schema.PROCESSED_DIR / "slovenija_surs_census2002.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "slovenija_surs_census2002.labels_en.json"
VERSION = "NUTS2024"
YEAR = 2002
# table -> (layer, variable, category codes that are totals/subtotals, all_regions)
TABLES = {
    "05W2209S": ("culture", "ethnicity", {"01", "02", "17"}, True),
    "05W2210S": ("religion", "religion", {"01"}, False),
    "05W2207S": ("language", "mother_tongue", {"01"}, False),
    "05W2211S": ("language", "language_at_home", {"01"}, False),
}
REGION_DIM = "STATISTIČNA REGIJA"
COUNTRY_CODE = "01"  # 'SLOVENIJA' row of the regional tables
RENAMED = {"Spodnjeposavska": "Posavska", "Notranjsko-kraška": "Primorsko-notranjska"}
# Municipalities created after 1 January 2007: code -> code of the 2007 municipality split.
LATER_SPLITS = {"212": "130", "213": "050"}  # Mirna <- Trebnje (2012), Ankaran <- Koper (2015)
# Largest share of a 2002 region's people that may differ from its historic unit (2006 boundary changes between
# municipalities; hybrid rule of 2026-12-10: below 1 % -> drawn on the unit with a territory note).
SMALL_CHANGE = 0.01
# Municipal tables (2002 municipalities): table -> (layer, variable, total/subtotal codes). The first
# category code of each table is its published total.
MUNI_TABLES = {
    "05W1002S": ("culture", "ethnicity", {"1", "2"}),
    "05W1006S": ("religion", "religion", {"01", "02"}),
    "05W1007S": ("language", "mother_tongue", {"01"}),
}
MUNI_DIM = "OBČINA"
MUNI_COUNTRY = "001"  # 'SLOVENIJA' row of the municipal tables
LAU_VERSION = "LAU2024"
# 2002 municipality names that differ from both the 2007 and the LAU 2024 name of the same municipality
# (renamed after 2002; the population rule still decides whether its territory is unchanged).
MUNI_RENAMED = {"Šentjur pri Celju": "Šentjur"}
# Obvious typos in the English labels published by SURS (display only; originals are Slovenian).
EN_FIXES = {"Didi not want to reply": "Did not want to reply", "Other Cristian": "Other Christian",
            "other": "Other", "Did no want to reply": "Did not want to reply",
            "other religion": "Other religion", "Declared -Slovenes": "Declared - Slovenes",
            "Declared -others": "Declared - others"}


def norm(s: str) -> str:
    return unicodedata.normalize("NFC", str(s)).strip()


def load(table: str) -> dict:
    return json.loads((RAW / f"{table}.json").read_text(encoding="utf-8"))


def sl_labels(table: str) -> dict:
    """{variable code: {value code: Slovenian label}} from the Slovenian metadata."""
    meta = json.loads((RAW / f"{table}.meta.sl.json").read_text(encoding="utf-8"))
    return {v["code"]: {c: norm(t) for c, t in zip(v["values"], v["valueTexts"])}
            for v in meta["variables"]}


def cell(d: dict, coords: dict) -> tuple[float | None, str | None]:
    """Value and status of the cell at {dimension: category code}; other dimensions -> first."""
    i = 0
    for dim, size in zip(d["id"], d["size"]):
        idx = d["dimension"][dim]["category"]["index"]
        i = i * size + (idx[coords[dim]] if dim in coords else 0)
    status = (d.get("status") or {}).get(str(i))
    return d["value"][i], status


def lau_nuts3() -> dict:
    t = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    t = t[t["lau_id"].str.startswith("SI_")]
    return dict(zip(t["lau_id"].str[3:], t["nuts3"]))


def nuts3_codes() -> dict:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    si = reg[(reg["level"] == "NUTS3") & reg["region_id"].str.startswith("SI")]
    return {norm(n): rid for n, rid in zip(si["name"], si["region_id"])}


def check_later_splits(nuts3: dict) -> None:
    """Each later municipality appears when its parent loses about as many inhabitants (05C4004S),
    and both lie in the same NUTS3, so 2007 municipalities still fall entirely in one NUTS3."""
    d = load("05C4004S")
    periods = sorted(d["dimension"]["POLLETJE"]["category"]["index"],
                     key=d["dimension"]["POLLETJE"]["category"]["index"].get)
    for child, parent in LATER_SPLITS.items():
        series = [(p, cell(d, {"OBČINE": child, "POLLETJE": p})[0],
                   cell(d, {"OBČINE": parent, "POLLETJE": p})[0]) for p in periods]
        first = next(k for k, (_, c, _) in enumerate(series) if c is not None)
        if first == 0:
            raise ValueError(f"municipality {child} exists at the start of the series")
        drop = series[first - 1][2] - series[first][2]
        born = series[first][1]
        if abs(drop - born) > 0.10 * born:  # half-year of migration in between
            raise ValueError(f"{child}: parent {parent} lost {drop}, child has {born}")
        if nuts3[child] != nuts3[parent]:
            raise ValueError(f"{child} and its parent {parent} are in different NUTS3 regions")


def region_map() -> tuple[dict, set, dict]:
    """{2002 region code: NUTS3 id}, the set of exact region codes and {other region code: historic unit id}
    (see module docstring)."""
    nuts3 = lau_nuts3()
    check_later_splits(nuts3)
    codes = nuts3_codes()
    labels = sl_labels("05W2207S")[REGION_DIM]
    mapping = {c: codes[RENAMED.get(n, n)] for c, n in labels.items() if c != COUNTRY_CODE}
    if len(set(mapping.values())) != 12:
        raise ValueError("2002 regions do not map one-to-one onto the 12 NUTS3 regions")
    # 2002 population of each current NUTS3 territory from the 2007 recalculation.
    rec = load("0558601S")
    current = {}
    for code in rec["dimension"]["OBČINA"]["category"]["index"]:
        if code == "000":
            continue
        v, _ = cell(rec, {"OBČINA": code})
        current[nuts3[code]] = current.get(nuts3[code], 0) + v
    totals = load("05W2207S")  # mother tongue: no confidential totals
    exact = set()
    for c, rid in mapping.items():
        pop2002, _ = cell(totals, {REGION_DIM: c})
        if pop2002 == current[rid]:
            exact.add(c)
    if sum(current.values()) != cell(totals, {REGION_DIM: COUNTRY_CODE})[0]:
        raise ValueError("recalculated municipalities do not add up to Slovenia")
    munis = {code: cell(rec, {"OBČINA": code})[0] for code in rec["dimension"]["OBČINA"]["category"]["index"]
             if code != "000"}
    others = {c: cell(totals, {REGION_DIM: c})[0] for c in mapping if c not in exact}
    historic = hist.match(others, munis, tolerance=SMALL_CHANGE)
    if set(historic) != set(others):
        raise ValueError(f"2002 regions neither today's nor historic: {sorted(set(others) - set(historic))}")
    units = hist.unit_members()
    for c, u in historic.items():
        diff = others[c] - sum(munis.get(m, 0) for m in units[u])
        if diff:
            print(f"  2002 region {c} on {u}: {diff:+d} inhabitants against its 2007 municipalities "
                  f"({abs(diff) / others[c]:.3%}; territory note in config/territory_notes/si.yaml)")
    return mapping, exact, historic


RESIDUAL = "__not_published__"


def clean_name(s: str) -> str:
    return re.sub(r"\s+", " ", norm(s))


def name_key(s: str) -> str:
    return clean_name(s).casefold()


def muni_map() -> tuple[dict, set, dict]:
    """{2002 municipality code: LAU 2024 code (3 digits)}, the set of unchanged 2002 codes and
    {2002 code: name}. Unchanged = same 2002 population as the 2007 recalculation (0558601S) and no
    municipality split from it after 2007 (see module docstring)."""
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str)
    lau = lau[lau["region_id"].str.startswith("SI_")]
    rec = load("0558601S")
    keys: dict[str, str] = {}

    def add(name: str, code: str) -> None:
        for k in {name_key(name), name_key(name.split("/")[0])}:
            if keys.setdefault(k, code) != code:
                raise ValueError(f"name {name!r} matches LAU codes {keys[k]} and {code}")
    for rid, name in zip(lau["region_id"], lau["name"]):
        add(name, rid[3:])
    for code, name in sl_labels("0558601S")["OBČINA"].items():
        if code != "000":
            add(name, code)
    names = {c: clean_name(n) for c, n in sl_labels("05W1007S")[MUNI_DIM].items() if c != MUNI_COUNTRY}
    for t in MUNI_TABLES:
        other = {c: clean_name(n) for c, n in sl_labels(t)[MUNI_DIM].items() if c != MUNI_COUNTRY}
        if other != names:
            raise ValueError(f"{t}: municipality list differs from 05W1007S")
    mapping, unmatched = {}, []
    for c, n in names.items():
        k = name_key(MUNI_RENAMED.get(n, n))
        if k in keys:
            mapping[c] = keys[k]
        else:
            unmatched.append(n)
    if unmatched:
        raise ValueError(f"2002 municipalities not matched to LAU 2024: {unmatched}")
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("two 2002 municipalities match the same LAU 2024 municipality")
    split_later = set(LATER_SPLITS) | set(LATER_SPLITS.values())
    totals = load("05W1007S")  # mother tongue: no confidential totals
    rec_codes = rec["dimension"]["OBČINA"]["category"]["index"]
    unchanged = set()
    for c, code in mapping.items():
        if code in split_later or code not in rec_codes:
            continue
        if cell(totals, {MUNI_DIM: c})[0] == cell(rec, {"OBČINA": code})[0]:
            unchanged.add(c)
    return mapping, unchanged, names


def muni_rows(labels: dict, report: dict) -> list[dict]:
    """LAU 2024 rows for the unchanged 2002 municipalities and 'no data' for every other LAU region."""
    mapping, unchanged, names = muni_map()
    report["lau_unchanged"] = len(unchanged)
    report["lau_changed_2002"] = sorted(names[c] for c in mapping if c not in unchanged)
    regional = {v: t for t, (_l, v, _s, _a) in TABLES.items()}
    rows: list[dict] = []
    for table, (layer, variable, subtotals) in MUNI_TABLES.items():
        d = load(table)
        cat_dim = d["id"][1]
        sl = sl_labels(table)[cat_dim]
        en = d["dimension"][cat_dim]["category"]["label"]
        order = sorted(sl)
        total_code = order[0]
        cats = [c for c in order if c not in subtotals]
        # Same category as a regional label (case-insensitive, same Slovenia figure) -> regional spelling.
        rt = load(regional[variable])
        rcat = rt["id"][1]
        rsl = sl_labels(regional[variable])[rcat]
        by_key = {name_key(t): c for c, t in rsl.items()}
        out = {}
        for c in cats:
            rc = by_key.get(name_key(sl[c]))
            same = rc is not None and (cell(d, {MUNI_DIM: MUNI_COUNTRY, cat_dim: c})[0]
                                       == cell(rt, {REGION_DIM: COUNTRY_CODE, rcat: rc})[0])
            out[c] = rsl[rc] if same else sl[c]
            if not same:
                labels.setdefault(variable, {})[sl[c]] = EN_FIXES.get(norm(en[c]), norm(en[c]))
        report[variable + "_lau_categories"] = [out[c] for c in cats]
        skipped, residuals = [], []
        for c2002 in sorted(unchanged):
            rid = "SI_" + mapping[c2002]
            part = partition(d, {MUNI_DIM: c2002}, cat_dim, cats, total_code, f"{table} {rid}")
            if part is None:
                skipped.append(rid)
                continue
            vals, total = part
            if RESIDUAL in vals:
                residuals.append(rid)
                labels.setdefault(variable, {})[schema.NOT_PUBLISHED_CONFIDENTIAL] = schema.NOT_PUBLISHED_CONFIDENTIAL
            for c, v in vals.items():
                if v:
                    rows.append(dict(region_id=rid, level="LAU", boundary_version=LAU_VERSION, year=YEAR,
                                     layer=layer, variable=variable,
                                     category=schema.NOT_PUBLISHED_CONFIDENTIAL if c == RESIDUAL else out[c],
                                     value=v, share=v / total, source_id=SOURCE_ID))
        report[variable + "_lau_total_not_published"] = skipped
        report[variable + "_lau_residual_not_published"] = len(residuals)
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str)
    lau = lau[(lau["boundary_version"] == LAU_VERSION) & (lau["level"] == "LAU")]
    have = {(r["variable"], r["region_id"]) for r in rows}
    for layer, variable, _s in MUNI_TABLES.values():
        for rid in lau["region_id"]:
            if (variable, rid) not in have:
                rows.append(dict(region_id=rid, level="LAU", boundary_version=LAU_VERSION, year=YEAR,
                                 layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                 value=None, share=None, source_id=SOURCE_ID))
    return rows


def partition(d: dict, dims: dict, cat_dim: str, cats: list, total_code: str,
              where: str) -> tuple[dict, float] | None:
    """Published items of one area plus the confidential residual, and the published total; None when
    there are confidential cells and the total itself is not published ('-' = 0)."""
    total, _ = cell(d, {**dims, cat_dim: total_code})
    vals, confidential = {}, False
    for c in cats:
        v, st = cell(d, {**dims, cat_dim: c})
        if st == "z":
            confidential = True
        vals[c] = 0 if v is None else v
    if confidential:
        if total is None:
            return None
        residual = total - sum(vals.values())
        if residual <= 0:
            raise ValueError(f"{where}: confidential cells but residual {residual}")
        vals[RESIDUAL] = residual
    if sum(vals.values()) != total:
        raise ValueError(f"{where}: partition {sum(vals.values())} != total {total}")
    return vals, total


def transform() -> tuple[pd.DataFrame, dict, dict]:
    mapping, exact, historic = region_map()
    residuals: dict[str, list[str]] = {}
    rows: list[dict] = []
    labels: dict = {}
    report: dict = {"exact_regions": sorted(mapping[c] for c in exact)}
    for table, (layer, variable, subtotals, all_regions) in TABLES.items():
        d = load(table)
        cat_dim = d["id"][1]
        sl = sl_labels(table)[cat_dim]
        en = d["dimension"][cat_dim]["category"]["label"]
        cats = [c for c in sorted(sl) if c not in subtotals]
        for c in cats:
            labels.setdefault(variable, {})[sl[c]] = EN_FIXES.get(norm(en[c]), norm(en[c]))
        skipped = []
        for rc in [COUNTRY_CODE] + sorted(mapping):
            bv = VERSION
            if rc == COUNTRY_CODE:
                rid, level = "SI", "NUTS0"
            elif all_regions or rc in exact:
                rid, level = mapping[rc], "NUTS3"
            else:
                rid, level, bv = historic[rc], "NUTS3", hist.VERSION
            total, _ = cell(d, {REGION_DIM: rc})
            vals, confidential = {}, False
            for c in cats:
                v, st = cell(d, {REGION_DIM: rc, cat_dim: c})
                if st == "z":
                    confidential = True
                vals[c] = 0 if v is None else v
            if confidential:
                if total is None:
                    skipped.append(rid)
                    continue
                residual = total - sum(vals.values())
                if residual <= 0:
                    raise ValueError(f"{table} {rid}: confidential cells but residual {residual}")
                vals[RESIDUAL] = residual
                residuals.setdefault(variable, []).append(rid)
                labels.setdefault(variable, {})[schema.NOT_PUBLISHED_CONFIDENTIAL] = schema.NOT_PUBLISHED_CONFIDENTIAL
            if sum(vals.values()) != total:
                raise ValueError(f"{table} {rid}: partition {sum(vals.values())} != total {total}")
            for c, v in vals.items():
                if v:
                    rows.append(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR,
                                     layer=layer, variable=variable,
                                     category=schema.NOT_PUBLISHED_CONFIDENTIAL if c == RESIDUAL else sl[c],
                                     value=v, share=v / total, source_id=SOURCE_ID))
        report[variable + "_total_not_published"] = skipped
        report[variable + "_residual_not_published"] = residuals.get(variable, [])
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable, _s, _a in TABLES.values():
        for level in ("NUTS0", "NUTS3"):
            for rid in reg.loc[reg["level"] == level, "region_id"]:
                if (variable, rid) not in have:
                    gaps.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR,
                                     layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                     value=None, share=None, source_id=SOURCE_ID))
        for rid in pd.read_csv(schema.BOUNDARIES_DIR / f"{hist.VERSION}.regions.csv", dtype=str).query(
                "level == 'NUTS3'")["region_id"]:
            if (variable, rid) not in have:
                gaps.append(dict(region_id=rid, level="NUTS3", boundary_version=hist.VERSION, year=YEAR,
                                 layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                 value=None, share=None, source_id=SOURCE_ID))
    lau_rows = muni_rows(labels, report)
    df = schema.coerce(pd.DataFrame(rows + gaps + lau_rows, columns=schema.COLUMNS))
    return df, labels, report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out, labels_out = args.out_dir / OUT.name, args.out_dir / LABELS_OUT.name
    df, labels, report = transform()
    schema.coerce(df).to_parquet(out, index=False)
    labels_out.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True),
                          encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print({v: sorted(g.loc[g["level"] != "LAU", "region_id"].unique()) for v, g in d.groupby("variable")})
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
