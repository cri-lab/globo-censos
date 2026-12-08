"""Belgium, Statbel "Population per nationality and gender, per municipality since 1992"
(download_statbel_popstranger.py) -> common format: nationality by country, 1 January 2026 (current figure) and
1 January 2000-2025 (timeline).

Reads   data/raw/belgique/statbel_popstranger/popstranger-1992-nl.xlsx (one sheet per year; Dutch names used),
        popstranger-1992-fr.xlsx (French edition, only to match English labels) and
        Statisticaldistricts_from01012023.xlsx and Statisticaldistricts_from01012025.xlsx (2025 mergers)
Writes  data/processed/belgique_statbel_popstranger.parquet           (year 2026)
        data/processed/belgique_statbel_popstranger_timeline.parquet  (years 2000-2025)
        and a .labels_en.json sidecar for each

Variable `citizenship_country` (layer culture), whole population of the National Register on 1 January, rows "TOTAAL"
(both sexes). Categories: every nationality column as published (België, the individual countries, the "Andere
landen van ..." groups, "Ex-..." states, "Andere (Ontbrekend - Staatsloze)"), not the continent subtotals
("TOTAAL EUROPA", ...). Every row is checked: the categories add up exactly to its TOTAAL.

Levels (rows of each sheet: Belgium, regions, the German-speaking Community, provinces, arrondissements and the
municipalities of that year):
  NUTS0  "België".
  NUTS2  the ten provinces and the Brussels-Capital Region. A municipality belongs to the arrondissement of its first
         two code digits; each arrondissement is checked to equal the sum of its municipalities, and each province (or
         Brussels) to equal the sum of its arrondissements; the NUTS 2 unit of a province is the one of all its
         municipalities in the LAU 2024 - NUTS 2024 correspondence (checked to be unique).
  LAU    a municipality whose code is a LAU 2024 municipality and whose territory is that of LAU 2024:
         - before 2019: codes that exist in LAU 2024 (the 2019 mergers and the 2019 renumbering in Hainaut created new
           codes, so their earlier parts have no LAU 2024 polygon and stay 'no data'; nothing is summed);
         - 2019-2024: the LAU 2024 municipalities themselves;
         - 2025 and later: only the LAU 2024 municipalities that cover the same sector roots (first five digits of
           the sector code) with the same code in Statbel's sector lists of 1 January 2023 and 1 January 2025. This drops the merged ones (new codes) and Antwerp (11002), which kept its code
           when it absorbed Borsbeek (11007).
The regions and the German-speaking Community are not used (no matching geometry level). Every other region of the
levels used gets 'no data' for every year.

English labels (sidecar): the reviewed English name ("status: ok") that config/categories.yaml already gives the same
published name in other sources (the one most of them use), first for the Dutch name, then for the French name of the
same column; the few names with no such match take the obvious translation listed in OBVIOUS.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import openpyxl
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "belgique/statbel_popstranger"
TIMELINE_ID = SOURCE_ID + "_timeline"
RAW = schema.RAW_DIR / "belgique" / "statbel_popstranger"
NL, FR = RAW / "popstranger-1992-nl.xlsx", RAW / "popstranger-1992-fr.xlsx"
SECTORS = RAW / "Statisticaldistricts_from01012025.xlsx"
SECTORS_2023 = RAW / "Statisticaldistricts_from01012023.xlsx"
NAME = "belgique_statbel_popstranger"
CURRENT_YEAR = 2026
TIMELINE_YEARS = range(2000, 2026)
LAYER, VARIABLE = "culture", "citizenship_country"
COUNTRY, BRUSSELS_ARR, BRUSSELS = "01000", "21", "04000"
SKIP = {"02000", "03000", "03001"}      # regions and the German-speaking Community: no geometry level
NOT_CATEGORY = {"NIS-Code", "Woonplaats", "TOTAAL"}


def have_raw() -> bool:
    return NL.is_file() and FR.is_file() and SECTORS.is_file() and SECTORS_2023.is_file()


def province_of(code: str) -> str:
    """Province (or Brussels) row code of a municipality / arrondissement code (Belgian NIS structure; every
    assignment is checked against the published province totals)."""
    arr = code[:2]
    if arr == BRUSSELS_ARR:
        return BRUSSELS
    if arr in ("23", "24"):
        return "20001"
    if arr == "25":
        return "20002"
    return arr[0] + "0000"


def read_sheet(wb, year: int) -> tuple[pd.DataFrame, list[str]]:
    """TOTAAL rows of one year: code, name and one column per nationality category (continent totals dropped)."""
    rows = list(wb[str(year)].iter_rows(values_only=True))
    hi = next(i for i, r in enumerate(rows) if r[0] == "NIS-Code")
    header = rows[hi]
    if header[3] != "TOTAAL":
        raise ValueError(f"{year}: unexpected header {header[:5]}")
    cols = [(c, str(h).strip()) for c, h in enumerate(header)
            if h is not None and str(h).strip() not in NOT_CATEGORY and not str(h).startswith("TOTAAL ")]
    cats = [h for _, h in cols]
    if len(set(cats)) != len(cats):
        raise ValueError(f"{year}: duplicate category names")
    data = []
    for r in rows[hi + 1:]:
        if r[0] is None or r[2] != "TOTAAL":
            continue
        data.append([str(r[0]).strip().zfill(5), str(r[1]).strip(), float(r[3]), *[float(r[c] or 0) for c, _ in cols]])
    df = pd.DataFrame(data, columns=["code", "name", "total", *cats])
    df = df[~df["code"].isin(SKIP)]     # not used; the German-speaking Community row of 2016 does not add up
    bad = df[df[cats].sum(axis=1) != df["total"]]
    if len(bad):
        raise ValueError(f"{year}: categories do not add up to TOTAAL for {bad['code'].tolist()[:5]}")
    return df, cats


def sector_codes(path: Path, col: str) -> dict[str, str]:
    """{statistical sector code: municipality code} of one Statbel sector list."""
    rows = list(openpyxl.load_workbook(path, read_only=True).worksheets[0].iter_rows(values_only=True))
    head = [str(h).strip() for h in rows[0]]
    i_mun = head.index(col)
    i_sec = next(i for i, h in enumerate(head) if h in ("CS01012025", "StatistischeSector_code_Secteurstatistique"))
    return {str(r[i_sec]).strip(): str(r[i_mun]).strip().zfill(5) for r in rows[1:] if r[i_sec] and r[i_mun]}


def unchanged_2025(be_lau: set[str]) -> set[str]:
    """LAU 2024 codes whose territory is the same on 1 January 2025. Statbel redrew some sectors in 2025, so the two
    sector lists (1 January 2023 and 2025) are joined on the root of the sector code, its first five digits (the
    municipality the sector was created in, which never splits). A code is unchanged when the roots it covers in 2023
    are exactly the roots its 2025 code covers, and that 2025 code is the same code."""
    old, new = sector_codes(SECTORS_2023, "C_NIS5"), sector_codes(SECTORS, "CNIS5_2025")
    roots23: dict[str, set[str]] = {}
    roots25: dict[str, set[str]] = {}
    for sec, code in old.items():
        roots23.setdefault(code, set()).add(sec[:5])
    for sec, code in new.items():
        roots25.setdefault(code, set()).add(sec[:5])
    if set().union(*roots23.values()) != set().union(*roots25.values()):
        raise ValueError("the two sector lists cover different sector roots")
    return {c for c in be_lau if c[3:] in roots23 and roots23[c[3:]] == roots25.get(c[3:])}


def units_of(df: pd.DataFrame, cats: list[str], year: int, lau_ok: set[str], lau_n2) -> list[tuple]:
    """(region id, level, boundary version, row) for one year, with the arrondissement/province checks."""
    by_code = df.set_index("code")
    values = ["total", *cats]
    out = []
    communes = df[~df["code"].str.endswith("000") & ~df["code"].isin(SKIP)]
    arrs = df[df["code"].str.endswith("000") & ~df["code"].isin([COUNTRY, BRUSSELS, *SKIP])
              & ~df["code"].str.endswith("0000") & ~df["code"].isin(["20001", "20002"])]
    for arr in arrs["code"]:
        members = communes[communes["code"].str[:2] == arr[:2]]
        if (members[values].sum() != by_code.loc[arr, values]).any():
            raise ValueError(f"{year}: arrondissement {arr} differs from the sum of its municipalities")
    provinces: dict[str, list[str]] = {}
    for arr in arrs["code"]:
        provinces.setdefault(province_of(arr), []).append(arr)
    if len(provinces) != 11:
        raise ValueError(f"{year}: {len(provinces)} provinces (with Brussels)")
    total = 0
    for prov, members in provinces.items():
        s = by_code.loc[members, values].sum()
        if (s != by_code.loc[prov, values]).any():
            raise ValueError(f"{year}: province {prov} differs from the sum of its arrondissements")
        mine = {f"BE_{c}" for c in communes["code"] if province_of(c) == prov} & set(lau_n2.index)
        n2 = {lau_n2[c][:4] for c in mine}
        if len(n2) != 1:
            raise ValueError(f"{year}: province {prov} on NUTS 2 units {n2}")
        out.append((n2.pop(), "NUTS2", "NUTS2024", by_code.loc[prov]))
        total = total + s
    if (total != by_code.loc[COUNTRY, values]).any():
        raise ValueError(f"{year}: the provinces and Brussels do not add up to Belgium")
    out.append(("BE", "NUTS0", "NUTS2024", by_code.loc[COUNTRY]))
    for _, r in communes.iterrows():
        rid = f"BE_{r['code']}"
        if rid in lau_ok:
            out.append((rid, "LAU", "LAU2024", r))
    return out


# Published names that no other source has with a reviewed English name: obvious translations (CLAUDE.md: only
# non-obvious or sensitive names go to QUESTIONS.md).
OBVIOUS = {
    "Andere (Ontbrekend - Staatsloze)": "Other (missing - stateless)",
    "Andere landen van Oceanië": "Other countries of Oceania",
    "Congo-Kinshasha (Demo. Republiek)": "Congo-Kinshasha (Democratic Republic)",
    "Ex-Tsjecho-Slovakije": "Former Czechoslovakia",
    "Ex-Unie d. Socialist. Sovjetrep.": "Former Union of Soviet Socialist Republics",
    "Noord-Macedonië": "North Macedonia",
    "Serbie-Monténégro ( et ex-Yougoslavie)": "Serbia and Montenegro (and former Yugoslavia)",
    "Servië-Montenegro (en ex-Joegoslavië)": "Serbia and Montenegro (and former Yugoslavia)",
    "Tsjechië": "Czechia",
    "Wit-Rusland": "Belarus",
    "Zuid-Korea": "South Korea",
}


def english_labels(nl_names: list[str], fr_of: dict[str, str]) -> dict[str, str]:
    cfg = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8")) or {}
    known: dict[str, Counter] = {}
    for sid, variables in cfg.items():
        if str(sid).startswith(SOURCE_ID):
            continue
        for entries in (variables or {}).values():
            for e in entries or []:
                if e.get("status") == "ok" and e.get("en"):
                    known.setdefault(str(e["original"]), Counter())[str(e["en"])] += 1
    out = {n: OBVIOUS[n] for n in nl_names if n in OBVIOUS}
    for n in (n for n in nl_names if n not in OBVIOUS):
        for cand in (n, fr_of.get(n)):
            if cand and cand in known:       # the English name most sources give it (ties: alphabetical)
                out[n] = sorted(known[cand].items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
                break
    return out


def build(years, lau_all: set[str], lau_n2, unchanged: set[str], wb, regions: pd.DataFrame, sid: str):
    rows, names = [], set()
    for year in years:
        df, cats = read_sheet(wb, year)
        names |= set(cats)
        lau_ok = {c for c in lau_all if c[3:] in set(df["code"])}
        if year >= 2025:
            lau_ok &= unchanged
        units = units_of(df, cats, year, lau_ok, lau_n2)
        for rid, level, bv, r in units:
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                          category=c, value=r[c], share=r[c] / r["total"], source_id=sid)
                     for c in cats if r[c] > 0]
        have = {u[0] for u in units}
        rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=sid)
                 for bv, lvl, rid in zip(regions["boundary_version"], regions["level"], regions["region_id"])
                 if rid not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), names


def transform():
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_n3 = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str).set_index("lau_id")["nuts3"]
    be_lau = set(lau.loc[lau["region_id"].str.startswith("BE_"), "region_id"])
    lau_n2 = lau_n3[lau_n3.index.isin(be_lau)]
    regions = pd.concat([nuts[nuts["level"].isin(["NUTS0", "NUTS2"])], lau])
    unchanged = unchanged_2025(be_lau)
    wb = openpyxl.load_workbook(NL, read_only=True)
    current, n1 = build([CURRENT_YEAR], be_lau, lau_n2, unchanged, wb, regions, SOURCE_ID)
    timeline, n2 = build(TIMELINE_YEARS, be_lau, lau_n2, unchanged, wb, regions, TIMELINE_ID)
    # French name of each Dutch column (same position in the same sheet), for the English labels
    wbf = openpyxl.load_workbook(FR, read_only=True)
    fr_of: dict[str, str] = {}
    for year in [CURRENT_YEAR, *TIMELINE_YEARS]:
        hn = next(r for r in wb[str(year)].iter_rows(values_only=True) if r[0] == "NIS-Code")
        hf = next(r for r in wbf[str(year)].iter_rows(values_only=True) if r[0] in ("CODE INS", "Code INS", "NIS-Code"))
        hn, hf = [x for x in hn if x is not None], [x for x in hf if x is not None]
        if len(hn) != len(hf):
            raise ValueError(f"{year}: the two editions have different columns")
        fr_of.update({str(a).strip(): str(b).strip() for a, b in zip(hn, hf)})
    labels = english_labels(sorted(n1 | n2), fr_of)
    return current, timeline, {VARIABLE: labels}, sorted((n1 | n2) - set(labels)), unchanged, be_lau


def main() -> int:
    current, timeline, labels, unlabelled, unchanged, be_lau = transform()
    for df, name in ((current, NAME), (timeline, NAME + "_timeline")):
        df.to_parquet(schema.PROCESSED_DIR / f"{name}.parquet", index=False)
        (schema.PROCESSED_DIR / f"{name}.labels_en.json").write_text(
            json.dumps(labels, ensure_ascii=False, indent=1), encoding="utf-8")
        data = df[df["category"] != schema.NO_DATA_CATEGORY]
        print(name, len(df), "rows;", data.groupby(["year", "level"])["region_id"].nunique().unstack().tail(3))
    print("LAU 2024 municipalities with an unchanged territory in 2025:", len(unchanged), "of", len(be_lau))
    print("no English label:", unlabelled)
    return 0


if __name__ == "__main__":
    sys.exit(main())
