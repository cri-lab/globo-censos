"""Norway, SSB older years (download_ssb_norway_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84, Q125).

Reads   data/raw/norge/ssb_timeline/ (source norge/ssb_timeline) and data/raw/norge/ssb_05185_timeline/
        (source norge/ssb_05185_timeline, the timeline of norge/ssb_05185)
Writes  data/processed/norge_ssb_timeline.parquet and the .labels_en.json sidecar

Same variables and rules as transform_ssb_norway.py (citizenship_country) and transform_ssb_norway_foreign_born.py
(foreign_born_country_of_birth, foreign-born only), one block per year at 1 January, names as published in SSB's
English edition (rule 3):

- citizenship_country, every year from 2016 (table 11366, which starts in 2016): the municipalities of each year are put on
  the LAU 2024 division with SSB's official code changes (KLASS 131). Old and 2024 codes linked by a change form a
  group; a 2024 municipality gets the year's figures only when its group is one old municipality and one 2024
  municipality (unchanged, renamed or renumbered, e.g. moved to another county); merged or split municipalities
  stay 'no data' (nothing is ever split or reallocated). The 2024 counties (= NUTS 3 units) and NUTS 2 units are sums
  of the year's municipalities, kept only when every group touching them lies entirely inside them (a merger inside
  one county keeps the county; a municipality split between two counties, or moved between them, leaves both
  out unless it maps one to one). SSB rounds counts of one and two persons in counties and municipalities, so sums can differ slightly
  from the published county figures; shares are of the published categories, as in the newest year.
- citizenship_country, Norway (NUTS 0), from table 05196 for the years before 11366 starts (2000-2015): whole
  population, every citizenship; the countries must add up to the published total "999".
- foreign_born_country_of_birth, Norway (NUTS 0), every timeline year, 2000 included (table 05185): foreign-born only; the countries
  must add up exactly to the published total of the foreign-born.

A (region, variable, year) already given with data by another processed file is 'no data' here, so none is ever
repeated: Norway's NUTS 0 in 2011, 2016 and 2021 (Eurostat national series, europa/eurostat_migr_pop_timeline) and
its NUTS 2 and NUTS 3 units in 2021 (Eurostat 2021 census hub, europa/eurostat_cens_21ctz_r3, same reference date).
Every other region of the catalogue at the levels used in a year gets an explicit 'no data' row.
"""
from __future__ import annotations

import itertools
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "norge" / "ssb_timeline"
RAW_FB = schema.RAW_DIR / "norge" / "ssb_05185_timeline"
SOURCE_ID = "norge/ssb_timeline"
SOURCE_FB = "norge/ssb_05185_timeline"
OUT = schema.PROCESSED_DIR / "norge_ssb_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "norge_ssb_timeline.labels_en.json"
LAYER = "culture"
CITIZENSHIP, FOREIGN_BORN = "citizenship_country", "foreign_born_country_of_birth"
BV = "NUTS2024"
BUSY: set[tuple[str, str, int]] = set()    # filled by transform() from taken()


def have_raw() -> bool:
    return all((r / "SOURCE.md").is_file() for r in (RAW, RAW_FB)) and any(RAW.glob("11366_*.json"))


def cube(path: Path) -> tuple[pd.DataFrame, dict]:
    j = json.loads(path.read_text(encoding="utf-8"))
    dims = j["id"]
    cats = [list(j["dimension"][d]["category"]["index"]) for d in dims]
    df = pd.DataFrame(list(itertools.product(*cats)), columns=dims)
    df["value"] = j["value"]
    labels = {d: {k: v.strip() for k, v in j["dimension"][d]["category"]["label"].items()} for d in dims}
    return df, labels


def taken(out: Path) -> set[tuple[str, str, int]]:
    """(region, variable, year) of Norway given with data by another processed file."""
    busy = set()
    for path in sorted(schema.PROCESSED_DIR.glob("*")):
        if path.suffix not in (".csv", ".parquet") or path.stem == out.stem:
            continue
        cols = ["region_id", "level", "variable", "year", "category"]
        df = pd.read_parquet(path, columns=cols) if path.suffix == ".parquet" else pd.read_csv(path, usecols=cols, dtype=str)
        df = df[df["region_id"].astype(str).str.match(r"NO(_|\d|$)")
                & (df["category"].astype(str) != schema.NO_DATA_CATEGORY)]
        busy |= {(str(r), str(v), int(float(y))) for r, v, y in df[["region_id", "variable", "year"]].drop_duplicates().itertuples(index=False)}
    return busy


def groups(year: int, old: set[str], new: set[str]) -> list[tuple[list[str], list[str]]]:
    """Groups of (municipality codes of `year`, LAU 2024 municipality codes) linked by SSB's code changes (KLASS 131)."""
    changes = json.loads((RAW / f"klass_131_changes_{year}.json").read_text(encoding="utf-8"))["codeChanges"]
    parent: dict[str, str] = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for c in changes:
        parent[find(c["oldCode"])] = find(c["newCode"])
    members: dict[str, list[str]] = {}
    for code in old | new:
        members.setdefault(find(code), []).append(code)
    out = []
    for codes in members.values():
        o, n = sorted(c for c in codes if c in old), sorted(c for c in codes if c in new)
        if o and not n:
            raise ValueError(f"{year}: municipalities {o} reach no LAU 2024 code")
        out.append((o, n))
    return out


