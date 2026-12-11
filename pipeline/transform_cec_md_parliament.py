"""Parliamentary election 2025 in the Republic of Moldova (Central Electoral Commission, results platform) -> common
long format, election mode (Q164).

Votes per electoral competitor (full Romanian name as published) for Moldova (country unit "MD" of MDADM2024: the
whole election, polling stations abroad and those for voters of the Left Bank of the Dniester included, as in the
CEC's national result) and for each first-level unit of MDRAI2020 (the 32 raioane, Chișinău, Bălți and ATU
Gagauzia), matched by the ISO 3166-2 code the platform gives each electoral district. The district of the
administrative-territorial units of the Left Bank (Transnistria and Bender vote together, at polling stations on the
right bank) does not match one unit of the map (MD-SN and MD-BD are drawn apart) and the polling stations abroad have
no region: both count only in the national figure; MD-SN and MD-BD stay `no data`. Share = votes / valid votes of
the area.

Output: data/processed/moldova_cec_parliament2025.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_cec_md_parliament.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "moldova" / "cec_parliament2025"
SOURCE_ID = "moldova/cec_parliament2025"
OUT = schema.PROCESSED_DIR / "moldova_cec_parliament2025.csv"
OUT_COUNTRY = OUT.with_name(OUT.stem + "_country.csv")
COUNTRY, YEAR = "MD", 2025
# Electoral district (`KeyId` of type 2) -> ISO 3166-2 code, as in the platform's district list ({id, mapID, title})
DISTRICTS = {
    "2": "MD-CU", "3": "MD-BA", "5": "MD-AN", "6": "MD-BS", "7": "MD-BR", "8": "MD-CA", "9": "MD-CT", "10": "MD-CL",
    "11": "MD-CS", "12": "MD-CM", "13": "MD-CR", "14": "MD-DO", "15": "MD-DR", "16": "MD-DU", "17": "MD-ED",
    "18": "MD-FA", "19": "MD-FL", "20": "MD-GL", "21": "MD-HI", "22": "MD-IA", "23": "MD-LE", "24": "MD-NI",
    "25": "MD-OC", "26": "MD-OR", "27": "MD-RE", "28": "MD-RI", "29": "MD-SI", "30": "MD-SO", "31": "MD-ST",
    "32": "MD-SD", "33": "MD-SV", "34": "MD-TA", "35": "MD-TE", "36": "MD-UN", "37": "MD-GA",
}
NATIONAL_ONLY = {"14721": "Left Bank of the Dniester", "14722": "abroad"}
# English names (Moldova is not in EU-NED; the independent candidates keep their names).
ENGLISH = {
    "Partidul Politic „Partidul Acțiune și Solidaritate”": "Party of Action and Solidarity",
    "Blocul Electoral „Patriotic al Socialiștilor, Comuniştilor, Inima și Viitorul Moldovei”":
        "Patriotic Electoral Bloc (Socialists, Communists, Heart and Future of Moldova)",
    "Blocul Electoral „ALTERNATIVA”": "Alternative Electoral Bloc",
    "Partidul Politic „Partidul Nostru”": "Our Party",
    "Partidul Politic „Democraţia Acasă”": "Democracy at Home Party",
    "Partidul Politic Partidul Social Democrat European": "European Social Democratic Party",
    "Partidul Politic Coaliţia pentru Unitate şi Bunăstare": "Coalition for Unity and Welfare",
    "Partidul Politic MIŞCAREA RESPECT MOLDOVA": "Respect Moldova Movement",
    "Partidul Politic Liga Oraşelor şi Comunelor": "League of Cities and Communes",
    "Blocul Electoral „ÎMPREUNĂ”": "Together Electoral Bloc",
    "Partidul politic Partidul Naţional Moldovenesc": "Moldovan National Party",
    "Partidul Politic Alianța Liberalilor și Democraților pentru Europa": "Alliance of Liberals and Democrats for Europe",
    "Partidul Politic Alianța „MOLDOVENII”": "Alliance of Moldovans",
    "Partidul Politic „Uniunea Creștin-Socială din Moldova”": "Christian-Social Union of Moldova",
    "Partidul Politic ALIANȚA PENTRU UNIREA ROMÂNILOR": "Alliance for the Union of Romanians",
    "Partidul Liberal": "Liberal Party",
    "Partidul Politic NOUA OPȚIUNE ISTORICĂ": "New Historical Option",
    "Blocul electoral „Blocul Unirea Națiunii”": "Nation's Union Bloc",
    "Partidul Politic „MOLDOVA MARE”": "Greater Moldova Party (withdrawn)",
}


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    res = pd.DataFrame(json.loads((RAW / "GetElectionResults.json").read_bytes().decode("utf-8-sig"))
                       ["Circumscriptions"])
    names = {c["CompetitorId"]: c["NameRo"]
             for c in json.loads((RAW / "competitors.json").read_text(encoding="utf-8"))}
    res["category"] = res["ElectionCompetitorId"].map(names)
    if res["category"].isna().any() or (res["TotalBalotsProcessed"] != res["TotalBalots"]).any():
        raise ValueError("competitor without a name, or polling stations not processed")
    if (res.groupby(["Type", "KeyId"])["BallotCount"].sum()
            != res.groupby(["Type", "KeyId"])["BallotsValidVotes"].first()).any():
        raise ValueError("competitor votes do not add up to the valid votes of an area")
    country = res[res["Type"] == 1]
    districts = res[res["Type"] == 2]
    if set(districts["KeyId"]) != set(DISTRICTS) | set(NATIONAL_ONLY):
        raise ValueError(f"unexpected electoral districts: {sorted(set(districts['KeyId']))}")
    if not (districts.groupby("category")["BallotCount"].sum().sort_index()
            .equals(country.set_index("category")["BallotCount"].sort_index())):
        raise ValueError("the districts do not add up to the country")
    raions = pd.read_csv(schema.BOUNDARIES_DIR / "MDRAI2020.regions.csv", dtype=str)
    if not set(DISTRICTS.values()) <= set(raions["region_id"]):
        raise ValueError("district code not in MDRAI2020")

    def rows(df: pd.DataFrame, level: str) -> pd.DataFrame:
        df = df[df["BallotCount"] > 0]
        return pd.DataFrame({"region_id": df["region_id"], "level": level, "year": YEAR,
                             "category": df["category"], "value": df["BallotCount"].astype(float),
                             "share": df["BallotCount"] / df["BallotsValidVotes"]})

    nat = rows(country.assign(region_id=COUNTRY), "NUTS0")
    raion = rows(districts[districts["KeyId"].isin(DISTRICTS)]
                 .assign(region_id=lambda d: d["KeyId"].map(DISTRICTS)), "raion")
    # Bender and Transnistria are pieces of both the country layer (MDADM2024) and
    # the raion layer (MDRAI2020), each needing its own "no data" mark: the country
    # rows go to a separate file (OUT_COUNTRY) so region ids stay unique per file.
    data = pd.concat([oe.with_gaps(nat, bv="MDADM2024"), oe.with_gaps(raion, bv="MDRAI2020")], ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
        labels[p] = ENGLISH.get(p, labels[p])
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    country = data["level"] == "NUTS0"
    oe.write(data[~country], OUT, SOURCE_ID, labels, fams)
    oe.write(data[country], OUT_COUNTRY, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
