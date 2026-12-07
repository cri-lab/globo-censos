"""Luxembourg, main language at the censuses 2021 and 2011 (STATEC RP2021 N°8, Table 1) -> common format.

Reads   data/raw/luxembourg/statec_rp2021_language/rp08-02-02-en.pdf (download_statec_rp2021_language.py)
Writes  data/processed/luxembourg_statec_rp2021_language.csv           census of 8 November 2021 (current map)
        data/processed/luxembourg_statec_rp2021_language_timeline.csv  census of 1 February 2011 (timeline, Q84)

language/main_language: "Which language do you think in and know best?" (one answer). Categories as published in
Table 1 (Luxembourgish, Portuguese, French, English, Italian, German, Other language); the published total of valid
answers is checked against the sum of the seven rows and against the published percentages (rounded to 0.1). Shares
are of the valid answers: non-answers and "not old enough to speak" are not in the table (their published
percentages are rounded, so no figure is derived for them). Table 3 lists the languages inside "Other language" with
more than 100 speakers but not all of them, so "Other language" is kept as published (rule 3: nothing subtracted).

Luxembourg is one region at every NUTS level (LU = LU00 = LU000, NUTS 2024): the same figures are written for the
three, as in transform_statec_luxembourg.py.

Text extraction: xpdf `pdftotext -raw -enc UTF-8` (Git for Windows ships it as /mingw64/bin/pdftotext), as in
transform_cystat_cyprus_census2001_timeline.py.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "luxembourg"
PDF = RAW / "statec_rp2021_language" / "rp08-02-02-en.pdf"
SOURCE_ID = "luxembourg/statec_rp2021_language"
OUT = schema.PROCESSED_DIR / "luxembourg_statec_rp2021_language.csv"
OUT_TIMELINE = schema.PROCESSED_DIR / "luxembourg_statec_rp2021_language_timeline.csv"
REGIONS = {"NUTS0": "LU", "NUTS2": "LU00", "NUTS3": "LU000"}
VERSION = "NUTS2024"
ROWS = ["Luxembourgish", "Portuguese", "French", "English", "Italian", "German", "Other language"]
NUM = r"(\d{1,3}(?: \d{3})*)"
LINE = re.compile(rf"^(?P<cat>[A-Za-z ]+?) {NUM} (\d+(?:\.\d)?)% {NUM} (\d+(?:\.\d)?)%$")


def pdf_text(pdf: Path, page: int) -> str:
    exe = shutil.which("pdftotext") or "/mingw64/bin/pdftotext"
    res = subprocess.run([exe, "-raw", "-enc", "UTF-8", "-f", str(page), "-l", str(page), str(pdf), "-"],
                         capture_output=True, check=True)
    return res.stdout.decode("utf-8")


def read_table() -> dict[str, dict[int, int]]:
    text = pdf_text(PDF, 4)
    start = text.index("Table 1: Population by main language in 2021 and 2011")
    lines = text[start:].splitlines()
    found: dict[str, tuple[int, float, int, float]] = {}
    for line in lines:
        m = LINE.match(line.strip())
        if m:
            found[m.group("cat")] = (int(m.group(2).replace(" ", "")), float(m.group(3)),
                                     int(m.group(4).replace(" ", "")), float(m.group(5)))
        if line.startswith("Source: STATEC"):
            break
    if list(found) != ROWS + ["Total"]:
        raise ValueError(f"Table 1: unexpected rows {list(found)}")
    out: dict[str, dict[int, int]] = {}
    for col, year in ((0, 2021), (2, 2011)):
        total = found["Total"][col]
        added = sum(found[c][col] for c in ROWS)
        if added != total:
            raise ValueError(f"Table 1 {year}: rows add up to {added}, published total {total}")
        for c in ROWS:
            pct = found[c][col + 1]
            if abs(100 * found[c][col] / total - pct) > 0.051:
                raise ValueError(f"Table 1 {year}: {c} {found[c][col]} does not match {pct}%")
            out.setdefault(c, {})[year] = found[c][col]
    return out


def main() -> int:
    if not PDF.exists():
        print(f"Missing {PDF}; run pipeline/download_statec_rp2021_language.py first")
        return 1
    table = read_table()
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    frames = {}
    for year, source_id in ((2021, SOURCE_ID), (2011, SOURCE_ID + "_timeline")):
        total = sum(table[c][year] for c in ROWS)
        base = {"boundary_version": VERSION, "year": year, "layer": "language", "variable": "main_language",
                "source_id": source_id}
        rows = [{**base, "region_id": rid, "level": level, "category": c, "value": table[c][year],
                 "share": table[c][year] / total} for level, rid in REGIONS.items() for c in ROWS]
        # every other region of the NUTS 2024 catalogue at these levels: "no data" (never estimated)
        rows += [{**base, "region_id": rid, "level": level, "category": schema.NO_DATA_CATEGORY, "value": None,
                  "share": None} for level in REGIONS for rid in nuts.loc[nuts["level"] == level, "region_id"]
                 if rid != REGIONS[level]]
        frames[year] = pd.DataFrame(rows, columns=schema.COLUMNS)
    for out, year in ((OUT, 2021), (OUT_TIMELINE, 2011)):
        df = schema.coerce(frames[year])
        df.to_csv(out, index=False)
        print(f"Saved: {out} ({len(df)} rows, {year})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
