"""Saint-Pierre-et-Miquelon, INSEE census RP 2023 (1 January 2023): nationality and immigrant status -> common format.

Reads   data/raw/france/insee_rp2023_com/*.parquet          (download_insee_rp2023_com.py)
        data/raw/france/insee_rp2023/*.range.json           (labels of the same codes, download_insee_rp2023.py)
Writes  data/processed/france_insee_rp2023_spm.csv and the .labels_en.json sidecar

Saint-Pierre-et-Miquelon is part of France (user request 2026-12-10) but outside NUTS and outside the national RP 2023
files, so it had no data. INSEE publishes for its two communes (97501 Miquelon-Langlade, 97502 Saint-Pierre) only
the two whole-population splits of the commune level, the same as the municipal variants of metropolitan France:

  citizenship        NAT1 (TD_NAT_AGESEX_PRINC_COM): "Français" / "Etranger"
  country_of_birth   IMG1A (TD_IMMI_AGESEXEMPSTA_PRINC_COM): "Non immigré" / "Immigré" (INSEE definition: an
                     immigrant is a person born abroad as a foreigner; no country-of-birth breakdown is published)

Drawn as one unit (PMADM2022 "PM", level country): each figure is the exact sum of the two communes (all ages, both
sexes); categories are the French labels of the INSEE code lists (rule 3). Values are weighted census estimates (not
integers); shares are of their sum, which equals the published commune totals.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "france/insee_rp2023_com"
RAW = schema.RAW_DIR / "france" / "insee_rp2023_com"
CODES = schema.RAW_DIR / "france" / "insee_rp2023"
OUT = schema.PROCESSED_DIR / "france_insee_rp2023_spm.csv"
LABELS_OUT = schema.PROCESSED_DIR / "france_insee_rp2023_spm.labels_en.json"
YEAR = 2023
LAYER = "culture"
REGION_ID, LEVEL, BOUNDARY_VERSION = "PM", "country", "PMADM2022"
COMMUNES = {"97501", "97502"}   # Miquelon-Langlade, Saint-Pierre
EN_SHORT = {"French citizen": "French", "Not migrant": "Non-immigrant", "Migrant": "Immigrant"}
# variable -> (COM file, code list dataset, code column, extra filters)
TABLES = {
    "citizenship": ("TD_NAT_AGESEX_PRINC_COM_2023", "DS_RP_TD_NAT_AGESEX_PRINC_2023", "NATIONALITY_TYPE", {}),
    "country_of_birth": ("TD_IMMI_AGESEXEMPSTA_PRINC_COM_2023", "DS_RP_TD_IMMI_AGESEXEMPSTA_PRINC_2023", "IMMI",
                         {"EMPSTA_ENQ": "_T"}),
}


def labels(dataset: str, concept: str) -> dict[str, tuple[str, str]]:
    """code -> (French label, English label) of a national dataset's code list."""
    j = json.loads((CODES / f"{dataset}.range.json").read_text(encoding="utf-8"))
    (r,) = [r for r in j["range"] if r["concept"]["code"] == concept]
    return {v["code"]: (v["label"]["fr"], EN_SHORT.get(v["label"]["en"], v["label"]["en"])) for v in r["values"]}


def transform() -> tuple[pd.DataFrame, dict]:
    rows, en = [], {}
    for variable, (stem, codes, col, filters) in TABLES.items():
        df = pd.read_parquet(RAW / f"{stem}.parquet")
        for c in ("GEO", "GEO_OBJECT", "AGE", "SEX", col, *filters):
            df[c] = df[c].astype(str)
        df = df[df["GEO"].isin(COMMUNES) & (df["GEO_OBJECT"] == "COM") & (df["AGE"] == "_T") & (df["SEX"] == "_T")]
        for c, v in filters.items():
            df = df[df[c] == v]
        if set(df["GEO"]) != COMMUNES or df.duplicated(["GEO", col]).any():
            raise ValueError(f"{stem}: expected one row per commune and code")
        w = df.pivot_table(index="GEO", columns=col, values="OBS_VALUE", aggfunc="sum")
        total = w.pop("_T")
        if ((w.sum(axis=1) - total).abs() / total).max() > 1e-6:
            raise ValueError(f"{stem}: codes do not add up to the commune totals")
        lab = labels(codes, col)
        s = w.sum()
        for code, value in s.items():
            fr, english = lab[code]
            en.setdefault(variable, {})[fr] = english
            rows.append(dict(region_id=REGION_ID, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=YEAR,
                             layer=LAYER, variable=variable, category=fr, value=float(value),
                             share=float(value / s.sum()), source_id=SOURCE_ID))
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), en


def main() -> int:
    missing = [p for p in (RAW / f"{t[0]}.parquet" for t in TABLES.values()) if not p.is_file()]
    if missing:
        print(f"Missing {missing}; run pipeline/download_insee_rp2023_com.py first")
        return 1
    df, en = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(en, ensure_ascii=False, indent=1), encoding="utf-8")
    print(df[["variable", "category", "value", "share"]].round(4).to_string(index=False))
    print(f"Saved: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
