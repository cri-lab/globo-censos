"""Parliamentary election 2026 in Cyprus (Ministry of Interior, Elections Service) -> common long format, election mode
(Q164).

Valid ballots per party, alliance or independent candidate (names as the Ministry publishes them, Greek edition) for
the whole of Cyprus (NUTS 0 "CY") and for every municipality and community where votes are cast (the API's area id
is the official community code = GISCO LAU 2024 `CY_<code>`; the votes of the electoral districts that vote in an
area, the displaced voters of Kyrenia and Famagusta included, are added up). Share = ballots / valid ballots of the
area. The stations abroad (area codes 70xx: Belgium, United Kingdom, Greece) count only for the country. The election
service codes Stroumpi (Pafos) 6119, while the census and GISCO code it 6122 (checked by name). Every area must be a
community of the government-controlled area (listed in the 2021 census table 1891213E:
pipeline/transform_boundaries_cyprus_districts.py); the other communities stay "no data". The NUTS 3 region is the
whole country and stays with EU-NED (2021). The national figure must equal the sum of the areas.

Output: data/processed/cyprus_moi_parliament.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_moi_cy_parliament.py
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402
import transform_boundaries_cyprus_districts as districts  # noqa: E402

RAW = schema.RAW_DIR / "cyprus" / "moi_parliament"
SOURCE_ID = "cyprus/moi_parliament"
OUT = schema.PROCESSED_DIR / "cyprus_moi_parliament.csv"
COUNTRY, YEAR = "CY", 2026
ABROAD = "70"                 # area codes of the stations abroad
RECODE = {6119: 6122}         # election-service code -> official community code (the names must match)
# Independent candidates (a person's name on the ballot, surname first)
INDEPENDENTS = {"ΣΑΒΒΑ ΚΥΡΙΑΚΟΣ", "ΚΑΤΣΙΗ ΙΦΙΓΕΝΕΙΑ", "ΧΡΙΣΤΟΔΟΥΛΟΥ ΧΡΙΣΤΟΔΟΥΛΟΣ", "ΜΑΚΡΙΔΗΣ ΑΛΕΞΗΣ",
                "ΕΥΣΤΡΑΤΙΟΥ ΑΝΔΡΕΑΣ", "ΤΕΝΙΖΗΣ ΜΑΡΙΟΣ", "ΡΟΤΣΙΔΗΣ ΧΡΙΣΤΑΚΗΣ", "ΣΤΑΥΡΟΥ ΛΟΥΚΑΣ",
                "ΜΑΥΡΟΜΜΑΤΗΣ ΚΩΝΣΤΑΝΤΙΝΟΣ"}
# English names of the parties EU-NED does not have (new since 2021); the others take EU-NED's English name through
# the links in config/election_families.yaml.
ENGLISH = {
    "ΑΛΜΑ - ΠΟΛΙΤΕΣ ΓΙΑ ΤΗΝ ΚΥΠΡΟ": "ALMA – Citizens for Cyprus",
    "ΑΜΕΣΗ ΔΗΜΟΚΡΑΤΙΑ ΚΥΠΡΟΥ": "Direct Democracy Cyprus",
    "ΒΟΛΤ ΚΥΠΡΟΣ": "Volt Cyprus",
    "ΔΗΜΟΚΡΑΤΙΚΟ ΕΘΝΙΚΟ ΚΙΝΗΜΑ (ΔΕΚ)": "Democratic National Movement (DEK)",
    "ΣΗΚΟΥ ΠΑΝΩ": "Sikou Pano",
    "ΑΓΡΟΝΟΜΟΣ ΑΓΡΟΤΙΚΟ ΕΡΓΑΤΙΚΟ ΚΟΜΜΑ": "Agronomos Agricultural Labour Party",
    "ΔΗΜΟΚΡΑΤΙΚΗ ΑΛΛΑΓΗ": "Democratic Change",
    "ΤΟ ΠΡΑΣΙΝΟ ΚΟΜΜΑ ΤΗΣ ΚΥΠΡΟΥ": "The Green Party of Cyprus",
    "ΠΑΤΡΙΩΤΙΚΟ ΜΕΤΩΠΟ  <<ΛΑΚΕΔΑΙΜΟΝΙΟΙ>>": "Patriotic Front «Lakedaimonioi»",
    "ΑΚΡΟ - ΑΡΙΣΤΕΡΗ ΑΝΤΙΣΤΑΣΗ ΚΟΜΜΟΥΝΙΣΜΟΣ": "Far Left Resistance Communism",
    "ΛΑΪΚΟΣ ΑΓΩΝΑΣ ΕΛΕΥΘΕΡΙΑ": "Popular Struggle Freedom",
}


def plain(name: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", name.upper()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^Α-Ω]", "", s)


def results(answer: dict) -> tuple[int, list[tuple[str, int]]]:
    c = answer["CurrentResult"]
    rows = [(x["Candidate"]["Name"], int(x["BallotsCount"])) for x in c["CandidateResults"]]
    if sum(v for _, v in rows) != c["ValidBallots"]:
        raise ValueError(f"{c['Node']['Name']}: party ballots != valid ballots")
    return c["Node"]["Id"], rows


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    controlled = {f"CY_{code}" for d in districts.hierarchy().values() for code in d["communities"]}
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str).query("country == @COUNTRY")
    lau = dict(zip(cat["region_id"], cat["name"]))
    _, national = results(json.loads((RAW / "national.json").read_text(encoding="utf-8")))
    recs = []
    with open(RAW / "areas.jsonl", encoding="utf-8") as fh:
        for line in fh:
            answer = json.loads(line)
            node, rows = results(answer)
            if str(node).startswith(ABROAD):
                recs += [(None, name, v) for name, v in rows]
                continue
            rid = f"CY_{RECODE.get(node, node)}"
            if node in RECODE and plain(lau.get(rid, "")) != plain(answer["CurrentResult"]["Node"]["Name"]):
                raise ValueError(f"area {node}: {rid} is another community")
            if rid not in lau or rid not in controlled:
                raise ValueError(f"area {node}: not a LAU 2024 community of the government-controlled area")
            recs += [(rid, name, v) for name, v in rows]
    v = pd.DataFrame(recs, columns=["region_id", "category", "value"])
    nat = v.groupby("category")["value"].sum()
    if nat.to_dict() != {k: x for k, x in national if x} | {k: 0 for k, x in national if not x and k in nat}:
        raise ValueError("the areas do not add up to the national result")
    v = v[v["value"] > 0]

    def shares(df: pd.DataFrame, level: str) -> pd.DataFrame:
        g = df.groupby(["region_id", "category"], as_index=False)["value"].sum()
        g["share"] = g["value"] / g.groupby("region_id")["value"].transform("sum")
        return g.assign(level=level, year=YEAR, value=g["value"].astype(float))[
            ["region_id", "level", "year", "category", "value", "share"]]

    data = pd.concat([oe.with_gaps(shares(v.assign(region_id=COUNTRY), "NUTS0")),
                      oe.with_gaps(shares(v.dropna(subset=["region_id"]), "LAU"), bv="LAU2024")],
                     ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
        if p in INDEPENDENTS:
            fams[COUNTRY][p], labels[p] = "Independents", "Independent candidate"
        elif p in ENGLISH:
            labels[p] = ENGLISH[p]
        if labels[p] == p and re.search("[Ͱ-Ͽ]", p):
            raise ValueError(f"no English name for {p!r}")
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
