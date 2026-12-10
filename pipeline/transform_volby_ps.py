"""Chamber of Deputies election 2025 (ČSÚ, volby.gov.cz) -> common long format, election mode (Q164).

Votes per party list for the Czech Republic (NUTS 0 "CZ"), the 14 regions (NUTS 3, matched by name) and every
municipality (GISCO LAU 2024, `CZ_<municipality code>`; municipalities with city districts taken as a whole, the
city districts themselves are not used). Share = votes / valid votes. Party names as published (NAZ_STR).

Output: data/processed/cesko_volby_ps.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_volby_ps.py
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "cesko" / "volby_ps"
SOURCE_ID = "cesko/volby_ps"
OUT = schema.PROCESSED_DIR / "cesko_volby_ps.csv"
COUNTRY = "CZ"
YEAR = 2025
NS = {"v": "http://www.volby.cz/ps/"}
WHOLE = {"OBEC_BEZ_MCMO", "OBEC_S_MCMO"}


def region_ids() -> dict[str, str]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    c = cat[(cat["level"] == "NUTS3") & cat["region_id"].str.startswith(COUNTRY)]
    return dict(zip(c["name"], c["region_id"]))


def match_region(name: str, ids: dict[str, str]) -> str:
    key = oe.norm(name.replace("Hl. m.", "Hlavní město"))
    hits = [r for n, r in ids.items() if key in oe.norm(n)]
    if len(hits) != 1:
        raise ValueError(f"region {name!r}: {hits}")
    return hits[0]


def rows_of(el, rid: str, level: str, names: dict[str, str], tag: str) -> list[list]:
    valid = float(el.find("v:UCAST", NS).get("PLATNE_HLASY"))
    out = []
    for s in el.findall(f"v:{tag}", NS):
        h = s if tag == "HLASY_STRANA" else s.find("v:HODNOTY_STRANA", NS)
        votes = float(h.get("HLASY"))
        if votes > 0:
            out.append([rid, level, YEAR, names[s.get("KSTRANA")], votes, votes / valid])
    if abs(sum(r[4] for r in out) - valid) > 0.5:
        raise ValueError(f"{rid}: party votes do not add up to the valid votes")
    return out


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    root = ET.parse(RAW / "vysledky.xml").getroot()
    names = {s.get("KSTRANA"): s.get("NAZ_STR") for s in root.iter(f"{{{NS['v']}}}STRANA")}
    ids = region_ids()
    rows = rows_of(root.find("v:CR", NS), COUNTRY, "NUTS0", names, "STRANA")
    for k in root.findall("v:KRAJ", NS):
        rows += rows_of(k, match_region(k.get("NAZ_KRAJ"), ids), "NUTS3", names, "STRANA")
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    mun = []
    for f in sorted((RAW / "okresy").glob("*.xml")):
        for o in ET.parse(f).getroot().iter(f"{{{NS['v']}}}OBEC"):
            if o.get("TYP_OBEC") not in WHOLE:
                continue
            rid = f"CZ_{o.get('CIS_OBEC')}"
            if rid not in lau_ids:
                raise ValueError(f"municipality {rid} {o.get('NAZ_OBEC')} not in LAU 2024")
            mun += rows_of(o, rid, "LAU", names, "HLASY_STRANA")
    cols = ["region_id", "level", "year", "category", "value", "share"]
    data = pd.concat([oe.with_gaps(pd.DataFrame(rows, columns=cols)),
                      oe.with_gaps(pd.DataFrame(mun, columns=cols), bv="LAU2024")], ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
