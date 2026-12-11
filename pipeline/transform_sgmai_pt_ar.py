"""Assembly of the Republic election 2025 in Portugal (Ministry of Internal Administration, SGMAI) -> common long
format, election mode (Q164).

Votes per party or coalition (the name the SGMAI publishes for each acronym) for Portugal (NUTS 0 "PT": domestic +
abroad) and for every civil parish (GISCO LAU 2024 `PT_<DICOFRE>`). Share = votes / valid votes of the area (the sum
of the party votes; blank and null votes are not part of it). The parishes must add up to the domestic total. NUTS 3
stays with EU-NED (2024): this source adds the newer country figure and the parishes.

Output: data/processed/portugal_sgmai_ar2025.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_sgmai_pt_ar.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "portugal" / "sgmai_ar2025"
SOURCE_ID = "portugal/sgmai_ar2025"
OUT = schema.PROCESSED_DIR / "portugal_sgmai_ar2025.csv"
COUNTRY, YEAR = "PT", 2025
DOMESTIC, ABROAD = "LOCAL-500000", "FOREIGN-600000"
# English names of the parties EU-NED does not name in English; the others take EU-NED's English name through the
# links in config/election_families.yaml.
ENGLISH = {
    "Partido Socialista": "Socialist Party",
    "ALTERNATIVA DEMOCRÁTICA NACIONAL": "National Democratic Alternative",
    "Juntos pelo Povo": "Together for the People",
    "Reagir Incluir Reciclar": "React Include Recycle",
    "Ergue-te": "Rise Up",
    "Nós, Cidadãos!": "We, Citizens!",
    "NOVA DIREITA": "New Right",
    "PARTIDO LIBERAL SOCIAL": "Social Liberal Party",
    "Partido Popular Monárquico": "People's Monarchist Party",
    "Partido Trabalhista Português": "Portuguese Labour Party",
    "Partido da Terra": "Earth Party",
    "Volt Portugal": "Volt Portugal",
    "PSD/CDS/PPM": "PSD/CDS/PPM coalition",
    "Partido Comunista dos Trabalhadores Portugueses": "Portuguese Workers' Communist Party",
}


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    names = {p["acronym"]: p["name"] for p in json.loads((RAW / "parties-AR.json").read_text(encoding="utf-8"))}
    lau = set(pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str).query("country == @COUNTRY")["region_id"])
    recs, totals = [], {}
    with open(RAW / "results.jsonl", encoding="utf-8") as fh:
        for line in fh:
            a = json.loads(line)
            key, cur = a["territoryKey"], a["currentResults"]
            if cur["hasNoVoting"]:
                raise ValueError(f"{key}: no voting")
            rows = [(names[p["acronym"]], int(p["votes"])) for p in cur["resultsParty"] if p["votes"]]
            if key in (DOMESTIC, ABROAD):
                totals[key] = pd.Series(dict(rows), dtype=float)
                if key == ABROAD:
                    recs += [(None, n, v) for n, v in rows]
                continue
            rid = f"{COUNTRY}_{key.split('-')[1]}"
            if rid not in lau:
                raise ValueError(f"{key}: not a LAU 2024 parish")
            recs += [(rid, n, v) for n, v in rows]
    v = pd.DataFrame(recs, columns=["region_id", "category", "value"])
    parishes = v.dropna(subset=["region_id"])
    if set(parishes["region_id"]) != lau:
        raise ValueError(f"parishes without results: {sorted(lau - set(parishes['region_id']))[:5]}")
    domestic = parishes.groupby("category")["value"].sum()
    if not domestic.astype(float).sort_index().equals(totals[DOMESTIC].sort_index()):
        raise ValueError("the parishes do not add up to the domestic total")

    def shares(df: pd.DataFrame, level: str) -> pd.DataFrame:
        g = df.groupby(["region_id", "category"], as_index=False)["value"].sum()
        g["share"] = g["value"] / g.groupby("region_id")["value"].transform("sum")
        return g.assign(level=level, year=YEAR, value=g["value"].astype(float))[
            ["region_id", "level", "year", "category", "value", "share"]]

    data = pd.concat([oe.with_gaps(shares(v.assign(region_id=COUNTRY), "NUTS0")),
                      oe.with_gaps(shares(parishes, "LAU"), bv="LAU2024")], ignore_index=True)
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
