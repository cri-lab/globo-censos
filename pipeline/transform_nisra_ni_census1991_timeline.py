"""Northern Ireland 1991 Census (NISRA) -> common format, for the first position of the timeline (QUESTIONS.md Q125).

Reads   data/raw/uk/nisra_census1991_timeline/*.csv   (download_nisra_ni_census1991_timeline.py)
Writes  data/processed/uk_nisra_census1991_timeline.csv and the .labels_en.json sidecar

  religion/religion          row "Northern Ireland", column block "Persons": Roman Catholic, Presbyterian, Church of
                             Ireland, Methodist, Other Denomination, None, Not Stated (7, as published)
  culture/country_of_birth   rows "Northern Ireland, Resident in Northern Ireland, <birthplace>", column "Persons":
                             Northern Ireland, Great Britain, Republic of Ireland, Commonwealth countries, Other
                             countries and at sea, Birthplace not stated (6, as published); visitors are not counted
Both partitions add up exactly to the published total (1 577 836 residents; checked). Only Northern Ireland as a
whole: the 26 districts of 1991 are not the 11 of 2015. Written as ITL1 TLN (UKITL2021) and, re-coded by
uk_nation.nation_rows, as the nation N92000002 (UKCTRY2023), like uk/nisra_census2001_timeline; the other ITL1 regions
and nations are 'no data' in this source.
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/nisra_census1991_timeline"
RAW = schema.RAW_DIR / "uk" / "nisra_census1991_timeline"
NAME = "uk_nisra_census1991_timeline"
YEAR = 1991
ITL_VERSION, ITL_LEVEL, NI_ITL1 = "UKITL2021", "ITL1", "TLN"
RELIGION = "1991-census-table-religion-and-gender-by-area.csv"
BIRTH = "1991-census-table-visitors-and-country-of-birth-by-sex-and-marital-status.csv"


def rows_of(name: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO((RAW / name).read_text(encoding="utf-8-sig"))))


def religion() -> tuple[int, dict[str, int]]:
    rows = rows_of(RELIGION)
    h = next(i for i, r in enumerate(rows) if len(r) > 3 and r[1] == "Population" and r[2] == "Population")
    groups, kinds = rows[h], rows[h + 1]
    (ni,) = [r for r in rows[h + 2:] if r and r[0] == "Northern Ireland"]
    cols = {groups[j]: int(ni[j]) for j in range(1, len(groups)) if kinds[j] == "Persons"}
    total = cols.pop("Population")
    return total, cols


def birth() -> tuple[int, dict[str, int]]:
    rows = rows_of(BIRTH)
    h = next(i for i, r in enumerate(rows) if len(r) > 3 and r[3] == "Persons")
    persons = 3
    sel = [r for r in rows[h + 1:] if len(r) > 3 and r[0] == "Northern Ireland" and r[1] == "Resident in Northern Ireland"]
    vals = {r[2]: int(r[persons]) for r in sel}
    total = vals.pop("TOTAL")
    return total, vals


def transform() -> tuple[pd.DataFrame, dict[str, dict[str, str]]]:
    cat_itl = pd.read_csv(schema.BOUNDARIES_DIR / f"{ITL_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    if NI_ITL1 not in set(cat_itl["region_id"]):
        raise ValueError("TLN missing from the ITL catalog")
    rows, labels = [], {}
    for (layer, variable), (total, vals) in {("religion", "religion"): religion(),
                                             ("culture", "country_of_birth"): birth()}.items():
        if total <= 0 or sum(vals.values()) != total or len(vals) < 6:
            raise ValueError(f"{variable}: categories add up to {sum(vals.values())}, total {total}")
        rows += [dict(region_id=NI_ITL1, level=ITL_LEVEL, boundary_version=ITL_VERSION, year=YEAR, layer=layer,
                      variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                 for c, v in vals.items() if v]
        rows += [dict(region_id=rid, level=ITL_LEVEL, boundary_version=ITL_VERSION, year=YEAR, layer=layer,
                      variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID) for rid in cat_itl["region_id"] if rid != NI_ITL1]
        labels[variable] = {c: c for c in vals}  # published in English
        print(f"{variable}: Northern Ireland {total}, {len(vals)} categories")
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    return pd.concat([df, uk_nation.nation_rows(df)], ignore_index=True), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(schema.PROCESSED_DIR / f"{NAME}.csv", index=False)
    (schema.PROCESSED_DIR / f"{NAME}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(schema.PROCESSED_DIR / f"{NAME}.csv", len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
