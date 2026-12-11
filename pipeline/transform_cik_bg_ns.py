"""National Assembly election 2026 (Central Election Commission of Bulgaria, CIK) -> common long format, election mode
(Q164).

Valid votes per party, coalition or initiative committee (names as the CIK or the constituency commission registered
them; an initiative committee "ИК ..." is an independent candidate, shown as such) of every polling-station
protocol, added up for Bulgaria (NUTS 0 "BG", the stations abroad included) and for every municipality (GISCO LAU
2024 `BG_<province code><municipality code>`). Share = votes / valid votes of the area (the sum of the party votes).

The municipality of a station: its 9-digit code is constituency (2) + municipality (2) + district (2) + station (3).
The constituency's name (in `sections`) gives its province (NUTS 3 2024 by name; Plovdiv city and Plovdiv province are
both Plovdiv; the three Sofia constituencies are Sofia city; "Sofia province" is Sofia), and the LAU 2024 units of
that province share one 3-letter code, so the municipality is that code + the 2-digit municipality number. Every
station must land in a LAU 2024 municipality, and every municipality must get stations. Provinces (NUTS 3) stay with
EU-NED (2024): this source adds the newer country figure and the municipalities.

Output: data/processed/balgariya_cik_ns.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_cik_bg_ns.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "balgariya" / "cik_ns"
SOURCE_ID = "balgariya/cik_ns"
OUT = schema.PROCESSED_DIR / "balgariya_cik_ns.csv"
COUNTRY, YEAR, DATE = "BG", 2026, "19.04.2026"
ABROAD = "32"

# English names of the parties EU-NED does not have (new in 2026 or too small in 2024); the others take EU-NED's
# English name through the links in config/election_families.yaml.
ENGLISH = {
    "ПРЯКА ДЕМОКРАЦИЯ": "Direct Democracy",
    "ПП НАРОДНА ПАРТИЯ ИСТИНАТА И САМО ИСТИНАТА": "People's Party Truth and Only the Truth",
    "МОЯ БЪЛГАРИЯ": "My Bulgaria",
    "Движение на непартийните кандидати": "Movement of Non-Party Candidates",
    "АНТИКОРУПЦИОНЕН БЛОК": "Anti-Corruption Bloc",
    "НД НЕПОКОРНА БЪЛГАРИЯ": "ND Unbowed Bulgaria",
    "КП ТРЕТИ МАРТ": "Third of March coalition",
    "ПП НАЦИЯ": "Nation",
    "БЪЛГАРИЯ МОЖЕ": "Bulgaria Can",
    "СИЯНИЕ": "Siyanie",
    "ПРОГРЕСИВНА БЪЛГАРИЯ": "Progressive Bulgaria",
    "Съпротива": "Resistance",
    "Партия на ЗЕЛЕНИТЕ": "Party of the Greens",
    "ПП ГЛАС НАРОДЕН": "Voice of the People",
}


def read(name: str) -> list[list[str]]:
    with open(RAW / f"{name}_{DATE}.txt", encoding="utf-8") as fh:
        return [line.rstrip("\r\n").split(";") for line in fh if line.strip()]


def province_of(constituency: str, nuts3: dict[str, str]) -> str:
    """NUTS 3 2024 id of a constituency name such as '16. ПЛОВДИВ град' or '23. СОФИЯ 23 МИР'."""
    t = re.sub(r"^\d+\.\s*", "", constituency).strip()
    t = re.sub(r"\s+(град|област)$", "", t, flags=re.I)
    if re.fullmatch(r"СОФИЯ \d+ МИР", t):
        return nuts3["софия (столица)"]
    return nuts3[t.lower()]


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    parties = {n: name for n, name in read("cik_parties")}
    # Initiative committees registered in one constituency only (numbers after the national list): independents
    local = {(f"{int(r[0]):02d}", r[2]): r[3] for r in read("local_parties") if r[2] not in parties}
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    cat = cat[(cat["level"] == "NUTS3") & cat["region_id"].str.startswith(COUNTRY)]
    nuts3 = {n.lower(): r for n, r in zip(cat["name"], cat["region_id"])}
    l2n = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    l2n = l2n[l2n["lau_id"].str.startswith(f"{COUNTRY}_")]
    prefix = l2n.groupby("nuts3")["lau_id"].agg(lambda s: {i[3:6] for i in s})
    if (prefix.str.len() != 1).any():
        raise ValueError("a province with several LAU codes")
    prefix = prefix.str.join("")
    lau_ids = set(l2n["lau_id"])

    station_lau: dict[str, str] = {}
    for r in read("sections"):
        code = r[0]
        if code[:2] == ABROAD:
            continue
        rid = f"{COUNTRY}_{prefix[province_of(r[2], nuts3)]}{code[2:4]}"
        if rid not in lau_ids:
            raise ValueError(f"station {code}: {rid} not in LAU 2024")
        station_lau[code] = rid
    if set(station_lau.values()) != lau_ids:
        raise ValueError(f"municipalities without stations: {sorted(lau_ids - set(station_lau.values()))[:5]}")

    recs = []
    for r in read("votes"):
        code, rest = r[1], r[3:]
        for i in range(0, len(rest) - 3, 4):
            n, total = rest[i], int(rest[i + 1])
            if int(rest[i + 2]) + int(rest[i + 3]) != total:
                raise ValueError(f"station {code}, party {n}: paper + machine != total")
            if total:
                recs.append((code, parties.get(n) or local[(code[:2], n)], total))
    v = pd.DataFrame(recs, columns=["station", "category", "votes"])
    if v["station"].str[:2].ne(ABROAD).any() and not set(v.loc[v["station"].str[:2] != ABROAD, "station"]) <= set(station_lau):
        raise ValueError("votes of a station that is not in the list of stations")
    v["country"] = COUNTRY
    v["lau"] = v["station"].map(station_lau)

    def shares(df: pd.DataFrame, key: str, level: str) -> list[list]:
        g = df.dropna(subset=[key]).groupby([key, "category"], as_index=False)["votes"].sum()
        tot = g.groupby(key)["votes"].transform("sum")
        return [[k, level, YEAR, c, float(x), x / t] for k, c, x, t in zip(g[key], g["category"], g["votes"], tot)]

    cols = ["region_id", "level", "year", "category", "value", "share"]
    data = pd.concat([oe.with_gaps(pd.DataFrame(shares(v, "country", "NUTS0"), columns=cols)),
                      oe.with_gaps(pd.DataFrame(shares(v, "lau", "LAU"), columns=cols), bv="LAU2024")],
                     ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
        if p in ENGLISH:
            labels[p] = ENGLISH[p]
        elif p.startswith("ИК "):          # initiative committee of an independent candidate
            fams[COUNTRY][p], labels[p] = "Independents", "Independent candidate"
        if labels[p] == p and re.search("[Ѐ-ӿ]", p):
            raise ValueError(f"no English name for {p!r}")
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
