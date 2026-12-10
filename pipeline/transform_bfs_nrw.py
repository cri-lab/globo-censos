"""National Council election 2023 (FSO, opendata.swiss) -> common long format, election mode (Q164).

- Switzerland (NUTS 0 "CH") and the 26 cantons (NUTS 3, matched by name): value = the FSO's notional voters
  ("fiktive Wählende"), share = party strength.
- Communes (GISCO LAU 2024, `CH_CH<FSO number>`): value = party (list) votes, share = party strength.
Party groups as the FSO publishes them (German names); "Übrige" (other lists) is kept as published.
The pseudo-communes of the Swiss abroad (19xxx) have no territory: their votes are inside the canton and national
figures only.

Output: data/processed/schweiz_bfs_nrw.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_bfs_nrw.py
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "schweiz" / "bfs_nrw" / "sd-t-17.02-NRW2023-parteien-appendix.csv"
SOURCE_ID = "schweiz/bfs_nrw"
OUT = schema.PROCESSED_DIR / "schweiz_bfs_nrw.csv"
COUNTRY = "CH"
ABROAD_FROM = 19000   # FSO numbers of the pseudo-communes of the Swiss abroad


def load() -> pd.DataFrame:
    # The file mixes UTF-8 and Windows-1252 lines: decode each line on its own.
    lines = []
    for raw in RAW.read_bytes().splitlines():
        try:
            lines.append(raw.decode("utf-8"))
        except UnicodeDecodeError:
            lines.append(raw.decode("cp1252"))
    return pd.read_csv(io.StringIO("\n".join(lines).lstrip("\ufeff")), sep=";")


def canton_ids() -> dict[str, str]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    c = cat[(cat["level"] == "NUTS3") & cat["region_id"].str.startswith(COUNTRY)]
    return {oe.norm(n): r for n, r in zip(c["name"], c["region_id"])}


def area_rows(g: pd.DataFrame, rid: str, level: str, value_col: str, year: int) -> list[list]:
    g = g[g["partei_staerke"].notna() & (g["partei_staerke"] > 0)]
    total = g["partei_staerke"].sum()
    if abs(total - 100) > 0.05:
        raise ValueError(f"{rid}: party strengths sum to {total}")
    return [[rid, level, year, p, None if pd.isna(v) else float(v), float(s) / total]
            for p, v, s in zip(g["partei_bezeichnung_de"], g[value_col], g["partei_staerke"])]


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    d = load()
    year = int(d["wahl_jahr"].iloc[0])
    cantons = canton_ids()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    rows = area_rows(d[d["ebene_resultat"] == "Schweiz"], COUNTRY, "NUTS0", "fiktive_waehlende", year)
    for name, g in d[d["ebene_resultat"] == "Kanton"].groupby("kanton_bezeichnung"):
        if oe.norm(name) not in cantons:
            raise ValueError(f"canton {name!r} not in the NUTS 2024 catalogue")
        rows += area_rows(g, cantons[oe.norm(name)], "NUTS3", "fiktive_waehlende", year)
    nuts = pd.DataFrame(rows, columns=["region_id", "level", "year", "category", "value", "share"])
    communes = d[(d["ebene_resultat"] == "Gemeinde") & (d["gemeinde_nummer"] < ABROAD_FROM)]
    rows = []
    for nr, g in communes.groupby("gemeinde_nummer"):
        rid = f"CH_CH{int(nr):04d}"
        if rid not in lau_ids:
            raise ValueError(f"commune {int(nr)} ({g['gemeinde_bezeichnung'].iloc[0]}) not in LAU 2024")
        rows += area_rows(g, rid, "LAU", "stimmen_partei", year)
    lau_df = pd.DataFrame(rows, columns=["region_id", "level", "year", "category", "value", "share"])
    data = pd.concat([oe.with_gaps(nuts), oe.with_gaps(lau_df, bv="LAU2024")], ignore_index=True)
    labels = dict(zip(d["partei_bezeichnung_de"], d["partei_bezeichnung_en"]))
    fams = {COUNTRY: {p: oe.family_and_label(COUNTRY, p)[0] for p in sorted(data["category"].unique())
                      if p != schema.NO_DATA_CATEGORY}}
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
