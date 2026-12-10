"""Validator for the common format. Mandatory before every commit that touches data.

Usage:  .venv\\Scripts\\python.exe pipeline/validate.py [files...]
Without arguments it validates all data/processed/*.csv|parquet (nothing there = OK).

Conventions:
- source_id = "<country>/<source>" -> data/raw/<country>/<source>/SOURCE.md
- Geometry region catalog: data/boundaries/*.regions.csv with columns
  boundary_version, level, region_id.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402


SHARE_ONLY_SOURCES = {"uk/nomis_aps_nm17", "nederland/cbs_religion2025",
                      "italia/istat_lingue2024", "latvija/csp_pia77",
                      "italia/astat_sgz2024", "italia/astat_sgz2011_timeline"}  # ISTAT 2024: the unpublished non-response remainder has no count


# Sources of older years for the timeline (QUESTIONS.md Q84): source_id "<country>/<source>_timeline", one file with
# several years per region (each year checked on its own); the newest figures stay in the source's own file.
TIMELINE_SUFFIX = "_timeline"


def load_region_catalog(boundaries_dir: Path = schema.BOUNDARIES_DIR) -> dict:
    """{(boundary_version, level): set(region_id)} from *.regions.csv."""
    catalog: dict = {}
    if not Path(boundaries_dir).is_dir():
        return catalog
    for f in sorted(Path(boundaries_dir).glob("*.regions.csv")):
        df = pd.read_csv(f, dtype=str)
        for (bv, lv), g in df.groupby(["boundary_version", "level"]):
            catalog.setdefault((bv, lv), set()).update(g["region_id"])
    return catalog


def validate(df: pd.DataFrame, catalog: dict | None = None,
             raw_dir: Path = schema.RAW_DIR) -> list[str]:
    """Return the list of errors (empty = valid)."""
    errors: list[str] = []
    try:
        df = schema.coerce(df)
    except ValueError as e:
        return [str(e)]
    if df.empty:
        return errors

    for col in ["region_id", "level", "boundary_version", "year", "layer",
                "variable", "category", "source_id"]:
        n = int(df[col].isna().sum())
        if n:
            errors.append(f"{n} rows with empty '{col}'")
    bad_layer = set(df["layer"].dropna()) - set(schema.LAYERS)
    if bad_layer:
        errors.append(f"invalid layers: {sorted(bad_layer)}")

    nodata = df["category"] == schema.NO_DATA_CATEGORY
    data = df[~nodata]

    # A share is always needed; a count may be missing only where the source publishes the share without one
    # (survey estimates: ONS APS percentages whose numerator is suppressed, SHARE_ONLY_SOURCES).
    no_value = data["value"].isna() & ~data["source_id"].isin(SHARE_ONLY_SOURCES)
    if no_value.any() or data["share"].isna().any():
        errors.append("data rows without 'value' or 'share'")
    if ((data["share"] < 0) | (data["share"] > 1)).any():
        errors.append("share outside [0, 1]")
    if (data["value"] < 0).any():
        errors.append("negative value")
    if df[nodata][["value", "share"]].notna().any().any():
        errors.append("rows 'no data' with value/share filled (never estimated)")

    dup_cols = ["region_id", "layer", "variable", "year", "category"]
    dups = df.duplicated(dup_cols, keep=False)
    if dups.any():
        errors.append(f"{int(dups.sum())} duplicate rows on {dup_cols}")

    sums = data.groupby(schema.KEY_COLS, dropna=False)["share"].sum()
    for key, s in sums[(sums - 1).abs() > schema.SHARE_TOLERANCE].items():
        errors.append(f"shares sum to {s:.4f} != 1 in {key}")

    for sid in sorted(set(df["source_id"].dropna())):
        parts = str(sid).split("/")
        if len(parts) != 2 or not all(parts) or ".." in parts:
            errors.append(f"source_id '{sid}' does not have the form <country>/<source>")
        elif not (Path(raw_dir) / parts[0] / parts[1] / "SOURCE.md").is_file():
            errors.append(f"missing SOURCE.md for source_id '{sid}'")

    if catalog is not None:
        for (bv, lv), g in df.groupby(["boundary_version", "level"]):
            valid = catalog.get((bv, lv))
            if valid is None:
                errors.append(f"no region catalog for ({bv}, {lv})")
                continue
            unknown = set(g["region_id"]) - valid
            if unknown:
                errors.append(f"{len(unknown)} invalid region_id in ({bv}, {lv}): "
                              f"{sorted(unknown)[:5]}")
            # Each region carries the newest release published for it (QUESTIONS.md Q58), so the years of one
            # variable may differ between regions (e.g. ACS 1-year 2025 for large counties, 5-year 2020-2024 for
            # the rest): coverage is checked over all years, and each region must have exactly one year.
            for (layer, var), gg in g.groupby(["layer", "variable"]):
                if gg["source_id"].astype(str).str.endswith(TIMELINE_SUFFIX).all():
                    # Older years for the timeline (QUESTIONS.md Q84): every year covers the whole geometry.
                    for year, gy in gg.groupby("year"):
                        missing = valid - set(gy["region_id"])
                        if missing:
                            errors.append(f"{len(missing)} regions with neither data nor a 'no data' mark in "
                                          f"({bv}, {lv}, {layer}, {var}, {year}): {sorted(missing)[:5]}")
                    continue
                missing = valid - set(gg["region_id"])
                if missing:
                    errors.append(f"{len(missing)} regions with neither data nor a 'no data' mark in "
                                  f"({bv}, {lv}, {layer}, {var}): {sorted(missing)[:5]}")
                years = gg.groupby("region_id")["year"].nunique()
                mixed = sorted(years[years > 1].index)
                if mixed:
                    errors.append(f"{len(mixed)} regions with more than one year in ({bv}, {lv}, {layer}, {var}): "
                                  f"{mixed[:5]}")
    return errors


def validate_categories(df: pd.DataFrame, cfg: dict) -> list[str]:
    """Every category in the data must be listed in config/categories.yaml."""
    errors: list[str] = []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for (sid, var), g in d.groupby(["source_id", "variable"]):
        known = {e["original"] for e in cfg.get(str(sid), {}).get(str(var), [])}
        missing = set(g["category"].astype(str)) - known
        if missing:
            errors.append(f"{len(missing)} categories of ({sid}, {var}) missing from "
                          f"categories.yaml: {sorted(missing)[:5]}")
    return errors


def main(argv: list[str]) -> int:
    files = [Path(a) for a in argv] or sorted(
        p for p in schema.PROCESSED_DIR.glob("*") if p.suffix in (".csv", ".parquet"))
    if not files:
        print("validate: no files in data/processed (OK)")
        return 0
    catalog = load_region_catalog()
    cats_file = schema.ROOT / "config" / "categories.yaml"
    cats = yaml.safe_load(cats_file.read_text(encoding="utf-8")) if cats_file.is_file() else None
    failed = False
    for f in files:
        df = schema.read_table(f)
        errs = validate(df, catalog)
        if cats is not None:
            errs += validate_categories(df, cats)
        if errs:
            failed = True
            print(f"FAILED {f}:")
            for e in errs:
                print("  -", e)
        else:
            print(f"OK {f}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
