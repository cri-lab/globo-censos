r"""Political Regimes of the World v3.0 -> form-of-government mode (layer `politics`, variable `regime_type`).

User decision 2026-12-09 (QUESTIONS.md Q165): the "Politics" group gets a form-of-government mode from this academic
dataset, used as published. One category per country and year: the regime type of `regimenarrowcat`, and for
democracies (`democracy` = 1) whether the country is a republic, a monarchy or a hybrid (`monarchy`), written as
"<regime type>, <republic|monarchy|hybrid>" with the codebook's labels. Each region of a country gets its
country's category with value 1 and share 1 (a national attribute, not a count: nothing is split).

Geometry (the units the map draws for each country at country level):
- NUTS 2024 NUTS 0 for the countries in it; Turkey only through its Thracian NUTS 3 regions (TR211-TR213, the part of
  Turkey the map covers); Ukraine and Andorra as one unit each (UAADM2017, ADADM2007: user request 2026-12-10), as NUTS 0 `UA` is not drawn;
- Armenia, Belarus, Georgia, Moldova and Russia as one unit each (their *ADM* NUTS 0 catalogs); the units drawn apart
  from Georgia and Moldova (Abkhazia, South Ossetia, Transnistria, Bender), outside the government's control and
  apart in the census figures too, get `no data`;
- Monaco and San Marino as one unit; the United Kingdom's four nations (UKCTRY2023); the United
  States (CB2024 nation) and Canada (CA2021 country).
- Greenland, the Faroe Islands, Jersey, Guernsey, the Isle of Man and Gibraltar are not in the dataset (not
  independent): no rows, drawn grey (user decision 2026-12-09).
- Serbia and Montenegro 2000-2005: the dataset's "Yugoslavia, Fed. Rep." (the state of both until 2006). Kosovo is
  in the dataset from 2008 (earlier years `no data`).

Every geometry is covered for every year (the rest `no data`), as validate.py requires.
Outputs: one file per map area (europe, uk, canada, us), each with the newest year (2024) and a `_timeline` file
(2000-2023), plus .labels_en.json sidecars (English names of the categories).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_prw_regimes.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "world" / "prw_regimes" / "Anckarfredrikssonepsdatafinal3.0.xlsx"
SOURCE_ID = "world/prw_regimes"
TIMELINE_SOURCE_ID = "world/prw_regimes_timeline"
LAYER, VARIABLE = "politics", "regime_type"
FIRST_YEAR = 2000

# Codebook labels.
NARROW = {0: "Parliamentarism", 1: "Semi-presidentialism", 2: "Presidentialism", 3: "Semi-monarchy",
          4: "Single-party rule", 5: "Multi-party authoritarian rule", 6: "Personalist rule", 7: "Military rule",
          8: "Absolute monarchy", 9: "Monarchic oligarchy", 10: "Other oligarchy",
          99: "Occupation, civil war or otherwise unclear"}
MONARCHY = {0: "republic", 1: "monarchy", 2: "hybrid"}
# English names shown on the map (display only; the processed data keep the codebook's labels).
LABELS_EN = {
    "Parliamentarism, republic": "Parliamentary republic",
    "Parliamentarism, monarchy": "Parliamentary monarchy",
    "Parliamentarism, hybrid": "Parliamentary system (hybrid head of state)",
    "Semi-presidentialism, republic": "Semi-presidential republic",
    "Presidentialism, republic": "Presidential republic",
    "Semi-monarchy, monarchy": "Semi-monarchy",
    "Parliamentarism": "Parliamentary system",
}

# Dataset abbreviation -> (map area, boundary_version, level, region_ids).
UNITS = {
    "AND": [("europe", "ADADM2007", "NUTS0", ["AD"])], "ALB": [("europe", "NUTS2024", "NUTS0", ["AL"])],
    "ARM": [("europe", "AMADM2024", "NUTS0", ["AM"])], "AUT": [("europe", "NUTS2024", "NUTS0", ["AT"])],
    "BIH": [("europe", "NUTS2024", "NUTS0", ["BA"])], "BEL": [("europe", "NUTS2024", "NUTS0", ["BE"])],
    "BGR": [("europe", "NUTS2024", "NUTS0", ["BG"])], "BLR": [("europe", "BYADM2019", "NUTS0", ["BY"])],
    "CHE": [("europe", "NUTS2024", "NUTS0", ["CH"])], "CYP": [("europe", "NUTS2024", "NUTS0", ["CY"])],
    "CZE": [("europe", "NUTS2024", "NUTS0", ["CZ"])], "DEU": [("europe", "NUTS2024", "NUTS0", ["DE"])],
    "DNK": [("europe", "NUTS2024", "NUTS0", ["DK"])], "EST": [("europe", "NUTS2024", "NUTS0", ["EE"])],
    "ESP": [("europe", "NUTS2024", "NUTS0", ["ES"])], "FIN": [("europe", "NUTS2024", "NUTS0", ["FI"])],
    "FRA": [("europe", "NUTS2024", "NUTS0", ["FR"])], "GEO": [("europe", "GEADM2024", "NUTS0", ["GE"])],
    "GRC": [("europe", "NUTS2024", "NUTS0", ["EL"])], "HRV": [("europe", "NUTS2024", "NUTS0", ["HR"])],
    "HUN": [("europe", "NUTS2024", "NUTS0", ["HU"])], "IRL": [("europe", "NUTS2024", "NUTS0", ["IE"])],
    "ISL": [("europe", "NUTS2024", "NUTS0", ["IS"])], "ITA": [("europe", "NUTS2024", "NUTS0", ["IT"])],
    "KOS": [("europe", "NUTS2024", "NUTS0", ["XK"])], "LIE": [("europe", "NUTS2024", "NUTS0", ["LI"])],
    "LTU": [("europe", "NUTS2024", "NUTS0", ["LT"])], "LUX": [("europe", "NUTS2024", "NUTS0", ["LU"])],
    "LVA": [("europe", "NUTS2024", "NUTS0", ["LV"])], "MCO": [("europe", "MCADM2017", "country", ["MC"])],
    "MDA": [("europe", "MDADM2024", "NUTS0", ["MD"])], "MKD": [("europe", "NUTS2024", "NUTS0", ["MK"])],
    "MLT": [("europe", "NUTS2024", "NUTS0", ["MT"])], "MNT": [("europe", "NUTS2024", "NUTS0", ["ME"])],
    "NLD": [("europe", "NUTS2024", "NUTS0", ["NL"])], "NOR": [("europe", "NUTS2024", "NUTS0", ["NO"])],
    "POL": [("europe", "NUTS2024", "NUTS0", ["PL"])], "PRT": [("europe", "NUTS2024", "NUTS0", ["PT"])],
    "ROM": [("europe", "NUTS2024", "NUTS0", ["RO"])], "RUS": [("europe", "RUADM2017", "NUTS0", ["RU"])],
    "SMR": [("europe", "SMADM2017", "country", ["SM"])], "SRB": [("europe", "NUTS2024", "NUTS0", ["RS"])],
    "SVN": [("europe", "NUTS2024", "NUTS0", ["SI"])], "SVK": [("europe", "NUTS2024", "NUTS0", ["SK"])],
    "SWD": [("europe", "NUTS2024", "NUTS0", ["SE"])], "TUR": [("europe", "NUTS2024", "NUTS3", ["TR211", "TR212", "TR213"])],
    "UKR": [("europe", "UAADM2017", "NUTS0", ["UA"])],
    "GBR": [("uk", "UKCTRY2023", "nation", None)],
    "CAN": [("canada", "CA2021", "country", ["01"])],
    "USA": [("us", "CB2024", "nation", ["US"])],
}
# The Federal Republic of Yugoslavia (Serbia and Montenegro until 2006) stands for both before they appear.
PREDECESSOR = {"SRB": "YUG", "MNT": "YUG"}
FILE_PREFIX = {"europe": "europa", "uk": "uk", "canada": "canada", "us": "eeuu"}


def catalog(bv: str, level: str) -> list[str]:
    path = schema.BOUNDARIES_DIR / f"{bv}.regions.csv"
    if not path.is_file():
        path = schema.BOUNDARIES_DIR / f"{bv}_{level}.regions.csv"
    cat = pd.read_csv(path, dtype=str, keep_default_na=False)
    ids = sorted(cat.loc[cat["level"] == level, "region_id"])
    if not ids:
        raise ValueError(f"empty catalog for ({bv}, {level})")
    return ids


def category(row) -> str:
    narrow = NARROW[int(row.regimenarrowcat)]
    # Democracies without the republic/monarchy flag (Armenia 2018-2024 in v3.0) keep the regime type alone.
    if int(row.democracy) == 1 and int(row.regimenarrowcat) in (0, 1, 2, 3) and pd.notna(row.monarchy):
        return f"{narrow}, {MONARCHY[int(row.monarchy)]}"
    return narrow


def build() -> pd.DataFrame:
    d = pd.read_excel(RAW)
    d = d[d["year"] >= FIRST_YEAR]
    newest = int(d["year"].max())
    years = range(FIRST_YEAR, newest + 1)
    by = {(r.abbreviation, int(r.year)): category(r) for r in d.itertuples()}
    rows = []
    covered: dict[tuple[str, str, str], set[str]] = {}
    for abbr, units in UNITS.items():
        for area, bv, level, ids in units:
            ids = ids or catalog(bv, level)
            for year in years:
                cat = by.get((abbr, year)) or by.get((PREDECESSOR.get(abbr, ""), year))
                for rid in ids:
                    covered.setdefault((area, bv, level), set()).add(rid)
                    if cat is None:
                        rows.append([area, rid, level, bv, year, schema.NO_DATA_CATEGORY, None, None])
                    else:
                        rows.append([area, rid, level, bv, year, cat, 1.0, 1.0])
    # The rest of every geometry used: `no data`.
    for (area, bv, level), ids in covered.items():
        for rid in sorted(set(catalog(bv, level)) - ids):
            rows += [[area, rid, level, bv, year, schema.NO_DATA_CATEGORY, None, None] for year in years]
    df = pd.DataFrame(rows, columns=["area", "region_id", "level", "boundary_version", "year", "category", "value",
                                     "share"])
    return df.assign(layer=LAYER, variable=VARIABLE)


def write(df: pd.DataFrame, out: Path, source_id: str) -> None:
    df = schema.coerce(df.assign(source_id=source_id)[schema.COLUMNS])
    df.to_csv(out, index=False)
    cats = sorted(c for c in df["category"].unique() if c != schema.NO_DATA_CATEGORY)
    labels = {VARIABLE: {c: LABELS_EN.get(c, c) for c in cats}}
    out.with_name(out.stem + ".labels_en.json").write_text(json.dumps(labels, ensure_ascii=False, indent=1),
                                                           encoding="utf-8")
    print(f"{out.name}: {len(df)} rows, years {df['year'].min()}-{df['year'].max()}")


def main() -> int:
    df = build()
    newest = df["year"].max()
    for area, g in df.groupby("area"):
        stem = f"{FILE_PREFIX[area]}_prw_regimes"
        write(g[g["year"] == newest], schema.PROCESSED_DIR / f"{stem}.csv", SOURCE_ID)
        write(g[g["year"] < newest], schema.PROCESSED_DIR / f"{stem}_timeline.csv", TIMELINE_SOURCE_ID)
    return 0


if __name__ == "__main__":
    sys.exit(main())
