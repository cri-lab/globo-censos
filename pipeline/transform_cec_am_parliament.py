"""National Assembly election 2026 in Armenia (Central Electoral Commission) -> common long format, election mode (Q164).

Votes per party (full Armenian name as published in the polling-station table's header) for Armenia (country unit
"AM" of AMADM2024: the CEC's total, electronic votes included) and for Yerevan and the ten marzes (AMADM2023, matched
by name), read from the CEC's table of results by marz (PDF). The figures are checked against the polling-station
table: its 2,005 stations plus the electronic votes add up to the PDF's total for every party. The electronic votes
(diplomatic staff and others voting online) have no marz and count only in the national figure. Share = votes / the
sum of the party votes of the area (the PDF's last column, the size of the discrepancies, is not a party).

Output: data/processed/armenia_cec_parliament2026.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_cec_am_parliament.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import pypdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "armenia" / "cec_parliament2026"
SOURCE_ID = "armenia/cec_parliament2026"
OUT = schema.PROCESSED_DIR / "armenia_cec_parliament2026.csv"
COUNTRY, YEAR = "AM", 2026
FIRST_PARTY, N_PARTIES = 15, 18          # party columns of the polling-station table (0-based), before "discrepancies"
EVOTE = "էլ․քվեարկություն"
# English names (Armenia is not in EU-NED, ParlGov or CHES).
ENGLISH = {
    "ՌԵՖՈՐՄԻՍՏՆԵՐԻ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "Party of Reformists",
    "«ԲՈԼՈՐԻՆ ԴԵՄ ԵՄ» ԺՈՂՈՎՐԴԱՎԱՐԱԿԱՆ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "\"I Am Against All\" Democratic Party",
    "ՈՒԺԵՂ ՀԱՅԱՍՏԱՆ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆՆԵՐԻ ԴԱՇԻՆՔ": "Strong Armenia Alliance",
    "ՀԱՅԱՍՏԱՆԻ ՇՆՈՐՀԱՊԵՏԱԿԱՆ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "Meritocratic Party of Armenia",
    "«ՆՈՐ ՈՒԺ» ՌԵՖՈՐՄԻՍՏԱԿԱՆ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "\"New Force\" Reformist Party",
    "«ՄԻԱՍՆՈՒԹՅԱՆ ԹԵՎԵՐ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "\"Wings of Unity\" Party",
    "«ԲԱՐԳԱՎԱՃ ՀԱՅԱՍՏԱՆ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "Prosperous Armenia",
    "«ԱԶԳԱՅԻՆ-ԺՈՂՈՎՐԴԱՎԱՐԱԿԱՆ ԲԵՎԵՌ» ՀԱՄԱՀԱՅԿԱԿԱՆ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "\"National Democratic Pole\" All-Armenian Party",
    "«ՔՈՉԱՐԻ ԱԶԳԱՅԻՆ ՎԵՐԱԾՆՈՒՆԴ ԵՎ ԱԶԳԻ ԶԱՐԹՈՆՔ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ":
        "\"Kochari National Revival and Awakening of the Nation\" Party",
    "«ՀԱՅ ԱԶԳԱՅԻՆ ԿՈՆԳՐԵՍ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "Armenian National Congress",
    "«ՀԱՆՐԱՊԵՏՈՒԹՅՈՒՆ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "Republic Party",
    "ՔՐԻՍՏՈՆԵԱ-ԺՈՂՈՎՐԴԱՎԱՐԱԿԱՆ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "Christian-Democratic Party",
    "«ԺՈՂՈՎՐԴԱՎԱՐԱԿԱՆ ՀԱՄԱԽՄԲՈՒՄ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "\"Democratic Consolidation\" Party",
    "ԴԵՄՈԿՐԱՏԻԱ ՕՐԵՆՔ ԿԱՐԳԱՊԱՀՈՒԹՅՈՒՆ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "Democracy, Law, Order Party",
    "«ՔԱՂԱՔԱՑԻԱԿԱՆ ՊԱՅՄԱՆԱԳԻՐ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "Civil Contract",
    "«ՀԱՅԱՍՏԱՆ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆՆԵՐԻ ԴԱՇԻՆՔ": "Armenia Alliance",
    "«ՀԱՆՈՒՆ ՀԱՆՐԱՊԵՏՈՒԹՅԱՆ» ԺՈՂՈՎՐԴԱՎԱՐՈՒԹՅԱՆ ՊԱՇՏՊԱՆՆԵՐԻ ԴԱՇԻՆՔ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ":
        "\"For the Republic\" Alliance of Defenders of Democracy Party",
    "«ԼՈՒՍԱՎՈՐ ՀԱՅԱՍՏԱՆ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ": "Bright Armenia",
}


def plain(name: str) -> str:
    return re.sub(r"\W", "", name).casefold()


def stations() -> tuple[list[str], list[int]]:
    """(party names, national votes per party = polling stations + electronic votes) from the XLSX."""
    rows = list(openpyxl.load_workbook(RAW / "resultsByStations.xlsx", read_only=True).worksheets[0]
                .iter_rows(values_only=True))
    header = [h.strip() for h in rows[4][FIRST_PARTY:FIRST_PARTY + N_PARTIES]]
    if rows[4][FIRST_PARTY + N_PARTIES].strip() != "Անճշտությունների չափը":
        raise ValueError("unexpected polling-station table layout")
    data = [r for r in rows[5:] if isinstance(r[0], int) or r[1] == EVOTE]
    if sum(r[1] == EVOTE for r in data) != 1:
        raise ValueError("electronic-vote row not found")
    tot = [sum(int(r[FIRST_PARTY + i] or 0) for r in data) for i in range(N_PARTIES)]
    return header, tot


def marzes() -> list[tuple[str, list[int]]]:
    """(area name, votes per party) per row of the PDF: the 11 marzes, the electronic votes and the total."""
    pages = [p.extract_text() for p in pypdf.PdfReader(RAW / "resultsByMarzes.pdf").pages]
    first = re.sub(r"Էլ․\s*\n\s*քվ", "Էլ․ քվ", pages[0])
    names, parts = [], []
    for line in first.splitlines():
        m = re.match(r"^(\D+?)\s+(\d+(?:\s+[\d.]+)+)$", line.strip())
        if m:
            names.append(m.group(1).strip())
            nums = m.group(2).split()
            parts.append([int(x) for x in nums[3:] if "." not in x])     # skip electors, participants, invalid
    for page in pages[1:]:
        rows = [l.split() for l in page.splitlines() if re.fullmatch(r"\d+(?:\s+[\d.]+)+", l.strip())]
        if len(rows) != len(names):
            raise ValueError("PDF pages do not have the same rows")
        for acc, row in zip(parts, rows):
            acc += [int(x) for x in row if "." not in x]
    if len(names) != 13 or {len(p) for p in parts} != {N_PARTIES + 1}:
        raise ValueError(f"unexpected PDF table: {len(names)} rows, {sorted({len(p) for p in parts})} columns")
    return [(n, p[:N_PARTIES]) for n, p in zip(names, parts)]


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    parties, national = stations()
    table = marzes()
    total = table[-1][1]
    if total != national:
        raise ValueError("the polling-station table does not add up to the PDF's total")
    if [sum(col) for col in zip(*(v for _, v in table[:-1]))] != total:
        raise ValueError("the marzes and electronic votes do not add up to the total")
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "AMADM2023.regions.csv", dtype=str)
    by_name = {plain(n): r for n, r in zip(cat["name"], cat["region_id"])}
    recs = []
    for name, votes in table[:11]:
        rid = by_name.get(plain(name))
        if rid is None:
            raise ValueError(f"marz {name!r} not in AMADM2023")
        recs += [(rid, "marz", p, v) for p, v in zip(parties, votes)]
    if {r[0] for r in recs} != set(cat["region_id"]):
        raise ValueError("marzes without results")
    recs += [(COUNTRY, "NUTS0", p, v) for p, v in zip(parties, total)]
    df = pd.DataFrame(recs, columns=["region_id", "level", "category", "value"])
    df = df[df["value"] > 0].assign(year=YEAR, value=lambda d: d["value"].astype(float))
    df["share"] = df["value"] / df.groupby("region_id")["value"].transform("sum")
    data = pd.concat([oe.with_gaps(df[df["level"] == "NUTS0"], bv="AMADM2024"),
                      oe.with_gaps(df[df["level"] == "marz"], bv="AMADM2023")], ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
        labels[p] = ENGLISH[p]
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
