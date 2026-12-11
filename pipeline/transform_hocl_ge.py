"""UK general election 2024 (House of Commons Library) -> common long format, election mode (Q164.1 B1).

Candidate votes added up by party ("Main party name" as published; candidates without a party: "Independent" or "Speaker", as the file flags them) for
the four UK nations (UKCTRY2023 `nation`) and the 12 ITL 1 regions (UKITL2021: the nine English regions, matched by
name, plus Wales, Scotland and Northern Ireland). Every constituency lies wholly inside one nation and one region:
plain sums, nothing split. Share = votes / valid votes of the area (the sum of the candidate votes; the national sum
equals the published total of valid votes, which is checked).

Output: data/processed/uk_hocl_ge2024.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_hocl_ge.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "uk" / "hocl_ge2024" / "candidacies.csv"
SOURCE_ID = "uk/hocl_ge2024"
OUT = schema.PROCESSED_DIR / "uk_hocl_ge2024.csv"
COUNTRY, YEAR = "UK", 2024
EUNED_CODE = "GB"   # the United Kingdom in EU-NED (party links, config/election_families.yaml)
NATION_ITL1 = {"W92000004": "TLL", "S92000003": "TLM", "N92000002": "TLN"}


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    d = pd.read_csv(RAW, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    d = d[d["Election is by-election"] == "false"]
    d["votes"] = d["Candidate vote count"].astype(int)
    total = int(d["Total valid votes in general election"].iloc[0])
    if d["votes"].sum() != total:
        raise ValueError(f"candidate votes {d['votes'].sum()} != published valid votes {total}")
    if d["Constituency geographic code"].nunique() != 650:
        raise ValueError("expected 650 constituencies")
    itl = pd.read_csv(schema.BOUNDARIES_DIR / "UKITL2021.regions.csv", dtype=str, keep_default_na=False)
    itl = itl[itl["level"] == "ITL1"]
    by_name = {oe.norm(n.replace(" (England)", "")): r for n, r in zip(itl["name"], itl["region_id"])}
    eng = d["English region name"] != ""
    d.loc[eng, "itl1"] = d.loc[eng, "English region name"].map(lambda n: by_name[oe.norm(n.replace(" of England", ""))])
    d.loc[~eng, "itl1"] = d.loc[~eng, "Country geographic code"].map(NATION_ITL1)
    if d["itl1"].isna().any():
        raise ValueError(f"no ITL 1 region for {d.loc[d['itl1'].isna(), 'Constituency name'].unique()[:5]}")
    # Candidates without a party, as the file flags them: independents and the Commons Speaker
    d["party"] = d["Main party name"]
    d.loc[(d["party"] == "") & (d["Candidate is standing as independent"] == "true"), "party"] = "Independent"
    d.loc[(d["party"] == "") & (d["Candidate is standing as Commons Speaker"] == "true"), "party"] = "Speaker"
    if (d["party"] == "").any():
        raise ValueError("candidates without a party, independent or Speaker flag")

    def shares(key: str, level: str) -> list[list]:
        g = d.groupby([key, "party"], as_index=False)["votes"].sum()
        tot = g.groupby(key)["votes"].transform("sum")
        g, tot = g[g["votes"] > 0], tot[g["votes"] > 0]
        return [[k, level, YEAR, p, float(v), v / t] for k, p, v, t in zip(g[key], g["party"], g["votes"], tot)]

    cols = ["region_id", "level", "year", "category", "value", "share"]
    data = pd.concat([oe.with_gaps(pd.DataFrame(shares("Country geographic code", "nation"), columns=cols), bv="UKCTRY2023"),
                      oe.with_gaps(pd.DataFrame(shares("itl1", "ITL1"), columns=cols), bv="UKITL2021")],
                     ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(EUNED_CODE, p)
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
