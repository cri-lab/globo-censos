"""Religious Congregations and Membership Study 2000 (ASARB, via the ARDA) -> common format, for the timeline's
year 2000 (QUESTIONS.md Q125, Q127.2 = A).

Reads   data/raw/eeuu/arda_rcms2000_timeline/   (download_arda_rcms2000_timeline.py)
Writes  data/processed/eeuu_arda_rcms2000_timeline.parquet

Same layer and variable as the 2020 U.S. Religion Census (transform_asarb_usrc.py): religion / religious_adherents,
adherents of the congregations of each reporting group, NOT the total population (no "unaffiliated" category is
published, and none is computed).

Categories: every "<group>--Number of Adherents (2000)" variable of the ARDA codebook (149 groups, including the
"Jewish Estimate" and "Muslim Estimate" rows), the group name as published there (text before "--Number of"). The
family totals (TOTAD all denominations, MAINAD, EVANAD, ORTHAD, OTHERAD) and the ADJUSTED adherents (ADJAD, Finke
and Scheitle 2005) are not categories. Checked for every region: the groups add up exactly to the published TOTAD,
and the five families (mainline, evangelical, Catholic, Orthodox, other) also add up to it. share = adherents /
TOTAD. Groups with no adherents in a region (empty or 0, e.g. the six Eastern religions, published only as temple
counts) are left out.

Levels (CB2024 boundaries, as the other United States sources):
  state   the 50 states and DC of the State File (FIPS state code).
  county  the 3,142 county records of the County File (5-digit FIPS), with the county changes since 2000 handled
          exactly as the 2000 census rows of transform_census_us_decennial_timeline.py (its RENAMED and CHANGED lists,
          checked against the Census Bureau's lists of county changes): renamed codes are renamed, counties whose
          territory changed are left out, never split or re-aggregated. Counties with no adherents at all
          (TOTAD = 0: Skagway-Yakutat-Angoon, Yellowstone National Park) and codes not in CB2024 get 'no data'.
  nation  (region_id US) the exact sum of the 50 states and DC, group by group: the ARDA files publish no national
          record (the study's national figures are in the 2002 book only); user decision 2026-12-06. Checked: the
          states add up to the national total of the ARDA summary (141,371,963 adherents).
Every other region of the CB2024 state and county catalogues gets 'no data'.

The Excel files carry a worksheet property (synchVertical) that openpyxl does not accept: it is stripped from a copy
in memory before reading (the cells are untouched).
"""
from __future__ import annotations

import io
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_census_us_decennial_timeline as sf1  # noqa: E402

SOURCE_ID = "eeuu/arda_rcms2000_timeline"
RAW = schema.RAW_DIR / "eeuu" / "arda_rcms2000_timeline"
OUT = schema.PROCESSED_DIR / "eeuu_arda_rcms2000_timeline.parquet"
VERSION = "CB2024"
YEAR = 2000
LAYER, VARIABLE = "religion", "religious_adherents"
TOTAL = "TOTAD"
FAMILIES = ["MAINAD", "EVANAD", "CATHAD", "ORTHAD", "OTHERAD"]   # partition of TOTAD (checked)
NOT_GROUPS = {"TOTAD", "ADJAD", "MAINAD", "EVANAD", "ORTHAD", "OTHERAD"}   # totals and adjusted figures
# level -> (file stem, id column, id width)
LEVELS = {"state": ("RCMSST", "FIP", 2), "county": ("RCMSCY", "FIP", 5)}
N_GROUPS = 149
NATION_ID = "US"
NATIONAL_TOTAL = 141_371_963   # ARDA summary: adherents of the 149 groups, 50.2 % of the 2000 population


def have_raw() -> bool:
    return all((RAW / f"{stem}_{kind}").is_file() for stem, _, _ in LEVELS.values()
               for kind in ("data.xlsx", "codebook.txt"))


def read_xlsx(path: Path) -> pd.DataFrame:
    src = zipfile.ZipFile(path)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename.startswith("xl/worksheets/"):
                data = re.sub(rb'\s(synchVertical|synchHorizontal)="[^"]*"', b"", data)
            dst.writestr(item, data)
    buf.seek(0)
    return pd.read_excel(buf)


