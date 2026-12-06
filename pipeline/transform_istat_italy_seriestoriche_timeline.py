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
from Eurostat). Marche (ITI3) and Emilia-Romagna (ITH5) are 'no data': their 1991 figures are on the boundaries
of the time, and seven comuni (17,902 inhabitants in 2011) moved from Marche to Emilia-Romagna in 2009 (footnote
(a) of Tavola 2.24); a figure is never redrawn on another territory. Every other NUTS 2 region of the catalogue
gets 'no data'.

Usage:  .venv\Scripts\python.exe pipeline/transform_istat_italy_seriestoriche_timeline.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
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
CHANGED = {"ITI3": "Marche", "ITH5": "Emilia-Romagna"}   # 2009 boundary change (footnote (a) of Tavola 2.24)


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
    rows = []
    for k, rid in REGIONS.items():
        if norm(names[rid]).replace("provinciaautonomadi", "") != k:
            raise ValueError(f"{k} is {rid} {names[rid]!r} in {NUTS}")
        if rid in CHANGED:
            continue
        total, f = re_[k], fo[k]
        for c, v in ((FOREIGN, f), (REST, total - f)):
            rows.append(dict(region_id=rid, level="NUTS2", boundary_version=NUTS, year=YEAR, layer="culture",
                             variable="citizenship", category=c, value=v, share=v / total, source_id=SOURCE_ID))
    have = {r["region_id"] for r in rows}
    rows += [dict(region_id=rid, level="NUTS2", boundary_version=NUTS, year=YEAR, layer="culture",
                  variable="citizenship", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                  source_id=SOURCE_ID) for rid in names if rid not in have]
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
