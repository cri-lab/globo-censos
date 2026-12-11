"""Hungarian censuses 2001 and 2011, population by country of citizenship (KSH 2011 census regional tables, table
1.1.2.3; download_ksh_hungary_census2001_2011_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/magyarorszag/ksh_census2001_2011_timeline/{hu,en}_XX_1_1_2_3.xls and index_XX.html
Writes  <out-dir>/magyarorszag_ksh_census2001_2011_timeline.parquet and the .labels_en.json sidecar
        (default out-dir: data/processed)

Each file holds two blocks, "2001" and "2011", of the same rows: continents as headers, their countries, an "Egyéb
… ország" (other country of the continent) rest, "Együtt" (subtotal of the continent), "Ebből: EU-tagországok" (of
which EU member states, overlapping), single rows for Africa, Oceania and "Hontalan" (stateless), and "Összesen"
(total population). Leaves = every row with a number except "Együtt", "EU-tagországok" and "Összesen"; one answer
per person, so the leaves must add up exactly to the total (checked), as must every continent's subtotal.
"–" = 0 (zero rows are not written). Values: the "Összesen" (both sexes) number column.

`category` = Hungarian label as published; the English label of the English edition (same rows, numbers checked
equal) goes to the sidecar. layer/variable: culture / citizenship_country.

Erratum: in the national file, the 2001 row "Horvátország" (Croatia, 1246) does not add up with its own European
subtotal and total (both imply 369, the sum of the 20 county files). The national figures (NUTS0) are the sums of
the 20 counties for both years; every published national cell is checked equal to that sum except the rows listed
in ERRATA, and the national subtotals and totals are checked with the erratum row replaced by its county sum.

Territorial change: Balatonvilágos moved from Veszprém to Somogy after 2011. It is a small change (user decision
2026-12-10, hybrid rule): Veszprém (HU213), Somogy (HU232) and their NUTS 2 regions (HU21, HU23) keep their published
figures on today's code, with a territory note (config/territory_notes/hu.yaml). Measured with KSH's own figures:
the census database (magyarorszag/ksh_census2022_timeline, total population on today's division) differs from the
published county totals of this table exactly by the moved people; that difference must stay below 1 % of every
affected published region (checked when those files are present: 0.31-0.33 % of Veszprém, 0.34-0.37 % of Somogy).

Geography: index page XX names the territory: 00 "Országos adatok" -> NUTS0 HU; 01-20 "<name> megye" / Budapest
-> NUTS3 2024 by name (Csongrád megye = Csongrád-Csanád, renamed in 2020, same territory). NUTS 2 2024 = sum of
its counties (the split of Közép-Magyarország into Budapest HU11 and Pest HU12 maps one county each). The counties
must add up to the country. No settlement table exists for citizenship, so there is no LAU level.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "magyarorszag/ksh_census2001_2011_timeline"
NAME = "magyarorszag_ksh_census2001_2011_timeline"
RAW = schema.RAW_DIR / "magyarorszag" / "ksh_census2001_2011_timeline"
TABLE = "1_1_2_3"
YEARS = [2001, 2011]
LAYER, VARIABLE = "culture", "citizenship_country"
BV = "NUTS2024"
TOTAL_COL = 3                         # "Összesen" number column (0 = label, 1 male, 2 female, 3 total, 4-6 %)
SUBTOTAL, TOTAL, OF_WHICH = "Együtt", "Összesen", "EU-tagországok"
RENAMED = {"Csongrád": "Csongrád-Csanád"}     # renamed in 2020, same territory
CENSUS_POP_GROUP = "VALLAS_V1"        # total population in the census database files (cross-check)
# Published cells contradicted by the rest of the same table (territory, year, row) -> published value. Hungary 2001,
# Croatia: 1246 (723 male + 523 female), but the European subtotal, the total and the sum of the 20 county files
# all imply 369; the national figures are therefore taken from the counties (see the module docstring).
ERRATA = {("00", 2001, "Horvátország"): 1246}
# Counties whose territory changed after a census year: Balatonvilágos (KSH code 03559; 1154 inhabitants in 2001,
# 1170 in 2011) moved from Veszprém to Somogy after the 2011 census (the census database, on the 2022 division, has
# it in Somogy for both years: county totals differ by exactly those numbers). Their figures (and those of their
# NUTS 2 regions) are on the old territory: drawn on today's codes with a territory note (< 1 % of the people, checked).
CHANGED = {2001: {"HU213", "HU232"}, 2011: {"HU213", "HU232"}}


def have_raw() -> bool:
    return all((RAW / f"{e}_{xx:02d}_{TABLE}.xls").exists() for e in ("hu", "en") for xx in range(21))


def territory(xx: str) -> str:
    """Name in the <h2> of the Hungarian index page: 'Országos adatok' or 'Területi adatok – <name>'."""
    text = (RAW / f"index_{xx}.html").read_bytes().decode("iso-8859-2")
    h2 = html.unescape(re.search(r"<h2[^>]*>([^<]*)", text).group(1)).strip()
    if h2 == "Országos adatok":
        return "HU"
    m = re.fullmatch(r"Területi adatok – (.+?)(?: megye)?", h2)
    if not m:
        raise ValueError(f"index_{xx}: unexpected heading {h2!r}")
    return m.group(1)


def number(v) -> int | None:
    if isinstance(v, (int, float)) and not pd.isna(v):
        if v != int(v) or v < 0:
            raise ValueError(f"not a count: {v!r}")
        return int(v)
    if isinstance(v, str) and v.strip() == "–":
        return 0
    if v is None or (isinstance(v, float) and pd.isna(v)) or (isinstance(v, str) and not v.strip()):
        return None
    raise ValueError(f"unexpected cell {v!r}")


def read_table(path: Path) -> list[tuple[str | int, int | None]]:
    d = pd.read_excel(path, header=None, dtype=object)
    out = []
    for label, val in zip(d.iloc[3:, 0], d.iloc[3:, TOTAL_COL]):
        if isinstance(label, (int, float)) and not pd.isna(label):
            out.append((int(label), None))          # year header
        elif isinstance(label, str):
            out.append((label.strip(), number(val)))
    return out


def parse(xx: str, fixed: dict[tuple[int, str], int] | None = None
          ) -> tuple[dict[int, dict[str, int]], dict[str, str]]:
    """{year: {Hungarian leaf label: count}} and {Hungarian label: English label} for territory xx. `fixed` =
    {(year, row): value} replaces the published value of an ERRATA row (which must hold the listed value)."""
    fixed = fixed or {}
    hu = read_table(RAW / f"hu_{xx}_{TABLE}.xls")
    en = read_table(RAW / f"en_{xx}_{TABLE}.xls")
    if len(hu) != len(en) or any(h[1] != e[1] for h, e in zip(hu, en)):
        raise ValueError(f"{xx}: Hungarian and English editions differ")
    out, labels, year, pending = {}, {}, None, []
    for (label, val), (label_en, _) in zip(hu, en):
        if isinstance(label, int):
            year, pending = label, []
            out[year] = {}
            continue
        if val is None:
            pending = []                            # continent header or "Ebből:"
            continue
        if label == SUBTOTAL:
            if sum(pending) != val:
                raise ValueError(f"{xx} {year}: continent subtotal {val} != {sum(pending)}")
            pending = []
        elif label == OF_WHICH:
            continue
        elif label == TOTAL:
            if sum(out[year].values()) != val:
                raise ValueError(f"{xx} {year}: leaves {sum(out[year].values())} != total {val}")
        else:
            if label in out[year]:
                raise ValueError(f"{xx} {year}: duplicated {label!r}")
            if (year, label) in fixed:
                if ERRATA.get((xx, year, label)) != val:
                    raise ValueError(f"{xx} {year} {label!r}: published {val}, erratum lists {ERRATA.get((xx, year, label))}")
                val = fixed[(year, label)]
            out[year][label] = val
            pending.append(val)
            labels[label] = label_en
    if sorted(out) != YEARS or any(not v for v in out.values()):
        raise ValueError(f"{xx}: years {sorted(out)}")
    return out, labels


def census_population(year: int) -> dict[str, int] | None:
    """Total population per territory (HU, NUTS2, NUTS3 codes) from the census database files of
    magyarorszag/ksh_census2022_timeline, if present (cross-check only)."""
    f = schema.RAW_DIR / "magyarorszag" / "ksh_census2022_timeline" / f"WBS003_{CENSUS_POP_GROUP}_{year}.json"
    if not f.exists():
        return None
    return {o["TERUL_GEO5"]: int(o["OBS_VALUE"]) for o in json.loads(f.read_text(encoding="utf-8"))
            if o["TEL_SZ_ADAT"] == CENSUS_POP_GROUP and o["TERUL_GEO5"].startswith("HU")}


def changed_regions(year: int) -> set[str]:
    """Counties of CHANGED for that year and their NUTS 2 regions."""
    c = CHANGED.get(year, set())
    return c | {r[:4] for r in c}


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{BV}.regions.csv", dtype=str, keep_default_na=False)
    hu = reg[reg["region_id"].str.startswith("HU")]
    nuts3 = {n: r for r, n in zip(hu.loc[hu["level"] == "NUTS3", "region_id"], hu.loc[hu["level"] == "NUTS3", "name"])}
    values: dict[str, dict[int, dict[str, int]]] = {}
    labels_en: dict[str, str] = {}
    territories = {f"{i:02d}": territory(f"{i:02d}") for i in range(21)}
    if list(territories.values()).count("HU") != 1 or territories["00"] != "HU":
        raise ValueError(f"territories {territories}")
    for xx, name in territories.items():
        if xx == "00":
            continue
        rid = nuts3.get(RENAMED.get(name, name))
        if rid is None or rid in values:
            raise ValueError(f"{xx}: territory {name!r} not matched")
        values[rid], lab = parse(xx)
        for k, v in lab.items():
            if labels_en.setdefault(k, v) != v:
                raise ValueError(f"{k!r}: English labels differ ({labels_en[k]!r}, {v!r})")
    if set(values) != set(nuts3.values()):
        raise ValueError("territories do not cover the 20 counties")
    counties = sorted(values)

    def add_up(codes: list[str]) -> dict[int, dict[str, int]]:
        out: dict[int, dict[str, int]] = {y: {} for y in YEARS}
        for c in codes:
            for y in YEARS:
                for k, v in values[c][y].items():
                    out[y][k] = out[y].get(k, 0) + v
        return out

    for n2 in sorted(hu.loc[hu["level"] == "NUTS2", "region_id"]):
        values[n2] = add_up([c for c in counties if c.startswith(n2)])
    values["HU"] = add_up(counties)
    # the national file must equal the county sums, except the ERRATA rows (replaced, then all its sums checked)
    fixed = {(y, row): values["HU"][y].get(row, 0) for (xx, y, row) in ERRATA if xx == "00"}
    national, lab = parse("00", fixed)
    if any(labels_en.get(k, v) != v for k, v in lab.items()) or set(lab) - set(labels_en):
        raise ValueError("national file: labels differ from the county files")
    for y in YEARS:
        if {k: v for k, v in national[y].items() if v} != {k: v for k, v in values["HU"][y].items() if v}:
            raise ValueError(f"{y}: counties do not add up to the national file")
        pop = census_population(y)
        if pop is not None:
            bad = {r for r in values if sum(values[r][y].values()) != pop.get(r)}
            if bad != changed_regions(y):
                raise ValueError(f"{y}: totals differ from the census database in {sorted(bad)}")
            for r in sorted(bad):
                published = sum(values[r][y].values())
                moved = abs(published - pop[r]) / published
                print(f"  {y} {r}: territory differs from today's by {moved:.3%} of its people")
                if moved >= 0.01:
                    raise ValueError(f"{y} {r}: territorial change of {moved:.2%} is not small")
    rows = []
    levels = dict(zip(hu["region_id"], hu["level"]))
    for rid, by_year in values.items():
        for y, vals in by_year.items():
            tot = sum(vals.values())
            rows += [dict(region_id=rid, level=levels[rid], boundary_version=BV, year=y, layer=LAYER,
                          variable=VARIABLE, category=k, value=v, share=v / tot, source_id=SOURCE_ID)
                     for k, v in vals.items() if v]
    # every other region of the NUTS 0/2/3 catalogue: 'no data' (every year covers the whole geometry)
    for y in YEARS:
        covered = {r["region_id"] for r in rows if r["year"] == y}
        rows += [dict(region_id=rid, level=lvl, boundary_version=BV, year=y, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid, lvl in zip(reg["region_id"], reg["level"])
                 if lvl in ("NUTS0", "NUTS2", "NUTS3") and rid not in covered]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels_en}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    df, labels = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"{NAME}.parquet"
    df.to_parquet(out, index=False)
    (args.out_dir / f"{NAME}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(out, len(df), "rows;", df.groupby(["year", "level"])["region_id"].nunique().to_dict())
    hu = df[df["region_id"] == "HU"]
    print(hu.pivot_table(index="category", columns="year", values="value", aggfunc="sum").to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
