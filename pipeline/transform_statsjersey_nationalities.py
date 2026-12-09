r"""Jersey, Statistics Jersey "Population and migration 2025" datasheets -> common format: adult population by
nationality, end of 2025 (current figure) and end of 2016-2024 (timeline). QUESTIONS.md Q155, answer A.

Reads   data/raw/jersey/statsjersey_nationalities/D-Population-and-migration-2025-datasheets.xlsx
        (download_statsjersey_nationalities.py)
Writes  data/processed/jersey_statsjersey_nationalities.csv           (year 2025)
        data/processed/jersey_statsjersey_nationalities_timeline.csv  (years 2016-2024)
        and a .labels_en.json sidecar for each (published in English: label = published name)

Variable `citizenship_country` (layer culture), the whole island (JENE511 `JE`, level country), adults aged 16 or
over at the end of each year (experimental statistics, see SOURCE.md). Categories, as published:
  - "Jersey or British" (one category in the source; Table 6);
  - the ten largest European nationalities at the end of 2025 (Table 7), e.g. "Portuguese or Madeiran", "Polish";
  - the ten largest non-European nationalities at the end of 2025 (Table 8), e.g. "Filipino", "Kenyan".
The group totals "European" and "Non-European" (Table 6) are not categories; what they hold beyond the listed
nationalities becomes the residuals RESIDUAL_EU / RESIDUAL_NON_EU (group total minus the listed nationalities of
that year; a suppressed cell, count below 10, is blank and so falls in the residual). Shares are over the sum of
Table 6 (all adults), so each year adds up to 1 exactly; every residual is checked to be >= 0.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_statsjersey_nationalities import FILE, RAW  # noqa: E402
from transform_boundaries_jersey_country import BOUNDARY_VERSION, LEVEL, REGION_ID  # noqa: E402

SOURCE_ID = "jersey/statsjersey_nationalities"
TIMELINE_SOURCE_ID = SOURCE_ID + "_timeline"
OUT = schema.PROCESSED_DIR / "jersey_statsjersey_nationalities.csv"
OUT_TIMELINE = schema.PROCESSED_DIR / "jersey_statsjersey_nationalities_timeline.csv"
LAYER, VARIABLE = "culture", "citizenship_country"
NATIVE = "Jersey or British"
RESIDUAL_EU = "Other European nationalities (not listed)"
RESIDUAL_NON_EU = "Other non-European nationalities (not listed)"


def read_table(ws, first_header: str) -> dict[str, dict[int, int | None]]:
    """The table whose header row starts with `first_header` followed by years: {row label: {year: count}}.
    A year repeated in the header (the chart helper column) keeps its first column only."""
    rows = [[c for c in r] for r in ws.iter_rows(values_only=True)]
    out: dict[str, dict[int, int | None]] = {}
    for i, r in enumerate(rows):
        cells = [(j, c) for j, c in enumerate(r) if c is not None]
        if not cells or cells[0][1] != first_header or len(cells) < 3 or not isinstance(cells[1][1], int):
            continue
        label_col = cells[0][0]
        years: dict[int, int] = {}
        for j, c in cells[1:]:
            if isinstance(c, int) and c not in years:
                years[c] = j
        for r2 in rows[i + 1:]:
            label = r2[label_col] if label_col < len(r2) else None
            if not isinstance(label, str) or not label.strip():
                break
            label = label.strip()
            if label in out:   # the chart's lookup row repeats the first label below the table
                break
            vals = {}
            for y, j in years.items():
                v = r2[j] if j < len(r2) else None
                vals[y] = int(v) if isinstance(v, (int, float)) else None
            out[label] = vals
        return out
    raise ValueError(f"table with header {first_header!r} not found in sheet {ws.title!r}")


def build(path: Path = RAW / FILE) -> pd.DataFrame:
    wb = openpyxl.load_workbook(path, data_only=True)
    groups = read_table(wb["Nationality categories"], "Nationality category")
    eu = read_table(wb["European nationalities"], "Nationality")
    non_eu = read_table(wb["Non-European nationalities"], "Nationality")
    assert set(groups) == {NATIVE, "European", "Non-European"}, groups.keys()
    assert len(eu) == 10 and len(non_eu) == 10, (len(eu), len(non_eu))
    rows = []
    for year in sorted(groups[NATIVE]):
        total = sum(groups[g][year] for g in groups)
        cats: list[tuple[str, int]] = [(NATIVE, groups[NATIVE][year])]
        for listed, group, residual in ((eu, "European", RESIDUAL_EU), (non_eu, "Non-European", RESIDUAL_NON_EU)):
            known = [(name, v[year]) for name, v in listed.items() if v.get(year) is not None]
            rest = groups[group][year] - sum(v for _, v in known)
            if rest < 0:
                raise ValueError(f"{year} {group}: listed nationalities exceed the group total")
            cats += known + [(residual, rest)]
        assert sum(v for _, v in cats) == total
        for name, v in cats:
            rows.append([REGION_ID, LEVEL, BOUNDARY_VERSION, year, LAYER, VARIABLE, name, float(v), v / total, None])
    df = pd.DataFrame(rows, columns=schema.COLUMNS)
    return df


def write(df: pd.DataFrame, out: Path, source_id: str) -> None:
    df = schema.coerce(df.assign(source_id=source_id))
    df.to_csv(out, index=False)
    labels = {VARIABLE: {c: c for c in sorted(df["category"].unique())}}
    out.with_name(out.stem + ".labels_en.json").write_text(json.dumps(labels, ensure_ascii=False, indent=1),
                                                           encoding="utf-8")
    print(f"{out.name}: {len(df)} rows, years {sorted(df['year'].unique())}")


def main() -> int:
    df = build()
    latest = df["year"].max()
    write(df[df["year"] == latest].copy(), OUT, SOURCE_ID)
    write(df[df["year"] < latest].copy(), OUT_TIMELINE, TIMELINE_SOURCE_ID)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
