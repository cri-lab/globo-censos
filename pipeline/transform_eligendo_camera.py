"""Italian Chamber of Deputies election 2022 (Ministero dell'Interno, Eligendo) -> common long format (Q164).

- Italy (NUTS 0 "IT"): proportional list votes of the territory "Italia" (the ministry's national figure; Valle
  d'Aosta and the abroad constituency are separate, with other ballots).
- Comuni (GISCO LAU 2024 `IT_<ISTAT code>`): list votes, added up over the single-member colleges a city is split
  into; Valle d'Aosta's comuni with the votes per symbol of its single-member college, as published. Comuni are
  published by name: matched to ISTAT's list of comuni by name within the region of the constituency.
- Provinces (NUTS 3) are left to EU-NED, which has this election at NUTS 3 (two sources for one region, level and
  year are not allowed); every comune is still checked to lie in a NUTS 3 region.
- Comuni merged between the election and the LAU 2024 reference date (1 January 2024) are found in ISTAT's list of
  administrative changes (SITUAS, the copy downloaded for the ISTAT timeline) and their votes go to the LAU 2024
  comune they became: a plain sum, since each merger is a union of whole comuni (nothing is split).
Share = votes / sum of the votes shown. List names as published.

Output: data/processed/italia_eligendo_camera.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_eligendo_camera.py
"""
from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "italia" / "eligendo_camera"
SITUAS = schema.RAW_DIR / "italia" / "istat_rcs_timeline" / "situas_variazioni_comuni.json"
ELECTION_DATE, LAU_DATE = "2022-09-25", "2024-01-01"
# Renames are followed from the start of the election year: the ministry still publishes Calliano (renamed Calliano
# Monferrato on 12 August 2022) under its old name. A rename keeps the code, so the comune is the same.
RENAMES_FROM = "2022-01-01"
SOURCE_ID = "italia/eligendo_camera"
OUT = schema.PROCESSED_DIR / "italia_eligendo_camera.csv"
COUNTRY, YEAR = "IT", 2022


def read(z: zipfile.ZipFile, name: str) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(z.read(name)), sep=";", dtype=str, keep_default_na=False)


def istat_ids() -> dict[tuple[str, str], list[str]]:
    """{(normalised region, normalised name): [LAU ids]}, every Italian and other-language name of a comune."""
    ist = pd.read_csv(RAW / "Elenco-comuni-italiani.csv", sep=";", dtype=str, encoding="cp1252", keep_default_na=False)
    col = {k: next(c for c in ist.columns if c.startswith(k)) for k in
           ("Codice Comune formato alfanumerico", "Denominazione (Italiana e straniera)", "Denominazione in italiano",
            "Denominazione altra lingua", "Denominazione Regione")}
    out: dict[tuple[str, str], list[str]] = {}
    for r in ist.itertuples(index=False):
        rec = dict(zip(ist.columns, r))
        region = oe.norm(rec[col["Denominazione Regione"]].split("/")[0])
        rid = f"IT_{rec[col['Codice Comune formato alfanumerico']]}"
        for n in {rec[col["Denominazione (Italiana e straniera)"]], rec[col["Denominazione in italiano"]],
                  rec[col["Denominazione altra lingua"]], *rec[col["Denominazione (Italiana e straniera)"]].split("/")}:
            if n:
                ids = out.setdefault((region, oe.norm(n)), [])
                if rid not in ids:
                    ids.append(rid)
    return out


def merged_after_election(lau_ids: set[str]) -> dict[str, list[str]]:
    """{normalised name a comune had at the election: [LAU 2024 ids]}: comuni extinct by merger before the LAU 2024
    date (SITUAS "ES": the comune they became) and comuni renamed since RENAMES_FROM (SITUAS "CD": same code)."""
    js = json.loads(SITUAS.read_text(encoding="utf-8"))["body"]
    out: dict[str, list[str]] = {}
    for r in js:
        date = r["DATA_INIZIO_AMMINISTRATIVA"][:10]
        kind = r["DESC_COD_VARIAZIONE"][:2]
        if (kind == "ES" and ELECTION_DATE <= date < LAU_DATE) or (kind == "CD" and date >= RENAMES_FROM):
            rid = f"IT_{r['PRO_COM_T_REL']}"
            if rid in lau_ids and rid not in out.get(oe.norm(r["COMUNE"]), []):
                out.setdefault(oe.norm(r["COMUNE"]), []).append(rid)
    return out


