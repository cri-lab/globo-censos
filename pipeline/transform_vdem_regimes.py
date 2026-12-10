r"""V-Dem v16 Regimes of the World -> variant of the form-of-government mode (layer `politics`,
variable `regimes_of_the_world`).

User request 2026-12-10: Political Regimes of the World (`regime_type`, Q165) ends in 2024; V-Dem's Regimes of the
World measure `v2x_regime` reaches 2025 and is added as its own variable of the same mode, never merged with it.
One category per country and year, the codebook's label of `v2x_regime` (Closed autocracy, Electoral autocracy,
Electoral democracy, Liberal democracy), read from the codebook file. Each region of a country gets its country's
category with value 1 and share 1 (a national attribute, not a count: nothing is split).

Geometry: the same units as transform_prw_regimes.py (the units the map draws for each country at country level),
keyed by the V-Dem country code. Countries not in V-Dem (Andorra, Liechtenstein, Monaco, San Marino) and the
breakaway units of Georgia and Moldova get `no data`. Montenegro has its own V-Dem series from 1998 and Kosovo from
1999 (both used as published).

Every geometry is covered for every year (the rest `no data`), as validate.py requires.
Outputs: one file per map area (europe, uk, canada, us), each with the newest year (2025) and a `_timeline` file
(2000-2024), plus .labels_en.json sidecars (the codebook labels are already English).

Usage:  .venv\\Scripts\\python.exe pipeline/transform_vdem_regimes.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_prw_regimes as prw  # noqa: E402

RAW_DIR = schema.RAW_DIR / "world" / "vdem_regimes"
RAW = RAW_DIR / "vdem.RData"
CODEBOOK = RAW_DIR / "codebook.RData"
SOURCE_ID = "world/vdem_regimes"
TIMELINE_SOURCE_ID = "world/vdem_regimes_timeline"
LAYER, VARIABLE = "politics", "regimes_of_the_world"
FIRST_YEAR = 2000
TAG = "v2x_regime"

# Political Regimes of the World abbreviation -> V-Dem country_text_id, where they differ (the units are shared).
PRW_TO_VDEM = {"KOS": "XKX", "MNT": "MNE", "ROM": "ROU", "SWD": "SWE"}
UNITS = {PRW_TO_VDEM.get(abbr, abbr): units for abbr, units in prw.UNITS.items()}
FILE_PREFIX = prw.FILE_PREFIX


def read_r(path: Path) -> pd.DataFrame:
    import pyreadr   # only needed here (RData files)
    return next(iter(pyreadr.read_r(str(path)).values()))


def labels() -> dict[int, str]:
    """Response labels of v2x_regime from the codebook ("0: Closed autocracy: No multiparty ...")."""
    cb = read_r(CODEBOOK)
    text = str(cb.loc[cb["tag"] == TAG, "responses"].iloc[0])
    found = {int(k): v.strip() for k, v in re.findall(r"(\d+):\s*([^:]+?):", text)}
    if sorted(found) != [0, 1, 2, 3]:
        raise ValueError(f"unexpected {TAG} responses in the codebook: {found}")
    return found


def build() -> pd.DataFrame:
    names = labels()
    d = read_r(RAW)[["country_text_id", "year", TAG]]
    d = d[(d["year"] >= FIRST_YEAR) & d[TAG].notna()]
    newest = int(d["year"].max())
    years = range(FIRST_YEAR, newest + 1)
    by = {(r.country_text_id, int(r.year)): names[int(getattr(r, TAG))] for r in d.itertuples()}
    rows = []
    covered: dict[tuple[str, str, str], set[str]] = {}
    for code, units in UNITS.items():
        for area, bv, level, ids in units:
            ids = ids or prw.catalog(bv, level)
            for year in years:
                cat = by.get((code, year))
                for rid in ids:
                    covered.setdefault((area, bv, level), set()).add(rid)
                    if cat is None:
                        rows.append([area, rid, level, bv, year, schema.NO_DATA_CATEGORY, None, None])
                    else:
                        rows.append([area, rid, level, bv, year, cat, 1.0, 1.0])
    for (area, bv, level), ids in covered.items():
        for rid in sorted(set(prw.catalog(bv, level)) - ids):
            rows += [[area, rid, level, bv, year, schema.NO_DATA_CATEGORY, None, None] for year in years]
    df = pd.DataFrame(rows, columns=["area", "region_id", "level", "boundary_version", "year", "category", "value",
                                     "share"])
    return df.assign(layer=LAYER, variable=VARIABLE)


def write(df: pd.DataFrame, out: Path, source_id: str) -> None:
    df = schema.coerce(df.assign(source_id=source_id)[schema.COLUMNS])
    df.to_csv(out, index=False)
    cats = sorted(c for c in df["category"].unique() if c != schema.NO_DATA_CATEGORY)
    out.with_name(out.stem + ".labels_en.json").write_text(
        json.dumps({VARIABLE: {c: c for c in cats}}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{out.name}: {len(df)} rows, years {df['year'].min()}-{df['year'].max()}")


def main() -> int:
    df = build()
    newest = df["year"].max()
    for area, g in df.groupby("area"):
        stem = f"{FILE_PREFIX[area]}_vdem_regimes"
        write(g[g["year"] == newest], schema.PROCESSED_DIR / f"{stem}.csv", SOURCE_ID)
        write(g[g["year"] < newest], schema.PROCESSED_DIR / f"{stem}_timeline.csv", TIMELINE_SOURCE_ID)
    return 0


if __name__ == "__main__":
    sys.exit(main())
