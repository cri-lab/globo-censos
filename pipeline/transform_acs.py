"""ACS 1-year 2025 and 5-year 2020-2024 (raw Table-Based Summary Files) -> common long format (data/processed/).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_acs.py [B03002 ...]   (no args: all configured tables)

Reads data/raw/eeuu/acs1_2025/ and data/raw/eeuu/acs5_2024/ ({acsdt<1|5>y<year>-<table>.dat, Table_Shells}).
Writes data/processed/eeuu_acs_<table>.{csv,parquet} with the county and state levels (Q3) and the nation
(the published United States record, 0100000US, region_id `US`).

Newest data first (QUESTIONS.md Q58): each region gets the 1-year 2025 estimate when the Census publishes one
for it (the nation, every state and the counties of 65,000 people or more, with every leaf of the table present); the
other counties keep the 5-year 2020-2024 estimate. Same tables, same labels and universes (checked: the
2025 1-year and 2024 5-year table shells are identical for every table used); `year` and `source_id` tell
each region's release. Figures are never mixed within a region.

Categories are the table leaves under the name published by the Census (rule 3),
prefixed by the chain of parent branches exactly as published. Nothing is grouped.
Geometry regions without data (empty or zero total) -> category 'no data'.

Puerto Rico (2026-12-07): the U.S. tables B05012, B05006 and B05001 leave Puerto Rico empty; the Census publishes
it in its own tables (B05012PR, B05006PR, B05001PR: same structure, universe the population of Puerto Rico, the
countries of birth coarser). A table configured with `pr_parts` fills the state 72 and its 78 municipios from them,
newest release first, as for the other regions. Categories as published by each table.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

# (product, release year), newest first: 1-year 2025 where published, else 5-year 2020-2024.
PRODUCTS = [(1, 2025), (5, 2024)]
BOUNDARY_VERSION = "CB2024"


def raw_dir(product: int, year: int) -> Path:
    return schema.RAW_DIR / "eeuu" / f"acs{product}_{year}"


def source_id(product: int, year: int) -> str:
    return f"eeuu/acs{product}_{year}"

# GEO_ID prefix. The nation (summary level 010, GEO_ID 0100000US = the 50 states and DC, without Puerto Rico) is
# written with region_id NATION_ID, the GEOID of the CB2024 nation geometry (transform_boundaries_us.py): the figure
# published by the Census Bureau for the United States, never a sum of states.
LEVELS = {"county": "0500000US", "state": "0400000US", "nation": "0100000US"}
NATION_ID = "US"
PR_STATE = "72"   # Puerto Rico: state FIPS, prefix of its municipios
TOTAL = 1

# table -> configuration. "leaves": explicit list of leaf variables, or "auto" (every row whose
# next row is not deeper). "fmt": csv|parquet (parquet for large tables).
TABLES = {
    "B03002": {
        "layer": "culture",
        "variable": "race_hispanic_origin",
        # non-Hispanic by race (003-009, 009 not broken down) + Hispanic/Latino (012, total not broken down)
        "leaves": [3, 4, 5, 6, 7, 8, 9, 12],
        "fmt": "csv",
    },
    "B04006": {
        # Ancestry: a person may report up to two; B04006_001 is the total population and
        # the leaves sum to MORE than that (responses, not people) -> share = responses / sum of
        # published responses (sums to 1). The `value` figures are the published ones, untouched.
        "layer": "culture",
        "variable": "ancestry",
        "share_base": "leaf_sum",
        "leaves": "auto",
        "fmt": "parquet",
    },
    "B05006": {
        # Foreign-born population by country of birth (universe: foreign-born only;
        # U.S.-born people are not in the table). In small counties the published leaves
        # do not sum exactly to B05006_001 (ACS sampling/control noise) -> share = value /
        # sum of published leaves; `value` untouched.
        "layer": "culture",
        "share_base": "leaf_sum",
        "variable": "foreign_born_place_of_birth",
        "leaves": "auto",
        "fmt": "parquet",
    },
    "B05012_B05006": {
        # Place of birth on the same scale as Europe's country of birth (user request 2026-11-26,
        # PROGRESS S1): the published "Native" row of B05012 (Nativity in the United States) plus
        # the countries of birth of B05006, both from the same ACS 5-year release and both with the
        # total population as universe (B05012_003 Foreign-born = B05006_001). Nothing is derived
        # or subtracted; share = value / (Native + sum of the published B05006 leaves), so shares
        # are of the whole population, as in Eurostat's table. Main variable of the US birthplace
        # mode; B05006 alone (foreign-born only) stays as a variant.
        "layer": "culture",
        "variable": "nativity_place_of_birth",
        "share_base": "leaf_sum",
        "parts": [("B05012", [2]), ("B05006", "auto")],
        "pr_parts": [("B05012PR", [2]), ("B05006PR", "auto")],
        "fmt": "parquet",
    },
    "C16001": {
        # Language spoken at home, population aged 5+. Categories = published level-1 rows
        # (each language/language group with its total); the breakdown by English proficiency
        # (level 2) is omitted because it is not a language. Nothing is grouped.
        # B16001 (more detailed, ~40 languages) only has state-level data: counties are
        # empty, which is why C16001 is used (it covers county and state).
        "layer": "language",
        "variable": "language_at_home",
        "leaves": [2, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36],
        "fmt": "csv",
    },
    "B05001": {
        # Citizenship status (nativity and citizenship status). NOT nationality by country: the
        # Census does not publish citizenship by country at county/state level (B05002/B05007
        # only cover the foreign-born). Exhaustive partition of the total population.
        "layer": "culture",
        "variable": "citizenship",
        "leaves": "auto",
        "pr_parts": [("B05001PR", "auto")],
        "fmt": "csv",
    },
}


def load_labels(table: str, product: int = 5, year: int = 2024) -> dict[int, tuple[str, int]]:
    """num -> (label, indentation) from Table_Shells."""
    out = {}
    with open(raw_dir(product, year) / f"ACS{year}{product}YR_Table_Shells.txt", encoding="utf-8") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("|")
            if parts[0] == table:
                out[int(parts[3].split("_")[1])] = (parts[4], int(parts[2]))
    return out


def auto_leaves(labels: dict[int, tuple[str, int]]) -> list[int]:
    nums = sorted(labels)
    return [n for i, n in enumerate(nums)
            if n != TOTAL and (i + 1 == len(nums) or labels[nums[i + 1]][1] <= labels[n][1])]


def category_names(labels: dict[int, tuple[str, int]], leaves: list[int]) -> dict[int, str]:
    """Published label prefixed by the chain of parent branches (as published)."""
    names = {}
    for n in leaves:
        label, indent = labels[n]
        chain = [label.rstrip(":")]
        want = indent - 1
        for m in range(n - 1, 0, -1):
            if want >= 1 and labels[m][1] == want:
                chain.append(labels[m][0].rstrip(":"))
                want -= 1
        names[n] = ": ".join(reversed(chain))
    return names


def read_part(table: str, leaves_cfg, product: int, year: int) -> tuple[pd.DataFrame, list[str], dict[str, str], str]:
    """Raw columns of one table: (frame with GEO_ID, total and leaf columns, leaf columns, names, total column)."""
    labels = load_labels(table, product, year)
    leaves = auto_leaves(labels) if leaves_cfg == "auto" else leaves_cfg
    names = category_names(labels, leaves)
    assert len(set(names.values())) == len(leaves), "duplicate category names"
    tcol = f"{table}_E{TOTAL:03d}"
    lcols = [f"{table}_E{n:03d}" for n in leaves]
    raw = pd.read_csv(raw_dir(product, year) / f"acsdt{product}y{year}-{table.lower()}.dat", sep="|", dtype=str,
                      usecols=["GEO_ID", tcol] + lcols)
    return raw, lcols, {f"{table}_E{n:03d}": names[n] for n in leaves}, tcol


def transform(table: str) -> pd.DataFrame:
    """Newest release per region (PRODUCTS order); regions without any release -> 'no data'."""
    frames, done, valid_all = [], {lvl: set() for lvl in LEVELS}, {lvl: set() for lvl in LEVELS}
    for k, (product, year) in enumerate(PRODUCTS):
        if not (raw_dir(product, year) / f"acsdt{product}y{year}-{table.split('_')[0].lower()}.dat").exists():
            continue
        df = transform_release(table, product, year, strict=k < len(PRODUCTS) - 1)
        for level in LEVELS:
            d = df[df["level"] == level]
            valid_all[level].update(d["region_id"])
            real = d[(d["category"] != schema.NO_DATA_CATEGORY) & ~d["region_id"].isin(done[level])]
            frames.append(real)
            done[level] |= set(real["region_id"])
    pr_parts = TABLES[table].get("pr_parts")
    for k, (product, year) in enumerate(PRODUCTS if pr_parts else []):
        if not (raw_dir(product, year) / f"acsdt{product}y{year}-{pr_parts[0][0].lower()}.dat").exists():
            continue
        df = transform_release(table, product, year, strict=k < len(PRODUCTS) - 1, parts=pr_parts)
        for level in ("county", "state"):
            d = df[(df["level"] == level) & df["region_id"].str.startswith(PR_STATE)]
            real = d[(d["category"] != schema.NO_DATA_CATEGORY) & ~d["region_id"].isin(done[level])]
            frames.append(real)
            done[level] |= set(real["region_id"])
    for level in LEVELS:
        missing = sorted(valid_all[level] - done[level])
        frames.append(pd.DataFrame({"region_id": missing, "level": level, "boundary_version": BOUNDARY_VERSION,
                                    "year": PRODUCTS[-1][1], "layer": TABLES[table]["layer"],
                                    "variable": TABLES[table]["variable"], "category": schema.NO_DATA_CATEGORY,
                                    "value": float("nan"), "share": float("nan"),
                                    "source_id": source_id(*PRODUCTS[-1])}))
    return pd.concat(frames, ignore_index=True)[schema.COLUMNS]


def transform_release(table: str, product: int, year: int, strict: bool = False, parts=None) -> pd.DataFrame:
    """One release. strict: a region counts only when every leaf is published (else it falls to the next release).
    parts: tables to read instead of the configured ones (Puerto Rico's own tables)."""
    cfg = TABLES[table]
    parts = parts or cfg.get("parts") or [(table, cfg["leaves"])]
    raw, lcols, colnames, tcol = None, [], {}, None
    for t, leaves_cfg in parts:
        r, lc, cn, tc = read_part(t, leaves_cfg, product, year)
        if raw is None:
            raw, tcol = r, tc
        else:
            raw = raw.merge(r.drop(columns=[tc]), on="GEO_ID", how="outer")
        lcols += lc
        colnames.update(cn)
    assert len(set(colnames.values())) == len(colnames), "duplicate category names across tables"
    frames = []
    for level, prefix in LEVELS.items():
        sub = raw[raw["GEO_ID"].str.startswith(prefix)].copy()
        sub["region_id"] = sub["GEO_ID"].str[len(prefix):]
        if level == "nation":
            sub = sub[sub["GEO_ID"] == prefix].assign(region_id=NATION_ID)
        catalog = pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}_{level}.regions.csv", dtype=str)
        valid = set(catalog["region_id"])
        extra = (~sub["region_id"].isin(valid)).sum()
        if extra:
            print(f"  warning: {extra} {level} regions outside catalog {BOUNDARY_VERSION} dropped")
        sub = sub[sub["region_id"].isin(valid)].reset_index(drop=True)
        if cfg.get("share_base") == "leaf_sum":
            total = sub[lcols].apply(pd.to_numeric, errors="coerce").sum(axis=1, min_count=1)
        else:
            total = pd.to_numeric(sub[tcol], errors="coerce")
        ok = total.notna() & (total > 0)
        if strict:
            ok &= sub[lcols].apply(pd.to_numeric, errors="coerce").notna().all(axis=1)
        wide = sub.loc[ok, ["region_id"] + lcols].copy()
        wide.columns = ["region_id"] + [colnames[c] for c in lcols]
        long = wide.melt(id_vars="region_id", var_name="category", value_name="value")
        long["value"] = pd.to_numeric(long["value"], errors="coerce")
        long["share"] = long["value"] / long["region_id"].map(dict(zip(sub.loc[ok, "region_id"], total[ok])))
        nodata_ids = sorted(valid - set(sub.loc[ok, "region_id"]))
        nodata = pd.DataFrame({"region_id": nodata_ids, "category": schema.NO_DATA_CATEGORY,
                               "value": float("nan"), "share": float("nan")})
        part = pd.concat([long, nodata], ignore_index=True)
        part["level"] = level
        part["boundary_version"] = BOUNDARY_VERSION
        part["year"] = year
        part["layer"] = cfg["layer"]
        part["variable"] = cfg["variable"]
        part["source_id"] = source_id(product, year)
        frames.append(part)
    return pd.concat(frames, ignore_index=True)[schema.COLUMNS]


def main(argv: list[str]) -> int:
    schema.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for table in argv or list(TABLES):
        df = transform(table)
        out = schema.PROCESSED_DIR / f"eeuu_acs_{table}.{TABLES[table]['fmt']}"
        if out.suffix == ".parquet":
            schema.coerce(df).to_parquet(out, index=False)
        else:
            df.to_csv(out, index=False)
        real = df[df["category"] != schema.NO_DATA_CATEGORY]
        print(f"Saved: {out} ({len(df)} rows, {df['region_id'].nunique()} regions, "
              f"{out.stat().st_size / 1e6:.1f} MB); regions by release:",
              real.drop_duplicates(["level", "region_id"]).groupby(["level", "year"]).size().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
