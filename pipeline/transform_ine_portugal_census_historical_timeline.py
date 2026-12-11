"""Portugal, religion in the 1991 census from INE's historical census series
(download_ine_portugal_census_historical_timeline.py) -> common format, for the year-2000 step of the timeline
(QUESTIONS.md Q125: the last official figures up to 2000).

Reads   data/raw/portugal/ine_census_historical_timeline/0014361.{PT,EN}.json
Writes  data/processed/portugal_ine_census_historical_timeline.csv and the .labels_en.json sidecar

Variable `religion` (layer religion), census of 15 April 1991, year 1991. `category` = INE's Portuguese label as
published; the leaves Católica, Outras cristãs, Outras religiões, Sem religião and Não resposta (empty in 1991 for
every place: not written) add up exactly to the published total of every place (checked), and the total is the whole
resident population. INE's historical series puts in "Sem religião" everyone without a stated religion: for 2001 it
equals "Sem Religião" + "População que não respondeu" + the residents younger than 15, who were not asked (checked
against table 6.48 of the 2001 census, see SOURCE.md); in 1991 the question was likewise not asked of the youngest.
The English label says so (EN_LABELS), and so does the web note.

Geography (each figure where INE publishes it, nothing spread or summed):
  NUTS0  Portugal -> PT (NUTS2024).
  NUTS2  Região Autónoma dos Açores -> PT20, Região Autónoma da Madeira -> PT30 (NUTS2024; each a single NUTS 2 and
         NUTS 3 region, unchanged since 1991). "Continente" (the mainland, NUTS 2024 NUTS 1 PT1) goes, as published,
         on the historic unit PT-HIST-1 (boundary version PTHIST, drawn at NUTS 2 level: config/historic_units/pt.yaml,
         user decision 2026-12-10 "either it covers the whole country or nothing"), so the NUTS 2 level covers the
         whole country; the other PTHIST NUTS 2 units (2002 regions, census 2001) get 'no data'.
  NUTS3  the 18 mainland districts and the 11 islands -> the derived units of PTDIS2024
         (transform_boundaries_portugal_districts.py), region_id PT_<INE code minus 100/200/300>, names checked.
The mainland NUTS 2 regions get 'no data' (their 1991 figures exist only for the mainland and by district); the
NUTS 3 regions get no rows here (the districts are the NUTS 3 level of 1991).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "portugal/ine_census_historical_timeline"
RAW = schema.RAW_DIR / "portugal" / "ine_census_historical_timeline"
OUT = schema.PROCESSED_DIR / "portugal_ine_census_historical_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "portugal_ine_census_historical_timeline.labels_en.json"
YEAR = 1991
NUTS, DISTRICTS = "NUTS2024", "PTDIS2024"
HIST = "PTHIST"
REGIONS = {"PT": ("NUTS0", NUTS, "PT"), "1": ("NUTS2", HIST, "PT-HIST-1"), "2": ("NUTS2", NUTS, "PT20"),
           "3": ("NUTS2", NUTS, "PT30")}
# INE's own English labels (EN edition of the indicator), except "Sem religião", whose content in this series is wider
# than its name (see the module docstring).
EN_LABELS = {"Católica": "Catholic", "Outras cristãs": "Other Christian religions", "Outras religiões": "Other religions",
             "Sem religião": "No religion, no answer or not asked (INE historical series)", "Não resposta": "Non-response"}


def cells(lang: str) -> list[dict]:
    j = json.loads((RAW / f"0014361.{lang}.json").read_text(encoding="utf-8"))[0]
    return j["Dados"][str(YEAR)]


def transform() -> tuple[pd.DataFrame, dict]:
    pt = cells("PT")
    en = {(r["dim_4"]): r["dim_4_t"] for r in cells("EN")}
    labels = {r["dim_4"]: r["dim_4_t"].strip() for r in pt}
    if set(labels) != {"T", "1", "2", "3", "4", "9"} or set(labels.values()) - {"Total"} != set(EN_LABELS):
        raise ValueError(f"unexpected religion groups {labels}")
    places: dict[str, tuple[str, dict[str, float]]] = {}
    for r in pt:
        name, vals = places.setdefault(r["geocod"], (r["geodsg"].strip(), {}))
        if r.get("valor") not in (None, ""):
            vals[r["dim_4"]] = float(r["valor"])
    catalog = pd.read_csv(schema.BOUNDARIES_DIR / f"{DISTRICTS}.regions.csv", dtype=str).set_index("region_id")["name"]
    rows = []
    for code, (name, vals) in sorted(places.items()):
        if code in REGIONS:
            level, version, rid = REGIONS[code]
        elif len(code) == 3:
            level, version, rid = "NUTS3", DISTRICTS, f"PT_{code[1:]}"
            if catalog.get(rid) != name:
                raise ValueError(f"{code} {name!r} is {rid} {catalog.get(rid)!r} in {DISTRICTS}")
        else:
            raise ValueError(f"unexpected place {code} {name}")
        total = vals.pop("T")
        if sum(vals.values()) != total:
            raise ValueError(f"{name}: groups add up to {sum(vals.values())}, total {total}")
        for k, v in vals.items():
            rows.append(dict(region_id=rid, level=level, boundary_version=version, year=YEAR, layer="religion",
                             variable="religion", category=labels[k], value=v, share=v / total, source_id=SOURCE_ID))
    have = {(r["level"], r["region_id"]) for r in rows}
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / f"{NUTS}.regions.csv", dtype=str)
    for level in ("NUTS0", "NUTS2"):
        rows += [dict(region_id=rid, level=level, boundary_version=NUTS, year=YEAR, layer="religion",
                      variable="religion", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID)
                 for rid in nuts.loc[nuts["level"] == level, "region_id"] if (level, rid) not in have]
    hist = pd.read_csv(schema.BOUNDARIES_DIR / f"{HIST}.regions.csv", dtype=str)
    if not ((hist["region_id"] == "PT-HIST-1") & (hist["level"] == "NUTS2")).any():
        raise ValueError(f"PT-HIST-1 (Continente) not in {HIST}.regions.csv")
    rows += [dict(region_id=rid, level="NUTS2", boundary_version=HIST, year=YEAR, layer="religion",
                  variable="religion", category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for rid in hist.loc[hist["level"] == "NUTS2", "region_id"] if ("NUTS2", rid) not in have]
    df = schema.coerce(pd.DataFrame(rows)[schema.COLUMNS])
    missing = set(catalog.index) - set(df.loc[df["boundary_version"] == DISTRICTS, "region_id"])
    if missing:
        raise ValueError(f"{DISTRICTS} units without figures: {sorted(missing)}")
    used = set(df["category"]) - {schema.NO_DATA_CATEGORY}
    if {en[k] for k in en if labels.get(k) in used} - {"Catholic", "Other christian religions", "Other religions",
                                                       "No religion", "Non-response"}:
        raise ValueError(f"INE's English labels changed: {en}")
    return df, {"religion": {c: EN_LABELS[c] for c in sorted(used)}}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; with figures", d.groupby("level")["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
