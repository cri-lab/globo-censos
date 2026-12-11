r"""Italy, foreign residents and the rest of the resident population by region at the 1991 census, from ISTAT's
historical series (download_istat_italy_seriestoriche_timeline.py) -> common format, for the year-2000 step of the
timeline (QUESTIONS.md Q125, Q143 = A).

Reads   data/raw/italia/istat_seriestoriche_timeline/tavola_2_13.xls, tavola_2_24.xls
Writes  data/processed/italia_istat_seriestoriche_timeline.csv and the .labels_en.json sidecar

Variable `citizenship` (layer culture), census of 20 October 1991, year 1991, both sexes:
  "Stranieri residenti"   foreign residents, Tavola 2.13 (row 1991 of block "MASCHI E FEMMINE"), as published;
  "Popolazione residente meno stranieri residenti"
                          resident population (Tavola 2.24, block of the resident population, row 1991) minus the
                          foreign residents of the same census and region. ISTAT does not publish the Italian
                          citizens by region for 1991; the subtraction was approved by the user (Q143 = A) and the
                          category name, its English label and the web note say what it is.
Checked: the 20 regions add up to the "Italia" column of Tavola 2.13; Bolzano/Bozen + Trento = Trentino-Alto Adige in
both tables.

Geography: NUTS 2 2024, the 19 regions that are NUTS 2 units and the autonomous provinces of Bolzano/Bozen (ITH1)
and Trento (ITH2), matched by name (REGIONS). Trentino-Alto Adige as a whole is not a NUTS 2 unit and is not
written; Italy as a whole is not written (Tavola 2.24 has no national column; the national figures of 2000 come
from Eurostat). Every other NUTS 2 region of the catalogue gets 'no data'.
Regions whose territory changed since 1991 (user decision 2026-12-10, hybrid option; never split or estimated): no
municipality changed region between the 1991 and 2001 censuses (checked here with ISTAT's list of changes, SITUAS
report 129, the copy downloaded with the 2001 census; the only change between regions is a piece of land of Rocca
Pietore, Veneto, given to Canazei, Trentino, in 1998 to settle the Marmolada dispute, not a municipality), so the 1991 regions are the 2001 regions of
transform_istat_census2001_timeline.py, compared there with today's regions (istat_territory.py, populations of the
2001 census):
  Marche          seven Valmarecchia comuni (2009) and Montecopiolo and Sassofeltrio (2021) then belonged to it
                  (1.35 % of its 2001 people): drawn on the historic unit IT-HIST-ITI3 (boundary version ITHIST,
                  config/historic_units/it.yaml);
  Emilia-Romagna  the same nine comuni (0.50 %), Veneto and Friuli-Venezia Giulia (Sappada, 2017: 0.03 % / 0.11 %):
                  drawn on today's region with a territory note (config/territory_notes/it.yaml; checked here).

Usage:  .venv\Scripts\python.exe pipeline/transform_istat_italy_seriestoriche_timeline.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import istat_territory as itt  # noqa: E402
import schema  # noqa: E402

SOURCE_ID = "italia/istat_seriestoriche_timeline"
RAW = schema.RAW_DIR / "italia" / "istat_seriestoriche_timeline"
OUT = schema.PROCESSED_DIR / "italia_istat_seriestoriche_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "italia_istat_seriestoriche_timeline.labels_en.json"
YEAR = 1991
NUTS = "NUTS2024"
FOREIGN = "Stranieri residenti"
REST = "Popolazione residente meno stranieri residenti"
EN_LABELS = {FOREIGN: "Foreign residents",
             REST: "Rest of the resident population (residents minus foreign residents)"}
# ISTAT heading (normalised: lower case, letters only) -> NUTS 2024 code
REGIONS = {"piemonte": "ITC1", "valledaostavalleedaoste": "ITC2", "liguria": "ITC3", "lombardia": "ITC4",
           "bolzanobozen": "ITH1", "trento": "ITH2", "veneto": "ITH3", "friuliveneziagiulia": "ITH4",
           "emiliaromagna": "ITH5", "toscana": "ITI1", "umbria": "ITI2", "marche": "ITI3", "lazio": "ITI4",
           "abruzzo": "ITF1", "molise": "ITF2", "campania": "ITF3", "puglia": "ITF4", "basilicata": "ITF5",
           "calabria": "ITF6", "sicilia": "ITG1", "sardegna": "ITG2"}
TRENTINO = "trentinoaltoadigesudtirol"
CENSUS_1991, CENSUS_2001 = "1991-10-20", "2001-10-21"
CHANGES = schema.RAW_DIR / "italia" / "istat_census2001_timeline" / "situas_variazioni_comuni.json"
HISTORIC = {"ITI3": "IT-HIST-ITI3"}               # 1991 region drawn on a historic unit (see the docstring)
NOTED = ["ITH5", "ITH3", "ITH4"]                  # drawn on today's region with a territory note


def check_no_region_change() -> None:
    """No municipality changed region between the 1991 and the 2001 census."""
    ch = itt.load_changes(CHANGES)
    w = ch[(ch["date"] >= CENSUS_1991) & (ch["date"] < CENSUS_2001) & ch["type"].isin(["AP", "RN", "ES", "CS", "CECS"])]
    prov_n2 = itt.lau_table().drop_duplicates("prov").set_index("prov")["nuts3"].str[:4].to_dict()
    pairs = set(zip(w["PRO_COM_T"].str[:3], w["PRO_COM_T_REL"].str[:3]))
    unknown = {p for pair in pairs for p in pair if p not in prov_n2}
    if unknown:
        raise ValueError(f"provinces of 1991-2001 changes without a region today: {sorted(unknown)}")
    moved = {(a, b) for a, b in pairs if prov_n2[a] != prov_n2[b]}
    if moved:
        raise ValueError(f"municipalities changed region between 1991 and 2001: {sorted(moved)}")


def have_raw() -> bool:
    return (RAW / "tavola_2_13.xls").is_file() and (RAW / "tavola_2_24.xls").is_file()


def norm(s: str) -> str:
    s = re.sub(r"\(.\)", "", str(s)).lower()
    s = s.replace("�", "e").replace("é", "e").replace("ü", "u")
    return re.sub(r"[^a-z]", "", s)


def row_1991(sheet: pd.DataFrame, header_row: int, block_start: int) -> dict[str, float]:
    """{normalised heading: value} of the first row '1991' at or after block_start."""
    heads = sheet.iloc[header_row]
    years = sheet[0].astype(str).str.strip()
    r = next(i for i in range(block_start, len(sheet)) if years.iloc[i] == "1991")
    return {norm(h): float(sheet.iloc[r, c]) for c, h in heads.items() if c > 0 and isinstance(h, str)}


def foreigners() -> dict[str, float]:
    out = {}
    for sheet in pd.read_excel(RAW / "tavola_2_13.xls", header=None, sheet_name=None).values():
        hr = next(i for i in range(12) if "ANNI" in sheet.iloc[i].astype(str).tolist())
        if sheet.iloc[hr].dropna().size == 1:   # headings on the row below "ANNI"
            hr += 1
        start = next(i for i in range(len(sheet)) if str(sheet.iloc[i, 0]).strip() == "MASCHI E FEMMINE")
        out.update(row_1991(sheet, hr, start))
    return out


def residents() -> dict[str, float]:
    out = {}
    for sheet in pd.read_excel(RAW / "tavola_2_24.xls", header=None, sheet_name=None).values():
        hr = next(i for i in range(12) if sheet.iloc[i, 1:].astype(str).str.contains("Piemonte|Umbria").any())
        # second block of the sheet = resident population (the first is the number of comuni)
        first = next(i for i in range(len(sheet)) if str(sheet.iloc[i, 0]).strip() == "1991")
        out.update(row_1991(sheet, hr, first + 1))
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    fo, re_ = foreigners(), residents()
    if set(REGIONS) - set(fo) or set(REGIONS) - set(re_):
        raise ValueError(f"headings not found: {sorted((set(REGIONS) - set(fo)) | (set(REGIONS) - set(re_)))}")
    regions20 = [k for k in REGIONS if k not in ("bolzanobozen", "trento")] + [TRENTINO]
    if sum(fo[k] for k in regions20) != fo["italia"]:
        raise ValueError("the regions do not add up to Italy (foreign residents)")
    for t in (fo, re_):
        if t["bolzanobozen"] + t["trento"] != t[TRENTINO]:
            raise ValueError("Bolzano + Trento differ from Trentino-Alto Adige")
    cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{NUTS}.regions.csv", dtype=str, keep_default_na=False)
    names = dict(zip(cat.loc[cat["level"] == "NUTS2", "region_id"], cat.loc[cat["level"] == "NUTS2", "name"]))
    check_no_region_change()
    hist = itt.load_hist()
    for rid, uid in HISTORIC.items():
        if uid not in hist or hist[uid]["level"] != "NUTS2":
            raise ValueError(f"{uid} not in {itt.HIST_CONFIG.name}: run build_istat_historic_config.py")
    itt.check_notes(SOURCE_ID, {rid: {YEAR} for rid in NOTED})
    rows = []
    for k, rid in REGIONS.items():
        if norm(names[rid]).replace("provinciaautonomadi", "") != k:
            raise ValueError(f"{k} is {rid} {names[rid]!r} in {NUTS}")
        total, f = re_[k], fo[k]
        out_id, bv = (HISTORIC[rid], itt.HIST_VERSION) if rid in HISTORIC else (rid, NUTS)
        for c, v in ((FOREIGN, f), (REST, total - f)):
            rows.append(dict(region_id=out_id, level="NUTS2", boundary_version=bv, year=YEAR, layer="culture",
                             variable="citizenship", category=c, value=v, share=v / total, source_id=SOURCE_ID))
    have = {r["region_id"] for r in rows}
    hcat = pd.read_csv(schema.BOUNDARIES_DIR / f"{itt.HIST_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    hist_n2 = hcat.loc[hcat["level"] == "NUTS2", "region_id"].tolist()
    rows += [dict(region_id=rid, level="NUTS2", boundary_version=bv, year=YEAR, layer="culture",
                  variable="citizenship", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                  source_id=SOURCE_ID)
             for bv, ids in ((NUTS, names), (itt.HIST_VERSION, hist_n2)) for rid in ids if rid not in have]
    df = schema.coerce(pd.DataFrame(rows)[schema.COLUMNS])
    return df, {"citizenship": dict(EN_LABELS)}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; with figures", d["region_id"].nunique(), "regions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
