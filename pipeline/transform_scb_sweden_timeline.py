"""Sweden, SCB older years (download_scb_sweden_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/sverige/scb_timeline/*.json
Writes  data/processed/sverige_scb_timeline.parquet and the .labels_en.json sidecar

Same variables, regions and rules as transform_scb_sweden.py (the newest year), one block per year:
  country_of_birth            BE0101E/FolkmRegFlandK: the 21 counties (= NUTS 3) and 290 municipalities (LAU) as
                              published; Sweden (NUTS 0) and the NUTS 2 regions as sums of their counties (the table
                              has no national row). Names as published in each year's English edition.
  foreign_swedish_background  BE0101Q/UtlSvBakgFin: the published cells of every age and both sexes summed per region
                              (the table has no total row), same regions.
Before 2025 SCB published exact counts (no Cell Key noise), so every total is the sum of its categories.
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row in every year.

Years: every year downloaded (2000, the first position of the timeline, Q125, and config/timeline.yaml: 2001, 2006,
2011, 2016, 2021). UtlSvBakgFin starts in 2002, so foreign_swedish_background has no 2000 or 2001. Each year is published in the regional division of 1 January of the following
year (SCB table note), so a change in force on 1 January D affects the years up to D-2. Changes since 2000 (SCB's
municipality and county codes; checked against the 2000 and 2001 cubes, whose county totals differ from the sums of their
municipalities exactly where Heby sits):
  - 1 January 2003: Knivsta (0330) split from Uppsala (0380). In 2000 and 2001 Knivsta is empty and Uppsala includes it: both
    municipalities are 'no data' (never split, their sum shown on neither).
  - 1 January 2007: Heby (0331, whole municipality) moved from Västmanland county (19) to Uppsala county (03). Up to 2005
    Heby is published under 0331 but counted in county 19: both counties (SE121, SE125) are 'no data'; Heby itself and
    the NUTS 2 region Östra Mellansverige (SE12, which holds both counties) keep their figures. Heby holds 4.5 % of the
    people of the old Uppsala county and 5.2 % of the old Västmanland county (2005, SCB totals of the same cube,
    printed by pipeline/historic_members_se.py), a real redraw: the two counties as published go on the historic
    units SE-HIST-03 and SE-HIST-19 (SEHIST, NUTS 3; config/historic_units/se.yaml, user decision 2026-12-10), whose
    LAU 2024 membership historic_members_se.py derives from the same cubes. In the other years both units are 'no data'
    (each year of the timeline covers every unit of the versions it uses).
Every county kept must equal the sum of its municipalities (checked).
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "sverige/scb_timeline"
RAW = schema.RAW_DIR / "sverige" / "scb_timeline"
OUT = schema.PROCESSED_DIR / "sverige_scb_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "sverige_scb_timeline.labels_en.json"
LAYER = "culture"
# (first year in the new division = 1 January D, municipalities 'no data' before it, counties 'no data' before it)
BOUNDARY_CHANGES = [(2003, {"0330", "0380"}, set()), (2007, set(), {"03", "19"})]
HIST_VERSION = "SEHIST"     # counties in an older division: unit SE-HIST-<county code> (config/historic_units/se.yaml)


def gaps(year: int) -> tuple[set[str], set[str]]:
    """SCB municipality and county codes whose territory in `year` (division of 1 January year+1) differs from 2024."""
    munis, counties = set(), set()
    for first, m, c in BOUNDARY_CHANGES:
        if year + 1 < first:
            munis |= m
            counties |= c
    return munis, counties


def cube(path: Path) -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    j = json.loads(path.read_text(encoding="utf-8"))
    dims = j["id"]
    cats = [list(j["dimension"][d]["category"]["index"]) for d in dims]
    df = pd.DataFrame(list(itertools.product(*cats)), columns=dims)
    df["value"] = j["value"]
    return df, {d: j["dimension"][d]["category"]["label"] for d in dims}


def regions(wide: pd.DataFrame, lau: pd.DataFrame, year: int) -> list[tuple[str, str, dict]]:
    """(level, boundary version, {region_id: leaves}) from a frame indexed by SCB region code; the regions of
    gaps(year) are left out (-> 'no data')."""
    counties = [r for r in wide.index if len(r) == 2 and r != "00"]
    municipalities = [r for r in wide.index if len(r) == 4]
    county_nuts3 = lau.drop_duplicates("county").set_index("county")["nuts3"]
    if set(municipalities) != set(lau.index) or set(counties) != set(county_nuts3.index):
        raise ValueError("regions differ from LAU 2024 / counties")
    gap_munis, gap_counties = gaps(year)
    if len({county_nuts3[c][:4] for c in gap_counties}) > 1:
        raise ValueError(f"{year}: territory moved between NUTS 2 regions {gap_counties}")
    for c in counties:      # a county kept must hold exactly its 2024 municipalities
        diff = wide.loc[c].sum() - wide.loc[[m for m in municipalities if m[:2] == c]].sum().sum()
        if (diff != 0) != (c in gap_counties):
            raise ValueError(f"{year}: county {c} differs from the sum of its municipalities by {diff}")
    n3 = wide.loc[counties].set_axis([county_nuts3[c] for c in counties])
    n2 = n3.groupby(n3.index.str[:4]).sum()
    return [("NUTS0", "NUTS2024", {"SE": n3.sum()}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
            ("NUTS3", "NUTS2024", {county_nuts3[c]: wide.loc[c] for c in counties if c not in gap_counties}),
            ("NUTS3", HIST_VERSION, {f"SE-HIST-{c}": wide.loc[c] for c in sorted(gap_counties)}),
            ("LAU", "LAU2024", {lau.at[m, "lau_id"]: wide.loc[m] for m in municipalities if m not in gap_munis})]


def birth(path: Path, lau: pd.DataFrame, year: int):
    df, labels = cube(path)
    lab = {k: v.strip() for k, v in labels["Fodelseregion"].items()}
    wide = df.pivot(index="Region", columns="Fodelseregion", values="value").fillna(0.0)
    cols = [c for c in wide.columns if c != "TOTfod"]
    gap = (wide["TOTfod"] - wide[cols].sum(axis=1)).abs().max()
    if gap > 0:
        raise ValueError(f"{path.name}: total differs from the sum of countries by {gap}")
    return "country_of_birth", regions(wide[cols], lau, year), lab


def background(paths: list[Path], lau: pd.DataFrame, year: int):
    frames, lab = [], {}
    for p in paths:
        df, labels = cube(p)
        frames.append(df)
        lab = {k: v.strip()[:1].upper() + v.strip()[1:] for k, v in labels["UtlBakgrund"].items()}
    df = pd.concat(frames)
    wide = df.groupby(["Region", "UtlBakgrund"])["value"].sum().unstack().fillna(0.0)
    if wide.loc["00"].sum() != wide.loc[[r for r in wide.index if len(r) == 2 and r != "00"]].sum().sum():
        raise ValueError("background: country total differs from the sum of counties")
    return "foreign_swedish_background", regions(wide.drop(index="00"), lau, year), lab


def transform() -> tuple[pd.DataFrame, dict]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("SE_")].copy()
    lau["muni"] = lau["lau_id"].str[3:]
    lau["county"] = lau["muni"].str[:2]
    lau = lau.set_index("muni")
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv", f"{HIST_VERSION}.regions.csv")])
    years = sorted({int(m.group(1)) for p in RAW.glob("*.json") if (m := re.search(r"_(\d{4})", p.name))})
    rows, labels = [], {}
    for year in years:
        blocks = [birth(RAW / f"FolkmRegFlandK_{year}.json", lau, year)]
        if bg := sorted(RAW.glob(f"UtlSvBakgFin_{year}_*.json")):     # the table starts in 2002
            blocks.append(background(bg, lau, year))
        for variable, levels, lab in blocks:
            labels.setdefault(variable, {})
            for level, bv, series in levels:
                for rid, s in series.items():
                    s = s[s > 0]
                    tot = s.sum()
                    for code, v in s.items():
                        labels[variable][lab[code]] = lab[code]
                        rows.append(dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                                         variable=variable, category=lab[code], value=v, share=v / tot,
                                         source_id=SOURCE_ID))
                have = set(series)
                rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                         if rid not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out-dir", type=Path, default=None, help="write here instead of data/processed")
    args = ap.parse_args()
    out, labels_out = OUT, LABELS_OUT
    if args.out_dir:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        out, labels_out = args.out_dir / OUT.name, args.out_dir / LABELS_OUT.name
    df, labels = transform()
    df.to_parquet(out, index=False, compression="zstd")
    labels_out.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows; years", sorted(df["year"].unique()), "; categories",
          d.groupby(["variable", "year"])["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
