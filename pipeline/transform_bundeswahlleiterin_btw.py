"""Bundestag election 2025 (Die Bundeswahlleiterin, kerg2.csv) -> common long format, election mode (Q164).

Second votes (party lists) of every party for the federal territory (NUTS 0 "DE") and the 16 Länder (NUTS 1, matched
by name with the NUTS 2024 catalogue). Share = votes / valid second votes of the area. Party names as published.
Constituencies are not used (they are not NUTS units); the districts come from EU-NED (NUTS 3).

Output: data/processed/deutschland_bundeswahlleiterin_btw.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_bundeswahlleiterin_btw.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "deutschland" / "bundeswahlleiterin_btw" / "kerg2.csv"
SOURCE_ID = "deutschland/bundeswahlleiterin_btw"
OUT = schema.PROCESSED_DIR / "deutschland_bundeswahlleiterin_btw.csv"
COUNTRY = "DE"


def load() -> pd.DataFrame:
    k = pd.read_csv(RAW, sep=";", skiprows=9, dtype=str, encoding="utf-8-sig")
    k = k[(k["Stimme"] == "2") & k["Gebietsart"].isin(["Bund", "Land"])]
    k["Anzahl"] = pd.to_numeric(k["Anzahl"])
    return k


def region_ids(k: pd.DataFrame) -> dict[tuple[str, str], tuple[str, str]]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts1 = cat[(cat["level"] == "NUTS1") & cat["region_id"].str.startswith(COUNTRY)]
    by_name = {oe.norm(n): r for n, r in zip(nuts1["name"], nuts1["region_id"])}
    out = {}
    for art, nr, name in k[["Gebietsart", "Gebietsnummer", "Gebietsname"]].drop_duplicates().itertuples(index=False):
        if art == "Bund":
            out[(art, nr)] = (COUNTRY, "NUTS0")
        elif oe.norm(name) in by_name:
            out[(art, nr)] = (by_name[oe.norm(name)], "NUTS1")
        else:
            raise ValueError(f"Land {name!r} not in the NUTS 2024 catalogue")
    if sum(1 for _, lv in out.values() if lv == "NUTS1") != 16:
        raise ValueError("expected 16 Länder")
    return out


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    k = load()
    ids = region_ids(k)
    year = int(pd.to_datetime(k["Wahltag"].iloc[0], dayfirst=True).year)
    rows = []
    for (art, nr), g in k.groupby(["Gebietsart", "Gebietsnummer"]):
        rid, level = ids[(art, nr)]
        valid = g.loc[(g["Gruppenart"] == "System-Gruppe") & (g["Gruppenname"] == "Gültige"), "Anzahl"]
        if len(valid) != 1:
            raise ValueError(f"{rid}: valid second votes not found")
        parties = g[(g["Gruppenart"] == "Partei") & g["Anzahl"].notna() & (g["Anzahl"] > 0)]
        total = float(valid.iloc[0])
        if abs(parties["Anzahl"].sum() - total) > 0.5:
            raise ValueError(f"{rid}: party votes {parties['Anzahl'].sum()} != valid votes {total}")
        rows += [[rid, level, year, p, float(v), float(v) / total]
                 for p, v in zip(parties["Gruppenname"], parties["Anzahl"])]
    data = pd.DataFrame(rows, columns=["region_id", "level", "year", "category", "value", "share"])
    labels, fams = {}, {COUNTRY: {}}
    for p in sorted(data["category"].unique()):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
    return oe.with_gaps(data), labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
