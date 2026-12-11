"""Hungarian census of 1 January 1990: nationality and mother tongue (KSH 2011 census regional tables, table 1.1.6.1;
download_ksh_hungary_census1990_timeline.py) -> common format: what Hungary shows at the first position of the
timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/magyarorszag/ksh_census1990_timeline/{hu,en}_XX_1_1_6_1.xls and index_XX.html
Writes  <out-dir>/magyarorszag_ksh_census1990_timeline.csv and the .labels_en.json sidecar

Table 1.1.6.1 has the blocks "Férfi", "Nő", "Összesen" (male, female, total); the block "Összesen" is used. Columns:
mother tongue 1930, 1970, 1980, 1990, 2001, 2011 and nationality 1980, 1990, 2001, 2011; the two "1990" columns are
read (position checked on the header row):
  nationality   -> culture/ethnicity
  mother tongue -> language/mother_tongue
Rows: "Magyar"; the header "Hazai nemzetiségek" with the domestic nationalities; "Hazai nemzetiségek együtt"
(subtotal, ".." in 1990); Arab, Kínai, Orosz, Vietnami; "Egyéb" (other); "Nem kívánt válaszolni..." ("–" in 1990: the
answer was compulsory); "Összesen" (number of answers, ".." in 1990) and "Népesség" (population). In 1990 each
person gave one answer, so the rows with a number must add up exactly to "Népesség"; ".." (not available: the
category was not published separately in 1990) is not a category of that year. A territory whose 1990 rows do not
add up exactly to its population is NOT written for that variable (it stays 'no data'; listed by `inconsistent()`
and printed): nothing is corrected, summed or estimated here. On the files downloaded on 2026-12-03 that concerns
mother tongue only: the national file (rows 1 194 above the population) and Heves (1 below).

`category` = the Hungarian row label as published; the English label of the English edition (same rows, 1990 cells
checked equal) goes to the sidecar.

Geography: the index page XX names the territory (as in transform_ksh_hungary_census2001_2011_timeline.py):
00 -> NUTS0 HU; 01-20 -> NUTS 3 2024 by name (Csongrád = Csongrád-Csanád). The regional tables of the 2011 census
give every census on the territory of the 2011 publication (their population series go back to 1870 on a constant
area; the 1990 population of this table equals that series). Balatonvilágos moved from Veszprém to Somogy after
2011: a small change (user decision 2026-12-10, hybrid rule), so HU213 and HU232 keep their figures on today's code
with a territory note (config/territory_notes/hu.yaml), as for 2001 and 2011. KSH publishes no 1990 figure for the
village in the files used here, so the share is measured with the nearest official count in the repository: the
people of Balatonvilágos in 2001 (census database on today's division minus the 2001 county total of table 1.1.2.3,
magyarorszag/ksh_census2001_2011_timeline) over the county's 1990 population of this table; it must stay below 1 %
(checked when those files are present; about 0.3 %). NUTS 2 regions are not published and are not summed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402
import transform_ksh_hungary_census2001_2011_timeline as k2011  # noqa: E402

SOURCE_ID = "magyarorszag/ksh_census1990_timeline"
STEM = "magyarorszag_ksh_census1990_timeline"
RAW = schema.RAW_DIR / "magyarorszag" / "ksh_census1990_timeline"
TABLE = "1_1_6_1"
YEAR = 1990
BV = "NUTS2024"
HEADER_ROW = 2
COLUMNS = {4: ("language", "mother_tongue"), 8: ("culture", "ethnicity")}    # the two "1990" columns
BLOCK = {"hu": "Összesen", "en": "Total"}
POPULATION = {"hu": "Népesség", "en": "Population"}
NOT_LEAVES = {"hu": ("Hazai nemzetiségek", "Összesen"), "en": ("Domestic nationalities", "Total")}
CHANGED = {"HU213", "HU232"}          # Balatonvilágos moved from Veszprém to Somogy after 2011 (see k2011.CHANGED)


def moved_share(xx: str, rid: str, population: int) -> float | None:
    """People of the moved village in 2001 (census database on today's division minus the published 2001 county
    total) over the 1990 population of the county; None when those files are missing."""
    pop = k2011.census_population(2001)
    if pop is None or not k2011.have_raw():
        return None
    published = sum(k2011.parse(xx)[0][2001].values())
    return abs(pop[rid] - published) / population


def have_raw() -> bool:
    return all((RAW / f"{e}_{xx:02d}_{TABLE}.xls").exists() for e in ("hu", "en") for xx in range(21))


def cell(v) -> int | None:
    """Count, 0 for "–", None for ".." (not available)."""
    if isinstance(v, str) and v.strip() == "..":
        return None
    return k2011.number(v)


def read(xx: str, edition: str) -> dict[int, tuple[list[tuple[str, int | None]], int]]:
    """{column: ([(row label, 1990 value or None)], population)} of the block of both sexes."""
    d = pd.read_excel(RAW / f"{edition}_{xx}_{TABLE}.xls", header=None, dtype=object)
    for col in COLUMNS:
        if str(d.iat[HEADER_ROW, col]).strip() not in ("1990", "1990.0"):
            raise ValueError(f"{edition}_{xx}: column {col} is {d.iat[HEADER_ROW, col]!r}, not 1990")
    labels = [str(v).strip() if isinstance(v, str) else "" for v in d.iloc[:, 0]]
    starts = [i for i, lab in enumerate(labels) if lab == BLOCK[edition] and pd.isna(d.iat[i, 1])]
    if len(starts) != 1:
        raise ValueError(f"{edition}_{xx}: block {BLOCK[edition]!r} found {len(starts)} times")
    out = {}
    for col in COLUMNS:
        rows, population = [], None
        for i in range(starts[0] + 1, len(d)):
            lab = labels[i]
            if not lab:
                continue
            if lab == POPULATION[edition]:
                population = cell(d.iat[i, col])
                break
            if lab.startswith(NOT_LEAVES[edition]):
                if lab in NOT_LEAVES[edition] and pd.isna(d.iat[i, col]):
                    continue                                  # header row of the domestic nationalities
                if cell(d.iat[i, col]) is not None:
                    raise ValueError(f"{edition}_{xx} {lab!r}: a subtotal with a 1990 value was not expected")
                continue
            rows.append((lab, cell(d.iat[i, col])))
        if population is None:
            raise ValueError(f"{edition}_{xx}: no population row")
        out[col] = (rows, population)
    return out


def territories() -> dict[str, str]:
    """{file number: region id}."""
    reg = tl.regions(BV)
    hu = reg[reg["region_id"].str.startswith("HU") & (reg["level"] == "NUTS3")]
    nuts3 = dict(zip(hu["name"], hu["region_id"]))
    k2011_raw, k2011.RAW = k2011.RAW, RAW               # read this source's own index pages
    try:
        names = {f"{i:02d}": k2011.territory(f"{i:02d}") for i in range(21)}
    finally:
        k2011.RAW = k2011_raw
    out = {}
    for xx, name in names.items():
        rid = "HU" if name == "HU" else nuts3.get(k2011.RENAMED.get(name, name))
        if rid is None or rid in out.values() or (rid == "HU") != (xx == "00"):
            raise ValueError(f"{xx}: territory {name!r} not matched")
        out[xx] = rid
    if set(out.values()) != set(nuts3.values()) | {"HU"}:
        raise ValueError("territories do not cover the country and its 20 counties")
    return out


def transform() -> tuple[pd.DataFrame, dict, list[tuple[str, str, int, int]]]:
    """(data, English labels, [(region, variable, sum of the rows, population)] of the partitions left out)."""
    parts = tl.Partitions(SOURCE_ID)
    labels: dict[str, dict[str, str]] = {v: {} for _, v in COLUMNS.values()}
    left_out = []
    for xx, rid in territories().items():
        hu, en = read(xx, "hu"), read(xx, "en")
        for col, (layer, variable) in COLUMNS.items():
            (rows, population), (rows_en, population_en) = hu[col], en[col]
            if [v for _, v in rows] != [v for _, v in rows_en] or population != population_en:
                raise ValueError(f"{xx} {variable}: Hungarian and English editions differ")
            values = {}
            for (lab, v), (lab_en, _) in zip(rows, rows_en):
                if v is None:
                    continue
                if lab in values or labels[variable].setdefault(lab, lab_en) != lab_en:
                    raise ValueError(f"{xx} {variable}: row {lab!r} twice or with two English labels")
                values[lab] = v
            if sum(values.values()) != population:
                left_out.append((rid, variable, sum(values.values()), population))
                continue
            if rid in CHANGED:
                share = moved_share(xx, rid, population)
                if share is not None:
                    print(f"  {rid} {variable}: territory differs from today's by {share:.3%} (2001 count)")
                    if share >= 0.01:
                        raise ValueError(f"{rid}: territorial change of {share:.2%} is not small")
            parts.add(rid, "NUTS0" if rid == "HU" else "NUTS3", BV, YEAR, layer, variable, population, values,
                      where=f"hu_{xx}_{TABLE}.xls")
    df = parts.frame()
    used = df[df["category"] != schema.NO_DATA_CATEGORY].groupby("variable")["category"].agg(set)
    return df, {v: {c: e for c, e in labels[v].items() if c in used[v]} for v in labels}, left_out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels, left_out = transform()
    for rid, variable, got, population in left_out:
        print(f"left 'no data': {rid} {variable}: rows add up to {got}, population {population}")
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