def region_of(circ: str) -> str:
    return oe.norm(circ.rstrip(" 0123456789").split("/")[0])


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    with zipfile.ZipFile(RAW / "camera-20220925.zip") as z:
        it = read(z, "camera2022_Italia_LivComune.csv")
        va = read(z, "camera2022_VAosta_LivComune.csv")
    # One row per candidate x list: each list's votes once per comune and college
    it = it.drop_duplicates(["COLLUNINOM", "COMUNE", "DESCRLISTA"])
    it["votes"] = it["VOTILISTA"].astype(int)
    va["votes"] = va["TOTVOTI"].astype(int)
    ids = istat_ids()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_ids = set(lau.loc[lau["country"] == COUNTRY, "region_id"])

    # Fallback for comuni merged or renamed after LAU 2024 was drawn (not in ISTAT's current list under their 2022
    # name): the LAU 2024 comune of that name in the region (NUTS 2 of the comune).
    n2 = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    n2 = n2[(n2["level"] == "NUTS2") & n2["region_id"].str.startswith("IT")]
    n2_name = {r: oe.norm(n.split("/")[0]) for r, n in zip(n2["region_id"], n2["name"])}
    l2n = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    l3 = dict(zip(l2n["lau_id"], l2n["nuts3"]))
    by_name: dict[tuple[str, str], list[str]] = {}
    for rid, n in zip(lau.loc[lau["country"] == COUNTRY, "region_id"], lau.loc[lau["country"] == COUNTRY, "name"]):
        reg = n2_name.get(str(l3.get(rid, ""))[:4], "")
        for part in {n, *n.split("/")}:
            by_name.setdefault((reg, oe.norm(part)), []).append(rid)

    merged = merged_after_election(lau_ids)
    unmatched: set[str] = set()

    def lau_of(circ: str, name: str) -> str:
        key = (region_of(circ), oe.norm(name))
        hits = [h for h in ids.get(key, []) if h in lau_ids]
        if len(hits) != 1:
            hits = sorted(set(by_name.get(key, [])) | set(by_name.get((key[0], oe.norm(name.split("/")[0])), [])))
        if len(hits) != 1 and len(merged.get(oe.norm(name), [])) == 1:
            hits = merged[oe.norm(name)]
        if len(hits) != 1:
            unmatched.add(f"{name} ({circ}): {hits}")
            return ""
        return hits[0]

    it["lau"] = [lau_of(c, n) for c, n in zip(it["CIRC-REG"], it["COMUNE"])]
    va["lau"] = [lau_of("VALLE D'AOSTA", n) for n in va["COMUNE"]]
    if unmatched:
        raise ValueError(f"{len(unmatched)} comuni not matched: {sorted(unmatched)}")
    it = it.rename(columns={"DESCRLISTA": "category"})
    va = va.rename(columns={"CONTRASSEGNO": "category"})
    n3 = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    it["nuts3"] = it["lau"].map(dict(zip(n3["lau_id"], n3["nuts3"])))
    if it["nuts3"].isna().any():
        raise ValueError(f"comuni without NUTS 3: {it.loc[it['nuts3'].isna(), 'lau'].unique()[:5]}")
    it["country"] = COUNTRY

    def shares(df: pd.DataFrame, key: str, level: str) -> list[list]:
        g = df.groupby([key, "category"], as_index=False)["votes"].sum()
        g = g[g["votes"] > 0]
        tot = g.groupby(key)["votes"].transform("sum")
        return [[k, level, YEAR, c, float(v), v / t] for k, c, v, t in zip(g[key], g["category"], g["votes"], tot)]

    rows = shares(it, "country", "NUTS0")
    mun = shares(pd.concat([it[["lau", "category", "votes"]], va[["lau", "category", "votes"]]]), "lau", "LAU")
    cols = ["region_id", "level", "year", "category", "value", "share"]
    data = pd.concat([oe.with_gaps(pd.DataFrame(rows, columns=cols)),
                      oe.with_gaps(pd.DataFrame(mun, columns=cols), bv="LAU2024")], ignore_index=True)
    # EU-NED carries the same official list names of this election (its NUTS 3 figures): where the link by party
    # finds no family, the family EU-NED gives the same name is used, so provinces and comuni share their colours.
    euned_fams = json.loads((schema.PROCESSED_DIR / "europa_euned_national.families.json").read_text(
        encoding="utf-8")).get(COUNTRY, {})
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
        if fams[COUNTRY][p] == "Unaligned" and euned_fams.get(p, "Unaligned") != "Unaligned":
            fams[COUNTRY][p] = euned_fams[p]
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
