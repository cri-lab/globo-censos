"""French legislative election 2024, first round (Ministère de l'Intérieur) -> common long format, election mode.

Votes per political nuance of the ministry (the label it gives every candidate: RN, ENS, UG, LR...; the votes of
the candidates of one nuance in a place are added up) for France (NUTS 0 "FR": every commune, the overseas
collectivities and French people abroad) and its communes (GISCO LAU
2024 `FR_<INSEE code>`). Share = votes / sum of the candidate votes ("exprimés"; four communes differ by 1-2 votes
as published). Nuance codes as published.

Output: data/processed/france_interieur_legislatives.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_interieur_legislatives.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "france" / "interieur_legislatives" / "resultats-definitifs-par-communes.csv"
MVT = RAW.with_name("v_mvt_commune_2024.csv")
SOURCE_ID = "france/interieur_legislatives"
OUT = schema.PROCESSED_DIR / "france_interieur_legislatives.csv"
COUNTRY, YEAR = "FR", 2024
# Outside NUTS: overseas collectivities (Saint-Pierre-et-Miquelon, Wallis-et-Futuna, French Polynesia, New
# Caledonia, Saint-Martin/Saint-Barthélemy) and French people abroad: national total only
NO_NUTS = {"975", "986", "987", "988", "ZX", "ZZ"}


def long() -> pd.DataFrame:
    d = pd.read_csv(RAW, sep=";", dtype=str, keep_default_na=False)
    n = max(int(c.rsplit(" ", 1)[1]) for c in d.columns if c.startswith("Voix "))
    parts = []
    for i in range(1, n + 1):
        p = d[["Code département", "Libellé département", "Code commune", "Libellé commune", f"Nuance candidat {i}",
               f"Voix {i}"]]
        p = p[p[f"Voix {i}"] != ""]
        p.columns = ["dep", "dep_name", "commune", "commune_name", "nuance", "votes"]
        parts.append(p)
    e = pd.concat(parts, ignore_index=True)
    e["votes"] = e["votes"].astype(int)
    # Check: candidate votes add up to the votes cast for candidates ("exprimés"), row by row of the source. The
    # published file differs by 1-2 votes in four communes (Bardenac, La Haye-Malherbe, Usclas-du-Bosc, Paris):
    # tolerated and listed; shares are taken over the candidate votes, which are the categories shown.
    cand = d[[f"Voix {i}" for i in range(1, n + 1)]].replace("", "0").astype(int).sum(axis=1)
    diff = cand - d["Exprimés"].astype(int)
    if diff.abs().max() > 2:
        raise ValueError(f"candidate votes differ from exprimés by up to {diff.abs().max()}")
    for i in diff[diff != 0].index:
        print(f"note: {d.at[i, 'Libellé commune']}: candidate votes differ from exprimés by {diff[i]:+d} (as published)")
    return e


def current_commune(code: str, lau_ids: set[str], names: dict[str, list[str]], label: str) -> str | None:
    """LAU 2024 id of an election row listed under an old commune code (part of a commune that votes in another
    département's constituency): follow INSEE's changes of communes (merger, département change) from the code
    until a LAU 2024 commune; else the only LAU commune with the row's name; else None."""
    mvt = pd.read_csv(MVT, dtype=str, keep_default_na=False)
    mvt = mvt[(mvt["TYPECOM_AP"] == "COM") & (mvt["COM_AV"] != mvt["COM_AP"])]
    nxt = mvt.sort_values("DATE_EFF").groupby("COM_AV")["COM_AP"].last().to_dict()
    seen = set()
    while code in nxt and code not in seen:
        seen.add(code)
        code = nxt[code]
        if f"FR_{code}" in lau_ids:
            return f"FR_{code}"
    hits = names.get(oe.norm(label), [])
    return hits[0] if len(hits) == 1 else None


def shares(e: pd.DataFrame, key: str, level: str) -> list[list]:
    g = e.groupby([key, "nuance"], as_index=False)["votes"].sum()
    tot = g.groupby(key)["votes"].transform("sum")
    g = g[g["votes"] > 0]
    return [[k, level, YEAR, n, float(v), v / t] for k, n, v, t in zip(g[key], g["nuance"], g["votes"], tot[g.index])]


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    e = long()
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    c3 = cat[(cat["level"] == "NUTS3") & cat["region_id"].str.startswith("FR")]
    nuts3 = {oe.norm(n): r for n, r in zip(c3["name"], c3["region_id"])}
    names = e.loc[~e["dep"].isin(NO_NUTS), "dep_name"].drop_duplicates()
    missing = [n for n in names if oe.norm(n) not in nuts3]
    if missing:
        raise ValueError(f"départements not in NUTS 2024: {missing}")
    e["nuts3"] = e["dep_name"].map(lambda n: nuts3.get(oe.norm(n)))
    e.loc[e["dep"].isin(NO_NUTS), "nuts3"] = None
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])
    e["lau"] = "FR_" + e["commune"].str.zfill(5)
    m = e[~e["dep"].isin(NO_NUTS)].copy()
    names: dict[str, list[str]] = {}
    for rid, n in zip(lau.loc[lau["country"] == COUNTRY, "region_id"], lau.loc[lau["country"] == COUNTRY, "name"]):
        names.setdefault(oe.norm(n), []).append(rid)
    labels_of = dict(zip("FR_" + e["commune"].str.zfill(5), e["commune_name"]))
    for old in sorted(set(m["lau"]) - lau_ids):
        new = current_commune(old[3:], lau_ids, names, labels_of[old])
        print(f"note: election row {old} {labels_of[old]} -> {new or 'left out of the commune level'}")
        if new:
            m.loc[m["lau"] == old, "lau"] = new
    e["country"] = COUNTRY
    # Départements (NUTS 3) are left to EU-NED, which has this election at NUTS 3 from the same official figures
    # (two sources for one region, level and year are not allowed); the names are still checked above.
    rows = shares(e, "country", "NUTS0")
    mun = shares(m[m["lau"].isin(lau_ids)], "lau", "LAU")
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
