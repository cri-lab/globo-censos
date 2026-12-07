"""ACS 1-year estimates 2010, 2012-2015 and 2017-2019 (download_acs1_seq_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/eeuu/acs1_seq_timeline/<year>/
Writes  data/processed/eeuu_acs1_seq_timeline.parquet

Same tables, variables, leaves and shares as transform_acs.py (its transform_release is reused, as in
transform_acs1_timeline.py for 2022-2024): B03002 race and Hispanic origin, B04006 ancestry, B05012 + B05006 place
of birth (whole population), C16001 language spoken at home (its level-1 rows: each language or group with its
total, as in transform_acs_timeline.py), B05001 citizenship status. Puerto Rico (state 72) from its own tables
B05012PR + B05006PR and B05001PR where the release has them, otherwise 'no data'.
Sequence-Based Summary File, read as the 5-year releases of 2011/2016 (transform_acs_timeline.py): the table's cells
are the columns given by the release's lookup (start position, number of cells) in the estimates file of its
sequence, matched to the geography file by LOGRECNO; labels and indentation from the release's table shells, so the
categories are each release's own labels.
Levels: the nation (the published United States record, summary level 010, region_id `US`; never a sum of states)
and the states (50, DC and Puerto Rico; unchanged). 1-year estimates cover only areas of 65,000 people or more: no
county rows. A state counts only when every row of the table is published for it (strict), otherwise 'no data'
that year (the Census Bureau filters detailed 1-year tables out of the smaller states).
A level, variable and year that the decennial census already gives (2010: race and Hispanic origin, Summary File 1,
transform_census_decennial_timeline) is left out: the full count wins and two sources are never mixed for one year.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_acs as base  # noqa: E402
import transform_acs_timeline as t5  # noqa: E402  (table shells and lookup readers)
from download_acs1_seq_timeline import DOCS  # noqa: E402

SOURCE_ID = "eeuu/acs1_seq_timeline"
RAW = schema.RAW_DIR / "eeuu" / "acs1_seq_timeline"
OUT = schema.PROCESSED_DIR / "eeuu_acs1_seq_timeline.parquet"
YEARS = sorted(DOCS)
KEYS = ["B03002", "B04006", "B05012_B05006", "C16001", "B05001"]
LEVELS = ("state", "nation")


def census_taken() -> set[tuple[str, str, int]]:
    """(level, variable, year) with data in the decennial census files of the timeline."""
    out = set()
    for path in sorted(schema.PROCESSED_DIR.glob("eeuu_census_decennial_timeline*")):
        if path.suffix not in (".csv", ".parquet"):
            continue
        cols = ["level", "variable", "year", "category"]
        d = pd.read_parquet(path, columns=cols) if path.suffix == ".parquet" else pd.read_csv(path, usecols=cols)
        d = d[(d["category"] != schema.NO_DATA_CATEGORY) & d["level"].isin(LEVELS)]
        out |= set(zip(d["level"], d["variable"], d["year"].astype(int)))
    return out


def have_raw() -> bool:
    return all((RAW / str(y) / "us" / f"g{y}1us.csv").is_file() for y in YEARS)


def shells(path: Path) -> dict[str, dict[int, tuple[str, int]]]:
    """table -> {line: (label, indent)}, as transform_acs_timeline.shells, choosing the reader by the file's content
    (the 2013 shells are published as "ACS2013_TableShells.xls" but are an .xlsx workbook). Some workbooks store the
    line numbers as formulas on the cell above ("=B2189+1"); those are resolved here."""
    import io
    content = path.read_bytes()
    rows = []
    if content.startswith(b"PK"):
        import openpyxl
        for r in openpyxl.load_workbook(io.BytesIO(content)).active.iter_rows():
            rows.append((r[0].value, r[1].value, r[3].value, int(r[3].alignment.indent or 0)))
    else:
        import xlrd
        book = xlrd.open_workbook(file_contents=content, formatting_info=True)
        sh = book.sheet_by_index(0)
        for i in range(sh.nrows):
            v = sh.row_values(i)
            rows.append((v[0], v[1], v[3], book.xf_list[sh.cell_xf_index(i, 3)].alignment.indent_level))
    out: dict[str, dict[int, tuple[str, int]]] = {}
    import re
    resolved: dict[int, int] = {}  # 1-based sheet row -> line number
    for i, (table, order, label, indent) in enumerate(rows, start=1):
        m = re.fullmatch(r"=B(\d+)\+1", str(order).strip()) if isinstance(order, str) else None
        if m:
            if int(m.group(1)) not in resolved:
                continue
            n = resolved[int(m.group(1))] + 1
        else:
            try:
                n = int(float(order))
            except (TypeError, ValueError):
                continue
        resolved[i] = n
        out.setdefault(str(table), {})[n] = (str(label).strip(), indent)
    return out


class Release:
    """Reader of one 1-year release, with the same interface as transform_acs.read_part."""

    def __init__(self, year: int):
        self.year = year
        self.cache: dict[str, pd.DataFrame] = {}
        saved = (t5.RAW, t5.SEQ_YEARS)
        try:
            t5.RAW, t5.SEQ_YEARS = RAW, {year: tuple(Path(p).name for p in DOCS[year])}
            self.labels_all = shells(RAW / str(year) / Path(DOCS[year][1]).name)
            self.layout = {}
            # first listing of each table (seq_layout keeps the last one)
            import csv
            import io
            text = (RAW / str(year) / Path(DOCS[year][0]).name).read_text(encoding="latin-1")
            for row in csv.reader(io.StringIO(text)):
                if len(row) > 5 and re.fullmatch(r"\d+", row[4] or "") and "CELL" in row[5]:
                    self.layout.setdefault(row[1], (row[2].zfill(4), int(row[4]), int(row[5].split()[0])))
        finally:
            t5.RAW, t5.SEQ_YEARS = saved
        self.states = sorted(d.name for d in (RAW / str(year)).iterdir() if d.is_dir())
        if len(self.states) != 53:
            raise ValueError(f"{year}: {len(self.states)} state folders")
        self.geo = {}
        for st in self.states:
            g = pd.read_csv(RAW / str(year) / st / f"g{year}1{st}.csv", header=None, dtype=str, encoding="latin-1")
            geo_col = next(c for c in g.columns if re.fullmatch(r"04000US\d{2}|01000US", str(g.at[0, c])))
            g = g[g[2].isin(["010"] if st == "us" else ["040"]) & (g[3] == "00")]
            if len(g) != 1:
                raise ValueError(f"{year} {st}: {len(g)} records of the whole unit")
            self.geo[st] = dict(zip(g[4].astype(int), g[2] + "0000US" + g[geo_col].str.split("US").str[1]))

    def has(self, table: str) -> bool:
        return table in self.layout and table in self.labels_all

    def table(self, table: str, cols: list[str]) -> pd.DataFrame:
        if table not in self.cache:
            seq, start, cells = self.layout[table]
            if len(self.labels_all[table]) != cells:
                raise ValueError(f"{self.year} {table}: {len(self.labels_all[table])} shell rows, {cells} cells")
            parts = []
            for st in self.states:
                path = RAW / str(self.year) / st / f"e{self.year}1{st}{seq}000.txt"
                if not path.stat().st_size:
                    continue
                e = pd.read_csv(path, header=None, dtype=str, encoding="latin-1")
                e = e[e[5].astype(int).isin(self.geo[st])]
                data = {"GEO_ID": e[5].astype(int).map(self.geo[st]).values}
                # suppressed cells are "." (or empty): read as missing, so a strict region falls to 'no data'
                data.update({f"{table}_E{k + 1:03d}": e[start - 1 + k].replace(".", None).values for k in range(cells)})
                parts.append(pd.DataFrame(data))
            self.cache[table] = pd.concat(parts, ignore_index=True)
        return self.cache[table][["GEO_ID"] + cols]

    def read_part(self, table: str, leaves_cfg, product: int, year: int):
        labels = self.labels_all[table]
        if table == "C16001":
            leaves = [n for n, (_, ind) in sorted(labels.items()) if ind == 1]   # each language with its total
        elif leaves_cfg == "auto":
            leaves = base.auto_leaves(labels)
        else:
            newest = base.load_labels(table)
            if any(labels[n][0].rstrip(":") != newest[n][0].rstrip(":") for n in leaves_cfg):
                raise ValueError(f"{self.year} {table}: rows differ from the newest release")
            leaves = leaves_cfg
        names = base.category_names(labels, leaves)
        if len(set(names.values())) != len(leaves):
            raise ValueError(f"{self.year} {table}: duplicate category names")
        tcol = f"{table}_E{base.TOTAL:03d}"
        lcols = [f"{table}_E{n:03d}" for n in leaves]
        return self.table(table, [tcol] + lcols).copy(), lcols, {c: names[n] for c, n in zip(lcols, leaves)}, tcol


def transform() -> pd.DataFrame:
    frames = []
    skip = census_taken()
    saved = (base.read_part, base.source_id)
    try:
        base.source_id = lambda product, year: SOURCE_ID
        for year in YEARS:
            rel = Release(year)
            base.read_part = rel.read_part
            for key in KEYS:
                if any((lvl, base.TABLES[key]["variable"], year) in skip for lvl in LEVELS):
                    print(year, key, "left out: the decennial census gives it")
                    continue
                df = base.transform_release(key, 1, year, strict=True)
                df = df[df["level"].isin(LEVELS)]
                pr_parts = base.TABLES[key].get("pr_parts")
                if pr_parts and all(rel.has(t) for t, _ in pr_parts):
                    pr = base.transform_release(key, 1, year, strict=True, parts=pr_parts)
                    pr = pr[(pr["level"] == "state") & (pr["region_id"] == base.PR_STATE)]
                    if (pr["category"] != schema.NO_DATA_CATEGORY).any():
                        df = pd.concat([df[~((df["level"] == "state") & (df["region_id"] == base.PR_STATE))], pr])
                real = df[df["category"] != schema.NO_DATA_CATEGORY]
                print(year, key, real.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
                      real["category"].nunique(), "categories")
                frames.append(df)
    finally:
        base.read_part, base.source_id = saved
    return schema.coerce(pd.concat(frames, ignore_index=True)[schema.COLUMNS])


def main() -> int:
    df = transform()
    df.to_parquet(OUT, index=False)
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
