"""Slovenia, SURS foreigners by group of citizenship, older years (download_surs_slovenia_timeline.py) -> common
format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/eslovenia/surs_foreigners_timeline/{05E1018S,05E1014S}.<year>.{en,sl}.json
Writes  data/processed/slovenija_surs_foreigners_timeline.csv and the .labels_en.json sidecar

Same variable and rules as transform_surs_slovenia_foreigners.py: FOREIGN RESIDENTS ONLY, variable
`foreign_citizenship_country`, the 3 groups of citizenship as published (Slovenian label = category, SURS's English
label -> sidecar), groups checked to add up to the total in every region and regions to Slovenia, one block per
year at 1 January (2011, 2016, 2021; the tables start in 2011). Slovenia = NUTS 0 (05E1018S total, equal to the
05E1014S total, checked), cohesion regions = NUTS 2 (05E1014S), statistical regions = NUTS 3 (05E1018S).

The groups changed composition (table notes): Croatia is in "Former Yugoslavia" until 2013 and in "European Union"
from 2014; the United Kingdom is in "European Union" until 2020 and in "Other countries" from 2021. The names are
kept as published; the web note says so.

Regions: SURS changed the statistical regions in 2015 (municipalities moved between regions; SURS links the list of
changes from the table note) and gives earlier years on the regions of their time. A statistical region of a year
is kept only when it is today's region: its whole population on 1 January (05C2002S, statistical regions) equals
the sum of the population on 1 January (05C4004S) of today's municipalities of that NUTS 3 unit (LAU 2024 -> NUTS
2024). Mirna (2012) and Ankaran (2015) were split from Trebnje and Koper, in the same NUTS 3 unit (checked), so the
municipalities of any year fall entirely in one unit. A cohesion region (NUTS 2) is kept when all its NUTS 3 units
are. Every year from 2015 must pass for every region (checked); in 2011 the regions changed in 2015 are 'no data'.
Every other region of the catalogue at the levels used: explicit 'no data'.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "eslovenia/surs_foreigners_timeline"
RAW = schema.RAW_DIR / "eslovenia" / "surs_foreigners_timeline"
OUT = schema.PROCESSED_DIR / "slovenija_surs_foreigners_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "slovenija_surs_foreigners_timeline.labels_en.json"
LAYER, VARIABLE = "culture", "foreign_citizenship_country"
VERSION = "NUTS2024"
TABLES = {"05E1018S": ("STATISTIČNA REGIJA", "NUTS3"), "05E1014S": ("KOHEZIJSKA REGIJA", "NUTS2")}
GROUP_DIM, YEAR_DIM = "SKUPINA DRŽAVLJANSTEV", "LETO"
TOTAL_GROUP, COUNTRY = "0", "0"
ALIASES = {"Posavka": "Posavska"}
REGIONS_FROM = 2015      # first year on the statistical regions of 2015 (= NUTS 2016 and later)
LATER_SPLITS = {"212": "130", "213": "050"}   # Mirna <- Trebnje (2012), Ankaran <- Koper (2015), as transform_surs_slovenia.py


def have_raw() -> bool:
    return (RAW / "SOURCE.md").is_file() and any(RAW.glob("05E1018S.*.sl.json"))


# 05E1018S of 1 January 2012: the statistical regions do not add up to Slovenia in two groups (EU 6075 vs 6078,
# other countries 5092 vs 5089, as published): the year is left out rather than mixing inconsistent figures.
SKIP_YEARS = {2012}


def years() -> list[int]:
    return sorted({int(p.name.split(".")[1]) for p in RAW.glob("05E1018S.[0-9]*.sl.json")} - SKIP_YEARS)


def read(table: str, year: int, lang: str) -> dict:
    return json.loads((RAW / f"{table}.{year}.{lang}.json").read_bytes().decode("utf-8-sig"))


def cube(table: str, year: int) -> tuple[dict, dict, dict]:
    """({region code: Slovenian name}, {group code: (sl, en)}, {(region, group): value})."""
    region_dim = TABLES[table][0]
    sl, en = read(table, year, "sl"), read(table, year, "en")
    if sl["value"] != en["value"]:
        raise ValueError(f"{table} {year}: en and sl extracts differ")
    ids, size = sl["id"], sl["size"]
    for k, n in zip(ids, size):
        if k not in (region_dim, GROUP_DIM) and n != 1:
            raise ValueError(f"{table}: dimension {k} has {n} values")
    if list(sl["dimension"][YEAR_DIM]["category"]["index"]) != [str(year)]:
        raise ValueError(f"{table} {year}: wrong year")
    cat = {k: sl["dimension"][k]["category"] for k in ids}
    groups_en = en["dimension"][GROUP_DIM]["category"]["label"]
    if list(groups_en) != list(cat[GROUP_DIM]["label"]):
        raise ValueError(f"{table}: English and Slovenian group codes differ")
    groups = {c: (cat[GROUP_DIM]["label"][c], groups_en[c]) for c in cat[GROUP_DIM]["label"]}
    strides = {k: 1 for k in ids}
    for i in range(len(ids) - 2, -1, -1):
        strides[ids[i]] = strides[ids[i + 1]] * size[i + 1]
    values = {}
    for r, ri in cat[region_dim]["index"].items():
        for g, gi in cat[GROUP_DIM]["index"].items():
            v = sl["value"][ri * strides[region_dim] + gi * strides[GROUP_DIM]]
            if v is None:
                raise ValueError(f"{table}: missing value {r} {g}")
            values[(r, g)] = int(v)
    return cat[region_dim]["label"], groups, values


def population(table: str, year: int, dim: str) -> dict[str, int]:
    """{region or municipality code: population} (sex and age total) from a check table; empty cells left out."""
    d = read(table, year, "sl")
    for k, n in zip(d["id"], d["size"]):
        if k != dim and n != 1:
            raise ValueError(f"{table} {year}: dimension {k} has {n} values")
    idx = d["dimension"][dim]["category"]["index"]
    return {c: int(d["value"][i]) for c, i in idx.items() if d["value"][i] is not None}


def exact_regions(year: int, nuts: pd.DataFrame) -> set[str]:
    """NUTS 3 ids of the statistical regions of `year` that are today's regions (see module docstring)."""
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("SI_")]
    nuts3 = dict(zip(lau["lau_id"].str[3:], lau["nuts3"]))
    for child, parent in LATER_SPLITS.items():
        if nuts3[child] != nuts3[parent]:
            raise ValueError(f"{child} and its parent {parent} are in different NUTS 3 units")
    munis = population("05C4004S", year, "OBČINE")
    current: dict[str, int] = {}
    for code, v in munis.items():
        if code != COUNTRY:
            current[nuts3[code]] = current.get(nuts3[code], 0) + v
    regions = population("05C2002S", year, "STATISTIČNA REGIJA")
    if sum(current.values()) != munis[COUNTRY] or munis[COUNTRY] != regions[COUNTRY]:
        raise ValueError(f"{year}: municipalities, regions and Slovenia do not add up")
    d = read("05C2002S", year, "sl")["dimension"]["STATISTIČNA REGIJA"]["category"]["label"]
    cat = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("SI")]
    by_name = dict(zip(cat["name"], cat["region_id"]))
    exact = {by_name[ALIASES.get(n, n)] for c, n in d.items() if c != COUNTRY and regions[c] == current[by_name[ALIASES.get(n, n)]]}
    if year >= REGIONS_FROM and exact != set(by_name.values()):
        raise ValueError(f"{year}: regions differ from today's: {sorted(set(by_name.values()) - exact)}")
    return exact


