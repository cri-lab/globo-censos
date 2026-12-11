"""Chamber of Deputies election 2023 in Luxembourg (elections.public.lu, provisional count) -> common long format,
election mode (Q164).

Votes per list (`suffragesTotal`: list votes + preferential votes; names as published) for Luxembourg (NUTS 0 "LU")
and for each of the 100 communes (GISCO LAU 2024, matched by name), postal votes included. Share = votes / votes
cast of the area (`suffragesExprimes`, the sum of the lists). The national figure is the sum of the communes, as
published (unweighted: a voter of the South has 23 votes, one of the East 7). NUTS 3 (the whole country) stays with
EU-NED (2023).

Output: data/processed/luxembourg_legislatives2023.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_lu_legislatives.py
"""
from __future__ import annotations

import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "luxembourg" / "legislatives2023"
SOURCE_ID = "luxembourg/legislatives2023"
OUT = schema.PROCESSED_DIR / "luxembourg_legislatives2023.csv"
COUNTRY, YEAR = "LU", 2023
ALIASES = {"Redange/Attert": "Redange-sur-Attert"}   # the commune's two official spellings (GISCO uses the second)
# English names of the lists EU-NED does not have; the others take EU-NED's English name through the links in
# config/election_families.yaml.
ENGLISH = {
    "VOLT Luxembourg - Lëtzebuerg": "Volt Luxembourg",
    "déi Konservativ - d'Fräiheetspartei": "The Conservatives – Freedom Party",
}


def plain(name: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", name.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z]", "", s)


def lists(entity: ET.Element) -> tuple[int, list[tuple[str, int]]]:
    res = entity.find("resultats")
    rows = [(l.findtext("noms/nom").strip(), int(l.get("suffragesTotal"))) for l in res.iter("liste")]
    if sum(v for _, v in rows) != int(res.get("suffragesExprimes")):
        raise ValueError(f"{entity.findtext('nom')}: list votes != votes cast")
    return int(res.get("suffragesExprimes")), rows


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    root = ET.parse(RAW / "leg2023.xml").getroot()
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str).query("country == @COUNTRY")
    by_name = {plain(n): r for n, r in zip(cat["name"], cat["region_id"])}
    recs = []
    for e in root.iter("entite"):
        if e.get("type") != "COMMUNE":
            continue
        name = e.findtext("nom")
        rid = by_name.get(plain(ALIASES.get(name, name)))
        if rid is None:
            raise ValueError(f"commune {name!r}: not in LAU 2024")
        recs += [(rid, n, v) for n, v in lists(e)[1] if v]
    v = pd.DataFrame(recs, columns=["region_id", "category", "value"])
    if set(v["region_id"]) != set(cat["region_id"]):
        raise ValueError("communes without results")
    country = next(e for e in root.iter("entite") if e.get("type") == "PAYS")
    nat = pd.Series(dict(lists(country)[1]), dtype=float)
    if not v.groupby("category")["value"].sum().astype(float).sort_index().equals(nat[nat > 0].sort_index()):
        raise ValueError("the communes do not add up to the country")

    def shares(df: pd.DataFrame, level: str) -> pd.DataFrame:
        g = df.groupby(["region_id", "category"], as_index=False)["value"].sum()
        g["share"] = g["value"] / g.groupby("region_id")["value"].transform("sum")
        return g.assign(level=level, year=YEAR, value=g["value"].astype(float))[
            ["region_id", "level", "year", "category", "value", "share"]]

    data = pd.concat([oe.with_gaps(shares(v.assign(region_id=COUNTRY), "NUTS0")),
                      oe.with_gaps(shares(v, "LAU"), bv="LAU2024")], ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
        if p in ENGLISH:
            labels[p] = ENGLISH[p]
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
