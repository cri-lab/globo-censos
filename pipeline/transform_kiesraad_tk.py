"""House of Representatives election 2025 (Kiesraad EML) -> common long format, election mode (Q164).

Votes per list for the Netherlands (NUTS 0 "NL", from the national total) and every municipality in Europe (GISCO
LAU 2024, `NL_GM<code>`, from the electoral district counts). Share = votes / votes for lists. List names as
published (RegisteredName). Checked: the national total = all reporting units of the district counts (municipalities,
Caribbean public bodies and the postal votes from abroad, NBSB).

Output: data/processed/nederland_kiesraad_tk.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_kiesraad_tk.py
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

ZIP = schema.RAW_DIR / "nederland" / "kiesraad_tk" / "TK2025_deel1.zip"
SOURCE_ID = "nederland/kiesraad_tk"
OUT = schema.PROCESSED_DIR / "nederland_kiesraad_tk.csv"
COUNTRY = "NL"
YEAR = 2025
E = "{urn:oasis:names:tc:evs:schema:eml}"


def list_votes(el) -> dict[str, float]:
    """Votes per list (affiliation selections only, not the candidate selections) under one vote element."""
    out = {}
    for s in el.findall(f"{E}Selection"):
        a = s.find(f"{E}AffiliationIdentifier")
        if a is not None:
            out[a.find(f"{E}RegisteredName").text] = float(s.find(f"{E}ValidVotes").text)
    return out


def build():
    z = zipfile.ZipFile(ZIP)
    total = ET.fromstring(z.read("Totaaltelling_TK2025.eml.xml")).find(f".//{E}Contest/{E}TotalVotes")
    nat = list_votes(total)
    units: dict[str, dict[str, float]] = {}
    for name in z.namelist():
        if name.startswith("Kieskring tellingen/Telling_") and name.endswith(".eml.xml"):
            for ru in ET.fromstring(z.read(name)).iter(f"{E}ReportingUnitVotes"):
                code = ru.find(f"{E}ReportingUnitIdentifier").get("Id").split("::")[1]
                units[code] = list_votes(ru)
    summed = defaultdict(float)
    for v in units.values():
        for k, x in v.items():
            summed[k] += x
    if any(abs(summed[k] - nat[k]) > 0.5 for k in nat) or set(summed) - set(nat):
        raise ValueError("district counts do not add up to the national total")
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    cols = ["region_id", "level", "year", "category", "value", "share"]

    def rows(rid, level, v):
        t = sum(v.values())
        return [[rid, level, YEAR, k, x, x / t] for k, x in v.items() if x > 0]

    mun, outside = [], []
    for code, v in units.items():
        rid = f"NL_GM{code}"
        if rid in lau_ids:
            mun += rows(rid, "LAU", v)
        else:
            outside.append(code)
    missing = lau_ids - {r[0] for r in mun}
    if missing:
        raise ValueError(f"municipalities without a count: {sorted(missing)[:5]}")
    print("reporting units outside the map (Caribbean, abroad):", sorted(outside))
    data = pd.concat([oe.with_gaps(pd.DataFrame(rows(COUNTRY, "NUTS0", nat), columns=cols)),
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
