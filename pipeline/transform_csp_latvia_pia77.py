"""Latvia, Adult Education Survey 2022, language used at home (CSP table PIA77, per cent) -> common format.

QUESTIONS.md Q150 = A (user, 2026-12-10). Population aged 18-69, sample survey, per cent only (no counts:
`value` empty, SHARE_ONLY_SOURCES in validate.py); `share` = published per cent / 100.

- Only "Language used at home": the "Mother tongue" rows add up to 103-112 % (several mother tongues per person
  allowed), so they are not a partition of the population and cannot be drawn with the common format.
- "..Latgalian" is a sub-item of "Latvian" (indented in the table): it is left out so that no one is counted twice.
- Suppressed cells (".." in the table, null in JSON-stat) are left out; the published cells add up to 100 % within
  rounding (checked, 0.3 points at most).
- Regions: the table uses the NUTS 2021 statistical regions. Only Latgale (LV005) and Zemgale (LV009) are the same
  territory in NUTS 2024 (Eurostat's list of changes, NUTS2021_same_as_NUTS2024.csv), so they get the figures under
  NUTS 2024; Riga, Pierīga, Vidzeme and Kurzeme (redrawn in 2024) get `no data`, never a re-split figure.
  Latvia -> NUTS0 LV and NUTS2 LV00 (same territory).

Writes data/processed/latvija_csp_pia77.csv and the .labels_en.json sidecar (labels are English already).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "latvija/csp_pia77"
RAW = schema.RAW_DIR / "latvija" / "csp_pia77"
OUT = schema.PROCESSED_DIR / "latvija_csp_pia77.csv"
LABELS_OUT = schema.PROCESSED_DIR / "latvija_csp_pia77.labels_en.json"
YEAR = 2022
BV = "NUTS2024"
VARIABLE = "language_at_home"
USE_DIM, LANG_DIM, REG_DIM = "Valodas lietojums", "Valoda", "Reģioni"
AT_HOME = "1"
SUB_ITEM = "1"  # ..Latgalian
# table region -> [(region_id, level)] in NUTS 2024
TARGETS = {"LV": [("LV", "NUTS0"), ("LV00", "NUTS2")], "LV005": [("LV005", "NUTS3")], "LV009": [("LV009", "NUTS3")]}


def cells(lang: str) -> tuple[dict, dict]:
    """({(use, language, region): value}, language labels) of one edition."""
    d = json.loads((RAW / f"PIA77.{lang}.json").read_text(encoding="utf-8-sig"))
    dims = [dim for dim in d["id"] if dim != "ContentsCode"]
    if dims != [USE_DIM, LANG_DIM, REG_DIM]:
        raise ValueError(f"{lang}: unexpected dimensions {d['id']}")
    order = {dim: sorted(d["dimension"][dim]["category"]["index"], key=d["dimension"][dim]["category"]["index"].get)
             for dim in dims}
    out, i = {}, 0
    for u in order[USE_DIM]:
        for lg in order[LANG_DIM]:
            for r in order[REG_DIM]:
                out[(u, lg, r)] = d["value"][i]
                i += 1
    if i != len(d["value"]):
        raise ValueError(f"{lang}: {len(d['value'])} values, expected {i}")
    return out, d["dimension"][LANG_DIM]["category"]["label"]


def transform() -> tuple[pd.DataFrame, dict]:
    en, en_lab = cells("en")
    lv, _ = cells("lv")
    if en != lv:
        raise ValueError("EN and LV editions differ")
    langs = [lg for lg in en_lab if lg != SUB_ITEM]
    rows = []
    for reg, targets in TARGETS.items():
        vals = {lg: en[(AT_HOME, lg, reg)] for lg in langs if en[(AT_HOME, lg, reg)] is not None}
        total = sum(vals.values())
        if abs(total - 100) > 0.3:
            raise ValueError(f"{reg}: published shares add up to {total}")
        for rid, level in targets:
            rows += [dict(region_id=rid, level=level, boundary_version=BV, year=YEAR, layer="language",
                          variable=VARIABLE, category=en_lab[lg], value=None, share=v / 100, source_id=SOURCE_ID)
                     for lg, v in vals.items() if v]
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    done = {rid for t in TARGETS.values() for rid, _ in t}
    rows += [dict(region_id=rid, level=lvl, boundary_version=BV, year=YEAR, layer="language", variable=VARIABLE,
                  category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for rid, lvl in zip(reg["region_id"], reg["level"])
             if lvl in ("NUTS0", "NUTS2", "NUTS3") and rid not in done]
    labels = {VARIABLE: {en_lab[lg]: en_lab[lg] for lg in langs}}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    print(df[df["category"] != schema.NO_DATA_CATEGORY][["region_id", "category", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
