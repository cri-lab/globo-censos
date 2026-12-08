"""Irish Census 2022 SAPS (CSO), language tables -> common format.

Source: data/raw/eire/cso_language2022/SOURCE.md. The raw files are the ones of source `eire/cso_saps2022`
(data/raw/eire/cso_saps2022/, downloaded by pipeline/download_cso_ireland.py); they are not downloaded twice.

Three separate variables (never merged), all layer=language:
  T3_1*            ability to speak Irish (persons aged 3+)                 -> irish_ability
  T3_2*T           frequency of speaking Irish (Irish speakers aged 3+)     -> irish_frequency
  T2_5*            foreign language spoken (persons who speak a language
                   other than English or Irish, one language per person)    -> foreign_language_spoken
Each table's cells add up exactly to its published total in every area (checked); share = value / total.
For T2_5 the total T2_5T is also checked to equal the person count T2_6T of Table 6, so the four languages
are a partition of persons, not a multiple-response count. Zeros are not written.

`category` = the SAPS glossary description of the cell (English source). For T3_2 only the sex-total
columns are used and the glossary suffix " - Total" (which names the sex column, not the category) is dropped.

Geography, as in transform_cso_ireland.py: LEA -> LAU 2024 `IE_<GEOGID zero-padded to 8>`, NUTS3 -> NUTS3,
"Ireland" row -> NUTS0 IE. NUTS2 is not published -> 'no data'. LEAs and NUTS3 add up to the State, cell by cell.

Writes data/processed/eire_cso_language2022.parquet.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_cso_ireland as base  # noqa: E402

SOURCE_ID = "eire/cso_language2022"
LEA_FILE, NUTS3_FILE, GLOSSARY = base.LEA_FILE, base.NUTS3_FILE, base.GLOSSARY
SHA256 = {LEA_FILE: "5a26e2f6e41c6642906b763d78834030c792b1f809f20cecd9a22e24f791720a",
          NUTS3_FILE: "b73771e06f0f914600e55e40a234652d889b600f187afb690eeeccd12fc24370",
          GLOSSARY: "014a3c74a538bfc41fd4f522d3dd6b355c01e5b192fdb76d40f52086cc042b5d"}
OUT = schema.PROCESSED_DIR / "eire_cso_language2022.parquet"
YEAR = 2022
LAYER = "language"
LEVELS = ("LAU", "NUTS3", "NUTS0")
# variable -> (cell columns, total column)
TABLES = {
    "irish_ability": (["T3_1YES", "T3_1NO", "T3_1NS"], "T3_1T"),
    "irish_frequency": (["T3_2DIT", "T3_2DIDOT", "T3_2DIWOT", "T3_2DILOOT", "T3_2DINOT", "T3_2DOEST", "T3_2WOEST",
                         "T3_2LOOEST", "T3_2NOEST", "T3_2NST"], "T3_2ALLT"),
    "foreign_language_spoken": (["T2_5PL", "T2_5FR", "T2_5ES", "T2_5OTH"], "T2_5T"),
}
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}


def check_files() -> None:
    for path, sha in SHA256.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ValueError(f"{path.name}: SHA-256 differs from data/raw/eire/cso_language2022/SOURCE.md")


def labels() -> dict[str, str]:
    """Column code -> category label (glossary description; T3_2 sex suffix ' - Total' dropped)."""
    out = {}
    for code, desc in base.glossary().items():
        out[code] = re.sub(r"\s*[-–]\s*Total$", "", desc) if code.startswith("T3_2") else desc
    return out


def transform() -> pd.DataFrame:
    check_files()
    lab = labels()
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    names = {(bv, r): n for bv, r, n in zip(reg["boundary_version"], reg["region_id"], reg["name"])}
    lea = pd.read_csv(LEA_FILE, dtype=str, encoding="cp1252")
    nuts3 = pd.read_csv(NUTS3_FILE, dtype=str, encoding="cp1252")
    state_lea, state_n3 = lea[lea["GEOGID"] == "Ireland"], nuts3[nuts3["GEOGID"].isin(["IE0", "Ireland"])]
    lea, nuts3 = lea[lea["GEOGID"] != "Ireland"], nuts3[~nuts3["GEOGID"].isin(["IE0", "Ireland"])]
    if len(state_lea) != 1 or len(state_n3) != 1:
        raise ValueError("State row missing")
    state = state_lea.iloc[0]
    units = []   # (region_id, level, boundary_version, row)
    for _, r in lea.iterrows():
        rid = f"IE_{r['GEOGID'].zfill(8)}"
        if base.norm(names.get(("LAU2024", rid), "")) != base.norm(r["GEOGDESC"]):
            raise ValueError(f"LEA {r['GEOGID']} {r['GEOGDESC']!r} != LAU {names.get(('LAU2024', rid))!r}")
        units.append((rid, "LAU", "LAU2024", r))
    for _, r in nuts3.iterrows():
        if base.norm(names.get(("NUTS2024", r["GEOGID"]), "")) != base.norm(r["GEOGDESC"]).replace("midlands",
                                                                                                   "midland"):
            raise ValueError(f"NUTS3 {r['GEOGID']} {r['GEOGDESC']!r} != {names.get(('NUTS2024', r['GEOGID']))!r}")
        units.append((r["GEOGID"], "NUTS3", "NUTS2024", r))
    units.append(("IE", "NUTS0", "NUTS2024", state))
    # Foreign languages: one language per person (total = persons of Table 6), else not a partition.
    for frame in (lea, nuts3, state_n3, state_lea):
        if (frame["T2_5T"].astype(int) != frame["T2_6T"].astype(int)).any():
            raise ValueError("T2_5T != T2_6T: foreign languages are not one per person")
    rows = []
    for variable, (cells, total_col) in TABLES.items():
        cats = [lab[c] for c in cells]
        if len(set(cats)) != len(cats):
            raise ValueError(f"{variable}: duplicated labels {cats}")
        for frame in (lea, nuts3):   # LEAs and NUTS3 add up to the State, cell by cell
            for c in cells + [total_col]:
                if frame[c].astype(int).sum() != int(state[c]) or int(state_n3.iloc[0][c]) != int(state[c]):
                    raise ValueError(f"{variable}: {c} does not add up to the State")
        for rid, lvl, bv, r in units:
            vals = {cat: int(r[c]) for cat, c in zip(cats, cells)}
            total = int(r[total_col])
            if sum(vals.values()) != total or total <= 0:
                raise ValueError(f"{variable} {rid}: partition {sum(vals.values())} != total {total}")
            rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=LAYER, variable=variable,
                          category=c, value=v, share=v / total, source_id=SOURCE_ID) for c, v in vals.items() if v]
    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for variable in TABLES:
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=LAYER,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("variable")["category"].unique().map(list).to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
