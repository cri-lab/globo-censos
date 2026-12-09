r"""UN Demographic Yearbook "Population by language" (UNdata record view) -> language mode, national level.

Reads   data/raw/world/undyb_language/<iso2>.html  (pipeline/download_undyb_language.py)
Writes  data/processed/europa_undyb_language.csv + .labels_en.json (published in English)

Rows used: area "Total", sex "Both Sexes", the newest census year of each country; every published language
(including "Other") with its count, share = count / published Total. The categories must add up to the Total.
Variable `main_language` (Malta: NSO's census volume 3 calls the topic the main language spoken; UNSD gives no
definition); universe as in the UNSD footnote (Malta: population aged 5 and over). Geography: NUTS 2024 NUTS 0 (the
other NUTS 0 regions `no data`).
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "world" / "undyb_language"
OUT = schema.PROCESSED_DIR / "europa_undyb_language.csv"
SOURCE_ID = "world/undyb_language"
LAYER, VARIABLE, LEVEL, BV = "language", "main_language", "NUTS0", "NUTS2024"
COUNTRIES = {"MT": "Malta"}
HEADER = ["Country or Area", "Year", "Area", "Sex", "Language", "Record Type", "Reliability", "Source Year", "Value"]


def read_page(path: Path) -> pd.DataFrame:
    s = path.read_text(encoding="utf-8", errors="replace")
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", s, re.S):
        cells = [html.unescape(re.sub("<[^>]+>", "", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        rows.append(cells)
    start = next(i for i, r in enumerate(rows) if r[:len(HEADER)] == HEADER)
    data = [r[:len(HEADER)] for r in rows[start + 1:] if len(r) >= len(HEADER) and r[1].isdigit()]
    df = pd.DataFrame(data, columns=HEADER)
    df["Value"] = pd.to_numeric(df["Value"].str.replace(",", ""))
    df["Year"] = df["Year"].astype(int)
    return df


def build() -> pd.DataFrame:
    rows = []
    for iso, name in COUNTRIES.items():
        df = read_page(RAW / f"{iso}.html")
        df = df[(df["Country or Area"] == name) & (df["Area"] == "Total") & (df["Sex"] == "Both Sexes")]
        year = int(df["Year"].max())
        df = df[df["Year"] == year]
        total = float(df.loc[df["Language"] == "Total", "Value"].iloc[0])
        langs = df[df["Language"] != "Total"]
        if abs(langs["Value"].sum() - total) > 0.5:
            raise ValueError(f"{iso} {year}: languages add up to {langs['Value'].sum()}, total {total}")
        for r in langs.itertuples():
            rows.append([iso, LEVEL, BV, year, LAYER, VARIABLE, r.Language, float(r.Value), r.Value / total, SOURCE_ID])
    cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{BV}.regions.csv", dtype=str, keep_default_na=False)
    year = max(r[3] for r in rows)
    for rid in sorted(set(cat.loc[cat["level"] == LEVEL, "region_id"]) - set(COUNTRIES)):
        rows.append([rid, LEVEL, BV, year, LAYER, VARIABLE, schema.NO_DATA_CATEGORY, None, None, SOURCE_ID])
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = build()
    df.to_csv(OUT, index=False)
    cats = sorted(c for c in df["category"].unique() if c != schema.NO_DATA_CATEGORY)
    OUT.with_name(OUT.stem + ".labels_en.json").write_text(json.dumps({VARIABLE: {c: c for c in cats}}, indent=1),
                                                         encoding="utf-8")
    print(f"{OUT.name}: {len(df)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
