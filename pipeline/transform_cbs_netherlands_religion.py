"""Netherlands, CBS "Religie naar regio, 2021/2025" (download_cbs_netherlands_religion.py) -> common format.

Reads   data/raw/nederland/cbs_religion2025/religie_2025_tabellen.xlsx (Table 2)
Writes  data/processed/nederland_cbs_religion2025.csv and the .labels_en.json sidecar

religion/religion, QUESTIONS.md Q79 = A (answered 2026-12-06): percentages of the population aged 15 and over
(survey "Sociale samenhang en welzijn", five-year average 2021/2025; year written as 2025, the panel says "survey,
average 2021-2025"). Categories as published in Table 2 ("Rooms-kaholiek" with CBS's typo, "Protestants", "Islam",
"Ander geloof") plus the complement within the same table, "Niet gelovig (100 - Totaal gelovig)", which the
question form lists as "Geen religie of levensbeschouwing". "Totaal gelovig" itself is a subtotal: checked against
the sum of the four groups (within the rounding of one decimal, 0.15 points) and not written. Percentages only: value
is empty (share-only source, like the ONS APS), share = percentage / 100; the shares add up to 1 within rounding.

Geography, each figure where CBS publishes it, nothing spread: Nederland -> NL (NUTS0), the 12 provinces (rows
"Totaal") -> NUTS2 by name, the COROP rows -> NUTS3 by name (NUTS 2024 names, the apostrophe of 's-Gravenhage
lost in the workbook). COROP regions without a row (fewer than 300 observations) stay 'no data'; where a
province is a single COROP region (same area: Flevoland, Utrecht) the province's figure is that region's (user
decision 2026-12-10, nothing is split).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "nederland/cbs_religion2025"
RAW = schema.RAW_DIR / "nederland" / "cbs_religion2025" / "religie_2025_tabellen.xlsx"
OUT = schema.PROCESSED_DIR / "nederland_cbs_religion2025.csv"
LABELS_OUT = schema.PROCESSED_DIR / "nederland_cbs_religion2025.labels_en.json"
VERSION, YEAR = "NUTS2024", 2025
TOTAL = "Totaal gelovig"
GROUPS = {"Rooms-kaholiek": "Roman Catholic", "Protestants": "Protestant", "Islam": "Islam",
          "Ander geloof": "Other religion or belief"}
NOT_RELIGIOUS = "Niet gelovig (100 - Totaal gelovig)"
LABELS = {**GROUPS, NOT_RELIGIOUS: "Not religious (100 minus all believers)"}
ROUNDING = 0.15


# CBS writes the province by its Frisian name; NUTS 2024 by the Dutch one, with "(NL)" as for Limburg.
ALIASES = {"Fryslân": "Friesland"}


def key(name: str) -> str:
    name = ALIASES.get(name, name)
    return re.sub(r"[^a-z]", "", re.sub(r"\s*\(NL\)$", "", name).lower())


def read() -> list[tuple[str, str, dict[str, float]]]:
    ws = openpyxl.load_workbook(RAW, data_only=True)["Tabel 2"]
    rows = [r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)]
    h = next(i for i, r in enumerate(rows) if TOTAL in r)
    cols = {name: rows[h].index(name) for name in [TOTAL, *GROUPS]}
    out, province = [], None
    for r in rows[h + 1:]:
        if not isinstance(r[cols[TOTAL]], (int, float)):
            continue
        if r[0] is not None:
            province = r[0].strip()
        name = province if r[1] == "Totaal" else r[1].strip()
        kind = "NUTS0" if province == "Nederland" else ("NUTS2" if r[1] == "Totaal" else "NUTS3")
        out.append((kind, name, {c: float(r[i]) for c, i in cols.items()}))
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str)
    reg = reg[reg["region_id"].str.startswith("NL")]
    rows = []
    for kind, name, v in read():
        if kind == "NUTS0":
            rid = "NL"
        else:
            cand = reg[(reg["level"] == kind) & (reg["name"].map(key) == key(name))]
            if len(cand) != 1:
                raise ValueError(f"{kind} {name!r}: {len(cand)} matches in {VERSION}")
            rid = cand["region_id"].iloc[0]
        if abs(sum(v[g] for g in GROUPS) - v[TOTAL]) > ROUNDING or not 0 < v[TOTAL] < 100:
            raise ValueError(f"{name}: groups {sum(v[g] for g in GROUPS):.1f} vs total {v[TOTAL]}")
        shares = {**{g: v[g] / 100 for g in GROUPS}, NOT_RELIGIOUS: (100 - v[TOTAL]) / 100}
        rows += [dict(region_id=rid, level=kind, boundary_version=VERSION, year=YEAR, layer="religion",
                      variable="religion", category=c, value=None, share=s, source_id=SOURCE_ID)
                 for c, s in shares.items() if s > 0]
    df = pd.DataFrame(rows, columns=schema.COLUMNS)
    if df.duplicated(["region_id", "category"]).any():
        raise ValueError("a region appears twice")
    # A province that is a single COROP region (same area: one NUTS 3 child in the catalogue) gives that region its
    # figure when CBS publishes no COROP row for it (user decision 2026-12-10: cover the whole country; nothing split).
    n3 = reg[reg["level"] == "NUTS3"]["region_id"]
    for n2 in reg[reg["level"] == "NUTS2"]["region_id"]:
        kids = [r for r in n3 if r.startswith(n2)]
        if len(kids) == 1 and kids[0] not in set(df["region_id"]) and n2 in set(df["region_id"]):
            df = pd.concat([df, df[df["region_id"] == n2].assign(region_id=kids[0], level="NUTS3")], ignore_index=True)
    gaps = []
    for level in ("NUTS0", "NUTS2", "NUTS3"):
        for rid in pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str).query("level == @level")["region_id"]:
            if rid not in set(df["region_id"]):
                gaps.append(dict(region_id=rid, level=level, boundary_version=VERSION, year=YEAR, layer="religion",
                                 variable="religion", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                                 source_id=SOURCE_ID))
    df = pd.concat([df, pd.DataFrame(gaps, columns=schema.COLUMNS)], ignore_index=True)
    return schema.coerce(df), {"religion": LABELS}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby("level")["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