def sums(wide: pd.DataFrame, grps: list, unit: pd.Series) -> dict:
    """Unit (NUTS 3 or NUTS 2 of each 2024 municipality) -> sum of the year's municipalities, for the units whose
    groups all lie entirely inside them (every 2024 municipality of the unit in such a group, none empty)."""
    inside: dict[str, list] = {}
    bad = set()
    for o, n in grps:
        units = set(unit[n])
        if len(units) > 1 or not o:
            bad |= units
        else:
            inside.setdefault(units.pop(), []).extend(o)
    return {u: wide.loc[o].sum() for u, o in sorted(inside.items()) if u not in bad}


def series_rows(variable: str, year: int, level: str, series: dict, lab: dict, labels: dict) -> list[dict]:
    rows = []
    for rid, s in series.items():
        if (rid, variable, year) in BUSY:
            continue
        s = s[s > 0]
        tot = s.sum()
        for code, v in s.items():
            labels.setdefault(variable, {})[lab[code]] = lab[code]
            rows.append(dict(region_id=rid, level=level, boundary_version=BV if level != "LAU" else "LAU2024",
                             year=year, layer=LAYER, variable=variable, category=lab[code], value=float(v),
                             share=v / tot, source_id=SOURCE_FB if variable == FOREIGN_BORN else SOURCE_ID))
    return rows


def no_data(variable: str, year: int, level: str, have, cat: pd.DataFrame) -> list[dict]:
    bv = "LAU2024" if level == "LAU" else BV
    return [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None,
                 source_id=SOURCE_FB if variable == FOREIGN_BORN else SOURCE_ID)
            for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
            if rid not in have or (rid, variable, year) in BUSY]


def regional(year: int, cat: pd.DataFrame, labels: dict) -> list[dict]:
    df, lab = cube(RAW / f"11366_{year}.json")
    if set(df["Tid"]) != {str(year)}:
        raise ValueError(f"11366_{year}: periods {set(df['Tid'])}")
    wide = df.pivot(index="Region", columns="Statsborg", values="value").fillna(0.0)
    wide = wide[wide.sum(axis=1) > 0]
    munis = {r for r in wide.index if re.fullmatch(r"\d{4}", r)}
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("NO_")].assign(muni=lambda d: d["lau_id"].str[3:]).set_index("muni")
    grps = groups(year, munis, set(lau.index))
    if abs(wide.loc[sorted(munis)].values.sum() - wide.loc["0"].sum()) > 0.002 * wide.loc["0"].sum():
        raise ValueError(f"11366_{year}: municipalities do not add up to Norway")
    lau_series = {lau.at[n[0], "lau_id"]: wide.loc[o[0]] for o, n in grps if len(o) == 1 and len(n) == 1}
    n3 = sums(wide, grps, lau["nuts3"])
    n2 = sums(wide, grps, lau["nuts3"].str[:4])
    l = lab["Statsborg"]
    rows = []
    for level, series in (("NUTS2", n2), ("NUTS3", n3), ("LAU", lau_series)):
        rows += series_rows(CITIZENSHIP, year, level, series, l, labels)
        rows += no_data(CITIZENSHIP, year, level, series, cat)
    return rows


def national_citizenship(year: int) -> tuple[pd.Series, dict]:
    df, lab = cube(RAW / f"05196_{year}.json")
    s = df.set_index("Statsbrgskap")["value"].fillna(0.0)
    total = s.pop("999")
    if s.sum() != total:
        raise ValueError(f"05196_{year}: citizenships add up to {s.sum()}, total {total}")
    return s, lab["Statsbrgskap"]


def foreign_born(year: int) -> tuple[pd.Series, dict]:
    df, lab = cube(RAW_FB / f"05185_{year}.json")
    t, _ = cube(RAW_FB / f"05185_total_{year}.json")
    s = df.set_index("Landbakgrunn")["value"].fillna(0.0)
    (total,) = t["value"]
    if s.sum() != total:
        raise ValueError(f"05185_{year}: countries add up to {s.sum()}, published total {total}")
    return s, lab["Landbakgrunn"]


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    BUSY.clear()
    BUSY.update(taken(OUT))
    rows, labels = [], {}
    for path in sorted(RAW.glob("11366_*.json")):
        rows += regional(int(path.stem[-4:]), cat, labels)
    for raw, prefix, variable, read in ((RAW, "05196", CITIZENSHIP, national_citizenship),
                                        (RAW_FB, "05185", FOREIGN_BORN, foreign_born)):
        for path in sorted(raw.glob(f"{prefix}_[0-9][0-9][0-9][0-9].json")):
            year = int(path.stem[-4:])
            if ("NO", variable, year) in BUSY:
                continue
            s, lab = read(year)
            rows += series_rows(variable, year, "NUTS0", {"NO": s}, lab, labels)
            rows += no_data(variable, year, "NUTS0", {"NO"}, cat)
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False, compression="zstd")
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions with data",
          d.drop_duplicates(["variable", "year", "level", "region_id"]).groupby(["variable", "year", "level"]).size().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
