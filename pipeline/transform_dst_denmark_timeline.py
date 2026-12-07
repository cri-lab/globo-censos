"""Denmark, DST older years (download_dst_denmark_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84, Q125).

Reads   data/raw/danmark/dst_folk1b_timeline/FOLK1B_<year>.csv, dst_folk1c_timeline/FOLK1C_<year>.csv and the
        1 January 2000 extracts BEF2A_2000*.csv, BEF3_2000*.csv of the same folders
Writes  data/processed/danmark_dst_timeline.parquet and the .labels_en.json sidecar

Same variables, regions and rules as transform_dst_denmark.py (citizenship_country from FOLK1B, country_of_origin from
FOLK1C; Denmark, the NUTS 2 and NUTS 3 units as sums of the 98 municipalities, which must add up to the published
national row), one block per year at 1 January. Names as published in each year's English edition.

1 January 2000 (first position of the timeline, Q125): FOLK1B and FOLK1C start in 2008, so the year comes from the
discontinued tables of the same variables, BEF2A (citizenship) and BEF3 (country of origin), same code lists. Only
Denmark (NUTS 0), from the published row "All Denmark": their other regions are the counties and 271 municipalities
of before the 2007 reform, so 2000 has no NUTS 2, NUTS 3 or LAU rows (nothing is ever reallocated; as Norway's
national years in transform_ssb_norway_timeline.py).
The categories must add up exactly to the published total (second extract, category eliminated).
The same tables give 1 January 2001 and 2006 (the timeline years before 2008), again for Denmark only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_dst_denmark import leaves_of, rows_for  # noqa: E402

RAW = schema.RAW_DIR / "danmark"
OUT = schema.PROCESSED_DIR / "danmark_dst_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "danmark_dst_timeline.labels_en.json"
VARIABLES = {"FOLK1B": ("citizenship_country", "STATSB"), "FOLK1C": ("country_of_origin", "IELAND")}
BASELINE = {"FOLK1B": "BEF2A", "FOLK1C": "BEF3"}     # discontinued tables with the same variable (1 January 2000)
BASELINE_YEAR = 2000


def read(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    for c in df.columns:
        if c != "INDHOLD":
            parts = df[c].str.split(" ", n=1)
            df[c + "_code"], df[c] = parts.str[0], parts.str[1].str.strip()
    df["INDHOLD"] = pd.to_numeric(df["INDHOLD"])
    return df


def baseline(folder: Path, old: str, column: str, year: int = BASELINE_YEAR) -> pd.Series:
    """Denmark's categories on 1 January of `year` from a discontinued table, checked against its published total."""
    df, tot = read(folder / f"{old}_{year}.csv"), read(folder / f"{old}_{year}_total.csv")
    for d in (df, tot):
        if set(d["OMRÅDE_code"]) != {"000"} or set(d["TID_code"]) != {str(year)}:
            raise ValueError(f"{old}: unexpected region or period")
    s = df.set_index(column)["INDHOLD"].astype(float)
    (total,) = tot["INDHOLD"]
    if not s.index.is_unique or "Total" in s.index or s.sum() != total:
        raise ValueError(f"{old}: categories add up to {s.sum()}, published total {total}")
    return s


def transform() -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DK_")].assign(muni=lambda d: d["lau_id"].str[3:]).set_index("muni")
    rows, labels = [], {}
    for table, (variable, column) in VARIABLES.items():
        source_id = f"danmark/dst_{table.lower()}_timeline"
        folder = RAW / f"dst_{table.lower()}_timeline"
        # Discontinued table: 1 January 2000 (Q125) and the timeline years before 2008 (2001, 2006), Denmark only.
        for old_path in sorted(folder.glob(f"{BASELINE[table]}_????.csv")):
            old_year = int(old_path.stem[-4:])
            levels = [("NUTS0", "NUTS2024", {"DK": baseline(folder, BASELINE[table], column, old_year)})]
            more, lab = rows_for(variable, source_id, old_year, levels, cat)
            rows += more
            labels.setdefault(variable, {}).update(lab)
        for path in sorted(folder.glob(f"{table}_*.csv")):
            year = int(re.search(r"_(\d{4})\.csv$", path.name).group(1))
            df = read(path)
            (period,) = df["TID_code"].unique()
            if period != f"{year}K1":
                raise ValueError(f"{path.name}: period {period}")
            wide = leaves_of(df, "OMRÅDE", column)
            munis = [r for r in wide.index if r >= "100"]
            if set(munis) != set(lau.index):
                raise ValueError(f"{path.name}: municipalities differ from LAU 2024: {set(munis) ^ set(lau.index)}")
            m = wide.loc[munis]
            if (m.sum() - wide.loc["000"]).abs().max() > 0.5:
                raise ValueError(f"{path.name}: municipalities do not add up to Denmark")
            n3 = m.groupby(lau.loc[munis, "nuts3"].values).sum()
            n2 = n3.groupby(n3.index.str[:4]).sum()
            levels = [("NUTS0", "NUTS2024", {"DK": wide.loc["000"]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
                      ("NUTS3", "NUTS2024", dict(n3.iterrows())),
                      ("LAU", "LAU2024", {lau.at[g, "lau_id"]: s for g, s in m.iterrows()})]
            more, lab = rows_for(variable, source_id, year, levels, cat)
            rows += more
            labels.setdefault(variable, {}).update(lab)
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False, compression="zstd")   # annual years: mostly "no data" rows, compress well
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; categories", d.groupby(["variable", "year"])["category"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
