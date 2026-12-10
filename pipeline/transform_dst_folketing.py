"""Folketing election 2026 (Statistics Denmark, FV26TOT + FVKOM) -> common long format, election mode (Q164).

Valid votes per party list, as published with their ballot letter ("A. Socialdemokratiet"), plus candidates outside
the parties, for Denmark (NUTS 0 "DK") and every municipality (GISCO LAU 2024, `DK_<code>`); share = votes / valid
votes. The municipalities must add up to the national figures (checked). English names from DST's English table.

Output: data/processed/danmark_dst_folketing.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_dst_folketing.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "danmark" / "dst_folketing"
SOURCE_ID = "danmark/dst_folketing"
OUT = schema.PROCESSED_DIR / "danmark_dst_folketing.csv"
COUNTRY = "DK"
YEAR = 2026
VALID = "GYLD_IALT"
OUTSIDE = "UDENFOR_IALT"          # candidates outside the parties
LETTER = re.compile(r"^[A-ZÆØÅ]\. ")


def read(name: str) -> pd.DataFrame:
    d = pd.read_csv(RAW / name, sep=";", dtype=str)
    for col in ("VALRES", "OMRÅDE"):
        d[[f"{col}_code", f"{col}_text"]] = d[col].str.split(" ", n=1, expand=True)
    d["votes"] = pd.to_numeric(d["INDHOLD"], errors="coerce")
    return d


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    nat, mun = read("FV26TOT_da.csv"), read(f"FVKOM_{YEAR}_da.csv")
    en = {v["id"]: v["text"] for v in json.loads((RAW / "VALRES_en.json").read_text(encoding="utf-8"))
          ["variables"][0]["values"]}
    is_party = lambda d: d["VALRES_text"].str.match(LETTER) | (d["VALRES_code"] == OUTSIDE)  # noqa: E731
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    rows, labels = [], {}
    for rid, level, g in [(COUNTRY, "NUTS0", nat), *[(f"DK_{c}", "LAU", x) for c, x in mun.groupby("OMRÅDE_code")]]:
        if level == "LAU" and rid not in lau_ids:
            raise ValueError(f"municipality {rid} not in LAU 2024")
        valid = float(g.loc[g["VALRES_code"] == VALID, "votes"].iloc[0])
        p = g[is_party(g) & (g["votes"] > 0)]
        if abs(p["votes"].sum() - valid) > 0.5:
            raise ValueError(f"{rid}: parties {p['votes'].sum()} != valid votes {valid}")
        rows += [[rid, level, YEAR, t, float(v), float(v) / valid] for t, v in zip(p["VALRES_text"], p["votes"])]
        labels.update({t: en.get(c, t) for c, t in zip(p["VALRES_code"], p["VALRES_text"])})
    data = pd.DataFrame(rows, columns=["region_id", "level", "year", "category", "value", "share"])
    m = data[data["level"] == "LAU"].groupby("category")["value"].sum()
    n = data[data["level"] == "NUTS0"].set_index("category")["value"]
    if (m.reindex(n.index).fillna(0) - n).abs().max() > 0.5:
        raise ValueError("municipalities do not add up to the national figures")
    data = pd.concat([oe.with_gaps(data[data["level"] == "NUTS0"]),
                      oe.with_gaps(data[data["level"] == "LAU"], bv="LAU2024")], ignore_index=True)
    fams = {COUNTRY: {}}
    for t in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        if t.startswith("Kandidater uden for partierne"):
            fams[COUNTRY][t] = "Independents"
            continue
        fams[COUNTRY][t] = oe.family_and_label(COUNTRY, LETTER.sub("", t))[0]
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
