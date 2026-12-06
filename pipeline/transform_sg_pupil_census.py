"""Scotland, Scottish Government pupil census (September 2025): pupils by ethnicity group -> common format
(QUESTIONS.md Q83: the "pupils only" variant of the UK ethnicity mode, next to England's DfE school census).

Reads   data/raw/uk/sg_pupil_census/pupil_census_supplementary_statistics_<year>.xlsx (download_sg_pupil_census.py)
Writes  data/processed/uk_sg_pupil_census.csv

  culture/ethnicity_pupils   Table 5.7a-d, column <year>: "White - British", "White - Other", "Minority ethnic",
                             "Not known/not disclosed" (the four groups the Scottish Government publishes by local
                             authority, as published; Note 1: White - British = White - Scottish + White - Other
                             British; White - Other = White - Other, Gypsy/Traveller, Irish, Polish; Minority ethnic
                             = all other known groups), plus "Not published (suppressed)".
  language/first_language_pupils   Table 5.8a (QUESTIONS.md Q87 = A, answered 2026-12-06): the one published count,
                             pupils whose main home language is neither English, Gaelic, Scots, Doric nor Sign
                             Language (column header as published), and its complement over the same Table 5.2a
                             total, "Other pupils (total minus the above)" (English, Gaelic, Scots, Doric, Sign
                             Language or not known). The "top five languages" column has no figures: not written.

Base: all pupils of the area, Table 5.2a column <year> (same publication, same pupils). Each local authority's four
published groups add up exactly to that total (checked) except where the Scottish Government suppresses cells
("c": 1-4 pupils, or a value that would reveal one; 9 authorities in 2025, mostly from special-school pupils). There
the suppressed cells are not estimated: their pupils are one category, "Not published (suppressed)" = published
total - published groups (the same treatment as the suppressed APS estimates, Q83/Q62).

Geography, as published: the 32 council areas (UKLAD2023 S12..., matched by name; local-authority rows exclude the
grant-aided schools) and Scotland (UKITL2021 TLM, the "Scotland" row, grant-aided schools included). Main home
language (Table 5.8) gives only the count of pupils whose language is none of English, Gaelic, Scots, Doric or
Sign Language: written with its complement (Q87 = A, see above), same areas and same base as the ethnicity.

Nation level (QUESTIONS.md Q122, uk_nation.py): the Scotland (TLM) ITL1 rows, already the published whole-nation
figures, re-coded to the ONS country code (UKCTRY2023 / nation); the other nations -> 'no data'.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import uk_nation  # noqa: E402

SOURCE_ID = "uk/sg_pupil_census"
YEAR = 2025
RAW = schema.RAW_DIR / "uk" / "sg_pupil_census" / f"pupil_census_supplementary_statistics_{YEAR}.xlsx"
OUT = schema.PROCESSED_DIR / "uk_sg_pupil_census.csv"
LAD = ("UKLAD2023", "local_authority")
ITL = ("UKITL2021", "ITL1")
SCOTLAND_ITL1 = "TLM"
SUPPRESSED = "Not published (suppressed)"
# Table 5.7 sub-tables -> category as published (the sub-table titles name the group)
GROUPS = {"5.7a": "White - British", "5.7b": "White - Other", "5.7c": "Minority ethnic",
          "5.7d": "Not known/not disclosed"}


def norm(name: str) -> str:
    return re.sub(r"\s+", " ", str(name).replace("&", "and")).strip().lower()


def sub_tables(ws) -> dict[str, dict[str, object]]:
    """{'5.7a': {area: value in column YEAR}, ...} for the sub-tables of a worksheet ('Table 5.7a: ...' titles)."""
    out: dict[str, dict[str, object]] = {}
    current, col = None, None
    for row in ws.iter_rows(values_only=True):
        first = row[0]
        if isinstance(first, str) and (m := re.match(r"Table (\d+\.\d+[a-z]):", first.strip())):
            current, col = m.group(1), None
            out[current] = {}
            continue
        if current is None or first is None:
            continue
        if norm(first) == "local authority":
            heads = [re.sub(r"\s*\[.*?\]", "", str(c)).strip() if c is not None else "" for c in row]
            col = heads.index(str(YEAR)) if str(YEAR) in heads else None
            continue
        if col is not None:
            out[current][norm(first)] = row[col]
    return out


def read() -> tuple[pd.DataFrame, pd.Series]:
    wb = openpyxl.load_workbook(RAW, read_only=True, data_only=True)
    eth = sub_tables(wb["Table 5.7"])
    tot = sub_tables(wb["Table 5.2"])["5.2a"]
    title = {k: next(r[0] for r in wb["Table 5.7"].iter_rows(values_only=True)
                     if isinstance(r[0], str) and r[0].startswith(f"Table {k}:")) for k in GROUPS}
    for k, cat in GROUPS.items():            # the sub-table title names the published group
        words = {"5.7a": "White - British", "5.7b": "White - Other", "5.7c": "Minority ethnic",
                 "5.7d": "not known/not disclosed"}[k]
        if words.lower() not in title[k].lower() or str(YEAR) not in title[k]:
            raise ValueError(f"Table {k} title changed: {title[k]!r}")
    rows = []
    for k, cat in GROUPS.items():
        for area, v in eth[k].items():
            rows.append((area, cat, v))
    d = pd.DataFrame(rows, columns=["area", "category", "raw"])
    total = pd.Series({a: float(v) for a, v in tot.items() if isinstance(v, (int, float))})
    return d, total


OTHER_LANGUAGE = "Pupils whose main home language is neither English, Gaelic, Scots, Doric nor Sign Language"
REST_LANGUAGE = "Other pupils (total minus the above)"


def language(total: pd.Series, codes: dict[str, str]) -> pd.DataFrame:
    """Table 5.8a: the published count and its complement over the Table 5.2a total, per area of `codes`."""
    wb = openpyxl.load_workbook(RAW, read_only=True, data_only=True)
    ws = wb["Table 5.8"]
    title = next(r[0] for r in ws.iter_rows(values_only=True) if isinstance(r[0], str) and r[0].startswith("Table 5.8a:"))
    if str(YEAR) not in title:
        raise ValueError(f"Table 5.8a title changed: {title!r}")
    other, header = {}, None
    for row in ws.iter_rows(values_only=True):
        if row[0] is None:
            continue
        if norm(row[0]) == "local authority":
            header = row
            if re.sub(r"\s+", " ", str(row[1])).strip() != OTHER_LANGUAGE:
                raise ValueError(f"Table 5.8a column changed: {row[1]!r}")
            continue
        if header is not None and norm(row[0]) in codes:
            if not isinstance(row[1], (int, float)):
                raise ValueError(f"Table 5.8a {row[0]!r}: unexpected {row[1]!r}")
            other[norm(row[0])] = float(row[1])
    if set(other) != set(codes):
        raise ValueError(f"areas missing from Table 5.8a: {sorted(set(codes) - set(other))}")
    rows = []
    for area, v in other.items():
        t = total[area]
        if not 0 <= v <= t:
            raise ValueError(f"{area}: {v} pupils out of {t}")
        rows += [dict(area=area, category=OTHER_LANGUAGE, value=v, share=v / t),
                 dict(area=area, category=REST_LANGUAGE, value=t - v, share=(t - v) / t)]
    return pd.DataFrame(rows)


def transform() -> pd.DataFrame:
    d, total = read()
    lad = pd.read_csv(schema.BOUNDARIES_DIR / f"{LAD[0]}.regions.csv", dtype=str, keep_default_na=False)
    lad = lad[lad["region_id"].str.startswith("S12")]
    codes = {norm(n): c for n, c in zip(lad["name"], lad["region_id"])}
    codes["scotland"] = SCOTLAND_ITL1
    d = d[d["area"].isin(codes)].copy()
    if set(d["area"]) != set(codes):
        raise ValueError(f"areas missing from Table 5.7: {sorted(set(codes) - set(d['area']))}")
    bad = d[~d["raw"].apply(lambda v: isinstance(v, (int, float)) or v == "c")]
    if not bad.empty:
        raise ValueError(f"unexpected cells in Table 5.7: {bad.head().to_dict('records')}")
    if (d[d["area"] == "scotland"]["raw"] == "c").any():
        raise ValueError("suppressed cells in the Scotland row")
    pub = d[d["raw"] != "c"].copy()
    pub["value"] = pub["raw"].astype(float)
    sums = pub.groupby("area")["value"].sum()
    has_c = set(d[d["raw"] == "c"]["area"])
    rows = [pub[["area", "category", "value"]]]
    for area in codes:
        t = total.get(area)
        if t is None or t <= 0:
            raise ValueError(f"no pupil total for {area!r} in Table 5.2a")
        gap = t - sums[area]
        if area in has_c:
            if gap <= 0:
                raise ValueError(f"{area}: suppressed cells but published groups reach the total ({gap})")
            rows.append(pd.DataFrame([dict(area=area, category=SUPPRESSED, value=gap)]))
        elif gap != 0:
            raise ValueError(f"{area}: groups {sums[area]} != published total {t}")
    out = pd.concat(rows, ignore_index=True)
    out["share"] = out["value"] / out["area"].map(total)
    out["layer"], out["variable"] = "culture", "ethnicity_pupils"
    lang = language(total, codes).assign(layer="language", variable="first_language_pupils")
    out = pd.concat([out, lang[lang["value"] > 0]], ignore_index=True)
    out["region_id"] = out["area"].map(codes)
    scot = out["region_id"] == SCOTLAND_ITL1
    out["boundary_version"] = [ITL[0] if s else LAD[0] for s in scot]
    out["level"] = [ITL[1] if s else LAD[1] for s in scot]
    df = pd.DataFrame(dict(region_id=out["region_id"], level=out["level"], boundary_version=out["boundary_version"],
                           year=YEAR, layer=out["layer"], variable=out["variable"], category=out["category"],
                           value=out["value"], share=out["share"], source_id=SOURCE_ID))
    # Every other area of both geometries (England, Wales, Northern Ireland) is explicitly 'no data' for this source.
    fill = []
    for layer, variable in (("culture", "ethnicity_pupils"), ("language", "first_language_pupils")):
        for boundary, level in (LAD, ITL):
            known = pd.read_csv(schema.BOUNDARIES_DIR / f"{boundary}.regions.csv", dtype=str)["region_id"]
            have = df[(df["boundary_version"] == boundary) & (df["variable"] == variable)]["region_id"]
            missing = sorted(set(known) - set(have))
            fill.append(pd.DataFrame(dict(region_id=missing, level=level, boundary_version=boundary, year=YEAR,
                                          layer=layer, variable=variable, category=schema.NO_DATA_CATEGORY,
                                          value=None, share=None, source_id=SOURCE_ID)))
    df = pd.concat([df, *fill], ignore_index=True)
    df = schema.coerce(df.sort_values(["boundary_version", "region_id", "category"])[schema.COLUMNS])
    return pd.concat([df, uk_nation.nation_rows(df)], ignore_index=True)


def main() -> int:
    df = transform()
    df.to_csv(OUT, index=False)
    print(OUT, len(df), "rows;", df["region_id"].nunique(), "areas;",
          int((df["category"] == SUPPRESSED).sum()), "with suppressed cells")
    return 0


if __name__ == "__main__":
    sys.exit(main())
