r"""Germany, population by citizenship (German / foreign) on 31 Dec 2000, from the Regionaldatenbank Deutschland
(table 12411-03-02-4), for the year-2000 step of the timeline (QUESTIONS.md Q125, Q141) -> common format.

Reads   data/raw/deutschland/regionalstatistik_citizenship_timeline/12411-03-02-4_2000-12-31.csv
        (download_regionalstatistik_germany_citizenship_timeline.py; checked against its SHA-256)
Writes  data/processed/deutschland_regionalstatistik_citizenship_timeline.csv and the .labels_en.json sidecar

Variable `citizenship` (layer culture): the whole resident population of the official population update
(Fortschreibung des Bevölkerungsstandes) on 31 Dec 2000, stored as year 2000 like the other German registers.
Categories as published (attribute labels of the variable "Nationalität"): "deutsch" and "ausländisch"; they add up
exactly to the published total ("Insgesamt") of every area (checked).

Geography (each figure where the database publishes it; nothing spread or summed):
  NUTS0  Deutschland -> DE.
  NUTS2  the Regierungsbezirke / statistical regions / Länder whose 3-digit code is the common prefix of every Kreis
         of one NUTS 2 2024 unit (LAU 2024 -> NUTS 2024): e.g. 091 Oberbayern = DE21, 146 Dresden = DED2, 120
         Brandenburg = DE40. The former Regierungsbezirke of Saxony (141-143) are not today's NUTS 2 units and are
         not used; the statistical regions 145-147 are.
  NUTS3  the Kreise / kreisfreie Städte whose 5-digit AGS is a Kreis of LAU 2024 (1:1 with NUTS 3 2024). The
         database lists both the Kreise of 2000 and today's Kreise recomputed for 2000 (Saxony, Saxony-Anhalt,
         Region Hannover); only today's are used, and for each Land whose Kreise are all present they add up to the
         Land (checked). Left 'no data', because the database has no figure for today's territory:
           - Göttingen (03159; Göttingen + Osterode am Harz merged in 2016) and the StädteRegion Aachen (05334;
             2009): the database gives only the former parts;
           - the six Landkreise of Mecklenburg-Vorpommern formed in 2011 (13071-13076): only the Kreise of 2000;
           - Wartburgkreis (16063): its figure is for the Kreis of 2000, without Eisenach, merged into it in 2021.
Every other region of the NUTS 2024 catalogue at the three levels gets an explicit 'no data' row.

Usage:  .venv\Scripts\python.exe pipeline/transform_regionalstatistik_germany_citizenship_timeline.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "deutschland/regionalstatistik_citizenship_timeline"
RAW = schema.RAW_DIR / "deutschland" / "regionalstatistik_citizenship_timeline" / "12411-03-02-4_2000-12-31.csv"
RAW_SHA256 = "32eb9e88215f83ccbd86921d379b132306ff8e4438d1be6e6fd6cd1b1cd12f5a"
OUT = schema.PROCESSED_DIR / "deutschland_regionalstatistik_citizenship_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "deutschland_regionalstatistik_citizenship_timeline.labels_en.json"
YEAR = 2000
NUTS = "NUTS2024"
CATEGORIES = {"german": "deutsch", "foreign": "ausländisch"}
EN_LABELS = {"deutsch": "German citizenship", "ausländisch": "Foreign citizenship"}
# Kreise of LAU 2024 whose code is in the table with the figure of a different (older) territory
STALE_KREISE = {"16063": "Wartburgkreis without Eisenach (merged into it on 1 Jul 2021)"}


def have_raw() -> bool:
    return RAW.is_file()


def read_raw() -> pd.DataFrame:
    if hashlib.sha256(RAW.read_bytes()).hexdigest() != RAW_SHA256:
        raise ValueError(f"{RAW.name}: SHA-256 differs from the retrieved file (see SOURCE.md)")
    raw = pd.read_csv(RAW, sep=";", dtype={"code": str})
    if (raw["german"] + raw["foreign"] != raw["total"]).any():
        raise ValueError("German + foreign differ from the total")
    return raw


def kreis_nuts3() -> dict[str, str]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DE_")]
    out = dict(zip(lau["lau_id"].str[3:8], lau["nuts3"]))
    if len(set(out.values())) != len(out):
        raise ValueError("Kreise and NUTS 3 units are not 1:1")
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    raw = read_raw()
    k3 = kreis_nuts3()
    kreise = raw[raw["level"] == "KREISE"].set_index("code")
    regbez = raw[raw["level"] == "REGBEZ"].set_index("code")
    laender = raw[raw["level"] == "DLAND"].set_index("code")
    units: list[tuple[str, str, pd.Series]] = [("NUTS0", "DE", raw[raw["level"] == "DINSG"].iloc[0])]
    # NUTS 2: one Regierungsbezirk / region code = the common 3-digit prefix of all the Kreise of the NUTS 2 unit
    n2_prefixes: dict[str, set[str]] = {}
    for kreis, n3 in k3.items():
        n2_prefixes.setdefault(n3[:4], set()).add(kreis[:3])
    for n2, prefixes in sorted(n2_prefixes.items()):
        if len(prefixes) == 1 and (p := next(iter(prefixes))) in regbez.index:
            units.append(("NUTS2", n2, regbez.loc[p]))
    # NUTS 3: today's Kreise present in the table, minus the stale ones
    present = {k: n3 for k, n3 in k3.items() if k in kreise.index and k not in STALE_KREISE}
    for land, row in laender.iterrows():
        mine = [k for k in k3 if k[:2] == land]
        if all(k in kreise.index for k in mine) and land != "16" and \
                kreise.loc[mine, "total"].sum() != row["total"]:
            raise ValueError(f"Land {land}: today's Kreise add up to {kreise.loc[mine, 'total'].sum()}, "
                             f"Land {row['total']}")
    units += [("NUTS3", n3, kreise.loc[k]) for k, n3 in sorted(present.items())]
    rows = []
    for level, rid, r in units:
        for col, cat in CATEGORIES.items():
            rows.append(dict(region_id=rid, level=level, boundary_version=NUTS, year=YEAR, layer="culture",
                             variable="citizenship", category=cat, value=float(r[col]), share=r[col] / r["total"],
                             source_id=SOURCE_ID))
    have = {(r["level"], r["region_id"]) for r in rows}
    cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{NUTS}.regions.csv", dtype=str, keep_default_na=False)
    for level in ("NUTS0", "NUTS2", "NUTS3"):
        rows += [dict(region_id=rid, level=level, boundary_version=NUTS, year=YEAR, layer="culture",
                      variable="citizenship", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID)
                 for rid in cat.loc[cat["level"] == level, "region_id"] if (level, rid) not in have]
    df = schema.coerce(pd.DataFrame(rows)[schema.COLUMNS])
    return df, {"citizenship": dict(EN_LABELS)}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; with figures", d.groupby("level")["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