def codebook(path: Path) -> dict[str, str]:
    """variable -> description, from the ARDA plain-text codebook ("n) NAME" then the description line)."""
    text = path.read_text(encoding="cp1252", errors="replace")
    return dict(re.findall(r"^\d+\)\s*(\S+)\s*\n(.+?)\s*$", text, flags=re.M))


def groups(cb: dict[str, str], columns) -> dict[str, str]:
    """adherents variable -> group name as published (text before "Number of"; dashes and the stray character of
    "General Six Principle Baptists" stripped)."""
    out = {}
    for c in columns:
        desc = cb.get(c, "")
        if c in NOT_GROUPS or not c.endswith("AD") or not re.search(r"Number of adherents \(2000\)", desc, re.I):
            continue
        out[c] = re.sub("[\\s\\-–—�]+$", "", desc[:desc.lower().index("number of adherents")]).strip()
    return out


def level_rows(level: str) -> tuple[pd.DataFrame, set[str]]:
    stem, idcol, width = LEVELS[level]
    df = read_xlsx(RAW / f"{stem}_data.xlsx")
    names = groups(codebook(RAW / f"{stem}_codebook.txt"), df.columns)
    if len(names) != N_GROUPS or len(set(names.values())) != N_GROUPS:
        raise ValueError(f"{stem}: expected {N_GROUPS} distinct groups, got {len(names)}")
    vals = df[list(names)].fillna(0)
    total = df[TOTAL]
    if (vals.sum(axis=1) != total).any():
        raise ValueError(f"{stem}: groups do not add up to {TOTAL}")
    if (df[FAMILIES].fillna(0).sum(axis=1) != total).any():
        raise ValueError(f"{stem}: families do not add up to {TOTAL}")
    ids = df[idcol].astype(int).astype(str).str.zfill(width)
    if level == "county":
        ids = ids.replace(sf1.RENAMED)
    vals.index = ids
    total.index = ids
    keep = total > 0
    if level == "county":
        keep &= ~ids.isin(sf1.CHANGED[YEAR]).to_numpy()
    long = vals[keep.to_numpy()].rename(columns=names).stack().rename("value").reset_index()
    long.columns = ["region_id", "category", "value"]
    long = long[long["value"] > 0]
    long["share"] = long["value"] / long["region_id"].map(total)
    return long, set(ids)


def transform() -> pd.DataFrame:
    sf1.check_changes()
    frames = []
    states, _ = level_rows("state")
    if states["value"].sum() != NATIONAL_TOTAL:
        raise ValueError(f"states add up to {states['value'].sum()}, not {NATIONAL_TOTAL}")
    nation = states.groupby("category", as_index=False)["value"].sum()
    nation.insert(0, "region_id", NATION_ID)
    nation["share"] = nation["value"] / NATIONAL_TOTAL
    nation["level"], nation["boundary_version"], nation["year"] = "nation", VERSION, YEAR
    nation["layer"], nation["variable"], nation["source_id"] = LAYER, VARIABLE, SOURCE_ID
    frames.append(nation)
    for level in LEVELS:
        valid = set(pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}_{level}.regions.csv", dtype=str)["region_id"])
        long, ids = level_rows(level)
        dropped = sorted(set(long["region_id"]) - valid)
        long = long[long["region_id"].isin(valid)]
        print(f"{level}: {long['region_id'].nunique()} regions written of {len(ids)}; not in {VERSION}: {dropped}")
        gaps = pd.DataFrame({"region_id": sorted(valid - set(long["region_id"])), "category": schema.NO_DATA_CATEGORY,
                             "value": float("nan"), "share": float("nan")})
        part = pd.concat([long, gaps], ignore_index=True)
        part["level"], part["boundary_version"], part["year"] = level, VERSION, YEAR
        part["layer"], part["variable"], part["source_id"] = LAYER, VARIABLE, SOURCE_ID
        frames.append(part)
    df = schema.coerce(pd.concat(frames, ignore_index=True)[schema.COLUMNS])
    return df.sort_values(["level", "region_id", "category"], ignore_index=True)


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d["category"].nunique(), "groups; adherents in the states", int(d.loc[d["level"] == "state", "value"].sum()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
