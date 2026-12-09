"""Portugal, INE ICOT 2023 survey: self-declared ethnic group (people aged 18 to 74) -> common format.

Reads   data/raw/portugal/ine_icot2023/Quadros_ICOT2023_rev.xlsx and Tables_ICOT2023_rev.xlsx
        (download_ine_portugal_icot2023.py)
Writes  data/processed/portugal_ine_icot2023.csv and the .labels_en.json sidecar

Country level only (QUESTIONS.md Q159, option B): Table 1's "Portugal" row, in thousands of persons aged 18 to 74
(sample survey, reference year 2023). The NUTS 2 rows are not used: several island cells are suppressed ("x") or of
low reliability, and they are NUTS 2013 regions, not the NUTS 2024 of the map.

`category` = the Portuguese label as published (Quadro 1); the English label is INE's own English edition (Table 1),
matched by column position and written to the sidecar. INE warns that, through rounding and non-response, the total
differs from the sum of the five groups; share = value / published total, and the difference (total minus the
groups) is written as its own residual row so that the shares add up to 1 - it is not a published group and is
never split among the groups. Every other NUTS 0 region gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "portugal/ine_icot2023"
RAW = schema.RAW_DIR / "portugal" / "ine_icot2023"
OUT = schema.PROCESSED_DIR / "portugal_ine_icot2023.csv"
# English display names that differ from INE's English edition (user decision 2026-12-09, QUESTIONS.md Q161):
# INE's "Gypsy" is shown as "Roma (Cigano)"; the data keep the published Portuguese category.
DISPLAY_EN = {"Cigano": "Roma (Cigano)"}
LABELS_OUT = schema.PROCESSED_DIR / "portugal_ine_icot2023.labels_en.json"
YEAR, LAYER, VARIABLE = 2023, "culture", "ethnicity"
RESIDUAL = "Total minus the published groups (non-response and rounding)"
GROUPS = 5   # Asiático, Branco, Cigano, Negro, Origem ou pertença mista; then Total


def header_and_portugal(path: Path, sheet: str) -> tuple[list[str], list[float]]:
    ws = openpyxl.load_workbook(path, data_only=True, read_only=True)[sheet]
    rows = list(ws.iter_rows(max_row=12, values_only=True))
    header = next(r for r in rows if r[1] is not None and str(r[GROUPS + 1]).strip() == "Total")
    unit = rows[rows.index(header) + 1][1]
    if not str(unit).strip().lower().startswith(("milhares", "thousands")):
        raise ValueError(f"{path.name}: unexpected unit {unit!r}")
    pt = next(r for r in rows if r[0] is not None and str(r[0]).strip() == "Portugal")
    values = []
    for v in pt[1:GROUPS + 2]:
        if not isinstance(v, (int, float)):
            raise ValueError(f"{path.name}: Portugal cell not a plain number: {v!r}")
        values.append(float(v))
    return [" ".join(str(h).split()) for h in header[1:GROUPS + 1]], values


def transform() -> tuple[pd.DataFrame, dict]:
    pt_labels, pt_values = header_and_portugal(RAW / "Quadros_ICOT2023_rev.xlsx", "Quadro 1")
    en_labels, en_values = header_and_portugal(RAW / "Tables_ICOT2023_rev.xlsx", "Table 1")
    if pt_values != en_values:
        raise ValueError("Portuguese and English editions differ")
    *groups, total = pt_values
    rest = round(total - sum(groups), 1)
    if rest < 0:
        raise ValueError("groups exceed the published total")
    rows = [dict(region_id="PT", level="NUTS0", boundary_version="NUTS2024", year=YEAR, layer=LAYER,
                 variable=VARIABLE, category=c, value=round(v * 1000), share=v / total, source_id=SOURCE_ID)
            for c, v in zip(pt_labels, groups)]
    rows.append(dict(region_id="PT", level="NUTS0", boundary_version="NUTS2024", year=YEAR, layer=LAYER,
                     variable=VARIABLE, category=RESIDUAL, value=round(rest * 1000), share=rest / total,
                     source_id=SOURCE_ID))
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    rows += [dict(region_id=rid, level="NUTS0", boundary_version="NUTS2024", year=YEAR, layer=LAYER,
                  variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for rid in cat.loc[cat["level"] == "NUTS0", "region_id"] if rid != "PT"]
    labels_en = dict(zip(pt_labels, en_labels))
    labels_en[RESIDUAL] = RESIDUAL
    labels_en.update(DISPLAY_EN)
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels_en}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows")
    print(d[["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
