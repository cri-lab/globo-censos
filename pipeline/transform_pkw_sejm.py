"""Sejm election 2023 (PKW) -> common long format, election mode (Q164).

Votes per committee list for Poland (NUTS 0 "PL": voivodeships + ships + abroad, the PKW's own way of summing its
protocols) and every municipality (GISCO LAU 2024 via the Eurostat LAU code, whose digits 5-6, 10-11 and 12-13 are
the TERYT voivodeship, county and municipality numbers; Warsaw, one LAU, is the county row 146501, not its 18 districts).
Share = votes / valid votes for all lists. Committee names as published (trailing spaces removed).

Output: data/processed/polska_pkw_sejm.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_pkw_sejm.py
"""
from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "polska" / "pkw_sejm"
LAU_TABLE = schema.RAW_DIR / "europa" / "eurostat_lau_nuts" / "EU-27-LAU-2024-NUTS-2024.xlsx"
SOURCE_ID = "polska/pkw_sejm"
OUT = schema.PROCESSED_DIR / "polska_pkw_sejm.csv"
COUNTRY = "PL"
YEAR = 2023
VALID = "Liczba głosów ważnych oddanych łącznie na wszystkie listy kandydatów"
WARSAW = "146501"


def read(unit: str) -> pd.DataFrame:
    z = zipfile.ZipFile(RAW / f"wyniki_gl_na_listy_po_{unit}_sejm_csv.zip")
    return pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), sep=";", dtype=str, encoding="utf-8-sig")


def rows_of(df: pd.DataFrame, ids: pd.Series, level: str, lists: list[str]) -> list[list]:
    out = []
    for rid, (_, r) in zip(ids, df.iterrows()):
        valid = float(r[VALID])
        votes = [(c.strip(), float(r[c])) for c in lists if pd.notna(r[c])]
        if abs(sum(v for _, v in votes) - valid) > 0.5:
            raise ValueError(f"{rid}: lists do not add up to the valid votes")
        out += [[rid, level, YEAR, c, v, v / valid] for c, v in votes if v > 0]
    return out


def build():
    woj, pow_, gmi = read("wojewodztwach"), read("powiatach"), read("gminach")
    if len(woj) != 16:
        raise ValueError("expected 16 voivodeships")
    extra = pow_[pow_["Powiat"].isin(["statki", "zagranica"])]
    nat = pd.concat([woj, extra], ignore_index=True)
    lists = list(woj.columns[list(woj.columns).index(VALID):])   # VALID, then the lists (same in the three files)
    if any(list(f.columns[list(f.columns).index(VALID):]) != lists for f in (pow_, gmi)):
        raise ValueError("the files do not list the same committees")
    nat_sum = nat[lists].apply(pd.to_numeric).sum().to_frame().T
    rows = rows_of(nat_sum, pd.Series([COUNTRY]), "NUTS0", lists[1:])
    lau = pd.read_excel(LAU_TABLE, sheet_name=COUNTRY, dtype=str)
    c = lau["LAU CODE"]
    teryt = dict(zip(c.str[4:6] + c.str[9:11] + c.str[11:13], lau["EU LAU CODE"]))
    if len(teryt) != len(lau):
        raise ValueError("TERYT keys of the LAU table are not unique")
    g = gmi[gmi["TERYT Gminy"].notna()].copy()
    g["t"] = g["TERYT Gminy"].str.zfill(6)
    g = g[g["t"].isin(teryt)]
    w = pow_[pow_["TERYT Powiatu"] == WARSAW].assign(t=WARSAW)
    mun = pd.concat([g, w], ignore_index=True)
    missing = set(teryt) - set(mun["t"])
    if missing:
        raise ValueError(f"municipalities without a result: {sorted(missing)[:5]}")
    rows_l = rows_of(mun, mun["t"].map(teryt), "LAU", lists[1:])
    cols = ["region_id", "level", "year", "category", "value", "share"]
    data = pd.concat([oe.with_gaps(pd.DataFrame(rows, columns=cols)),
                      oe.with_gaps(pd.DataFrame(rows_l, columns=cols), bv="LAU2024")], ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(x for x in data["category"].unique() if x != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