def transform() -> tuple[pd.DataFrame, dict]:
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / (VERSION + ".regions.csv"), dtype=str, keep_default_na=False)
    rows, groups_seen = [], {}
    for year in years():
        series, country_totals = {"NUTS0": {}, "NUTS2": {}, "NUTS3": {}}, {}
        for table, (_, level) in TABLES.items():
            regions, groups, values = cube(table, year)
            for code, names in groups.items():
                if groups_seen.setdefault(code, names) != names:
                    raise ValueError(f"group {code} labelled differently in {table} {year}")
            leaves = [g for g in groups if g != TOTAL_GROUP]
            for r in regions:
                if sum(values[(r, g)] for g in leaves) != values[(r, TOTAL_GROUP)]:
                    raise ValueError(f"{table} {year} region {r}: groups do not add up to the total")
            for g in groups:
                if sum(values[(r, g)] for r in regions if r != COUNTRY) != values[(COUNTRY, g)]:
                    raise ValueError(f"{table} {year} group {g}: regions do not add up to Slovenia")
            country_totals[table] = {g: values[(COUNTRY, g)] for g in groups}
            if level == "NUTS3":
                series["NUTS0"] = {"SI": {g: values[(COUNTRY, g)] for g in leaves}}
            cat = nuts[(nuts["level"] == level) & nuts["region_id"].str.startswith("SI")]
            by_name = dict(zip(cat["name"], cat["region_id"]))
            mapped = {}
            for r, name in regions.items():
                if r == COUNTRY:
                    continue
                name = ALIASES.get(name, name)
                if name not in by_name:
                    raise ValueError(f"{table} {year}: region {name!r} not in the {level} catalogue")
                mapped[by_name[name]] = {g: values[(r, g)] for g in leaves}
            if set(mapped) != set(by_name.values()):
                raise ValueError(f"{table} {year}: {level} regions differ")
            exact = exact_regions(year, nuts)
            if level == "NUTS2":
                n3 = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("SI")]["region_id"]
                exact = {r for r in mapped if set(n3[n3.str.startswith(r)]) <= exact}
            series[level] = {r: s for r, s in mapped.items() if r in exact}
        if len({tuple(sorted(t.items())) for t in country_totals.values()}) != 1:
            raise ValueError(f"{year}: the two tables give different totals for Slovenia")
        for level, regions in series.items():
            for rid, s in regions.items():
                total = sum(s.values())
                rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                              variable=VARIABLE, category=groups_seen[g][0], value=float(v), share=v / total,
                              source_id=SOURCE_ID) for g, v in s.items() if v > 0]
            rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                          variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in nuts.loc[nuts["level"] == level, "region_id"]
                     if rid not in regions]
    labels = {VARIABLE: {sl: en for code, (sl, en) in groups_seen.items() if code != TOTAL_GROUP}}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False, encoding="utf-8")
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions with data", d.groupby(["year", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
