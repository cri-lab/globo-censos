"""Bulgarian census of 4 December 1992, religion (NSI) -> common format: the figure Bulgaria shows at the first
position of the timeline (year 2000; QUESTIONS.md Q125).

Reads   data/raw/balgariya/nsi_census1992_timeline/StrReligion.htm
        (download_nsi_bulgaria_census1992_timeline.py)
Writes  data/processed/balgariya_nsi_census1992_timeline.csv and the .labels_en.json sidecar

Table "Население по вероизповедание и години на преброявания" (censuses of 1910-1946, 1992, 2001) of NSI's article
"Структура на населението по вероизповедание": block "Брой" (counts), column 1992 -> religion/religion, Bulgaria
only (NUTS 0, NUTS2024; the table is national). `category` = the row label as published in Bulgarian; the rows
must add up exactly to the published row "Общо" (checked). As a check of the reading, the column 2001 of the same
table must add up too (the tests also compare it with the 2001 census source already in the project).

English labels: NSI's own English names of the same wordings in the English edition of the 2001 census tables
(transform_nsi_bulgaria_census2001_timeline.py; "Източно-православно" = its "Източно православно"). The rows that
edition does not have get the project's translation approved by the user (QUESTIONS.md Q132.2 = A, 2026-12-06):
"Юдейско" -> "Jewish", "Армено-грегорианско" -> "Armenian Apostolic", "Друго и непоказано" -> "Other and not stated".

Not available: ethnic group and mother tongue in 1992 (no official machine-readable table found), districts.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import timeline2000 as tl  # noqa: E402

SOURCE_ID = "balgariya/nsi_census1992_timeline"
STEM = "balgariya_nsi_census1992_timeline"
RAW = schema.RAW_DIR / "balgariya" / "nsi_census1992_timeline" / "StrReligion.htm"
YEAR = 1992
LAYER = VARIABLE = "religion"
YEARS = ["1910", "1920", "1926", "1934", "1946", "1992", "2001"]
TOTAL_ROW, COUNTS, PERCENT = "Общо", "Брой", "Структура - %"
# NSI's English names in the English edition of the 2001 census (Census_e/Religion.htm), by Bulgarian wording
# Project translations of the rows NSI never published in English, approved by the user (Q132.2 = A).
APPROVED_ENGLISH = {"Юдейско": "Jewish", "Армено-грегорианско": "Armenian Apostolic", "Друго и непоказано": "Other and not stated"}
NSI_ENGLISH_2001 = {"Източно православно": "Eastern Orthodox", "Католическо": "Catholic", "Мюсюлманско": "Moslem",
                    "Протестантско": "Protestant"}


def have_raw() -> bool:
    return RAW.is_file()


def text(cell: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell)).replace("\xa0", " ")).strip()


def read() -> dict[str, dict[str, int | None]]:
    """{row label: {census year: count or None for "-"}} of the block "Брой" of the 1910-2001 table."""
    page = RAW.read_bytes().decode("windows-1251")
    tables = [t for t in re.findall(r"<table[^>]*>(.*?)</table>", page, re.S | re.I) if ">1992<" in re.sub(r"\s", "", t)]
    if len(tables) != 1:
        raise ValueError(f"expected one table with a 1992 column, found {len(tables)}")
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)(?=<tr|$)", tables[0], re.S | re.I):
        cells = [text(body) for body in re.findall(r"<t[dh][^>]*>(.*?)(?=<t[dh]|</tr|$)", tr, re.S | re.I)]
        if any(cells):
            rows.append(cells)
    if rows[0][1:] != YEARS:
        raise ValueError(f"unexpected header {rows[0]}")
    blocks = [i for i, r in enumerate(rows) if [c for c in r if c] in ([COUNTS], [PERCENT])]
    if len(blocks) != 2 or [c for c in rows[blocks[0]] if c] != [COUNTS]:
        raise ValueError("blocks 'Брой' / 'Структура - %' not found")
    out: dict[str, dict[str, int | None]] = {}
    for r in rows[blocks[0] + 1:blocks[1]]:
        if len(r) != len(YEARS) + 1 or r[0] in out:
            raise ValueError(f"unexpected row {r}")
        if not all(re.fullmatch(r"[\d ]+|-", c) for c in r[1:]):
            raise ValueError(f"unexpected cells {r}")
        out[r[0]] = {y: None if c == "-" else int(c.replace(" ", "")) for y, c in zip(YEARS, r[1:])}
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    table = read()
    totals = table.pop(TOTAL_ROW)
    total = totals[str(YEAR)]
    if sum(cells["2001"] or 0 for cells in table.values()) != totals["2001"]:
        raise ValueError("the 2001 column does not add up: the table is not read correctly")
    values = {label: cells[str(YEAR)] or 0 for label, cells in table.items()}
    parts = tl.Partitions(SOURCE_ID)
    parts.add("BG", "NUTS0", "NUTS2024", YEAR, LAYER, VARIABLE, total, values, where="StrReligion.htm 1992")
    labels = {c: NSI_ENGLISH_2001.get(c.replace("-", " "), APPROVED_ENGLISH.get(c, c)) for c, v in values.items() if v}
    return parts.frame(), {VARIABLE: labels}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)
    df, labels = transform()
    tl.write(df, labels, STEM, out_dir=args.out_dir)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(d[["region_id", "category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
