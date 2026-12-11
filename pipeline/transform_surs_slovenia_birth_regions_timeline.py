"""Slovenia, SURS population by country of birth per statistical region (SiStat 05E4021S; register-based censuses
2011, 2015 and 2018) -> common format, for the timeline (QUESTIONS.md Q84, Q125).

Reads   data/raw/eslovenia/surs_birth_regions_timeline/05E4021S.{en,sl}.json  (download_surs_birth_regions_timeline.py)
Writes  data/processed/slovenija_surs_birth_regions_timeline.csv and the .labels_en.json sidecar

Variable `country_of_birth` (SURS "country of first residence" = country of the mother's residence at birth, SURS's
definition of country of birth; see SOURCE.md). Whole population of each region, Slovenian-born included: the
leaves Slovenia, the five former Yugoslav countries outside the EU, EU countries, other European countries and other
countries are a partition of the total (checked in every region and year). In 2011 the group "former Yugoslav
countries" still holds Croatia (EU member from 2013), so its five countries do not add up to it: that year the group
itself is the category (Slovenia + former Yugoslav countries + EU + other European + other = total, checked); from
2015 the five countries add up to the group exactly (checked) and replace it. Categories: the Slovenian label as published without its outline number
("2.1.1 Bosna in Hercegovina" -> "Bosna in Hercegovina"); SURS's English label of the same code -> sidecar.

Years: every year of the table before 2021 (2021 is on the map from the Census 2021 hub with every country, and is
not duplicated); Slovenia as a whole only in 2015 and 2018 (2011: the Eurostat timeline, with every country). Levels: Slovenia (NUTS 0) and the 12 statistical regions (NUTS 3, matched by name to the NUTS 2024
catalogue; regions checked to add up to Slovenia). SURS changed the statistical regions in 2015; a region of 2011
is kept only when its published total equals the population on 1 January 2011 of today's municipalities of that
NUTS 3 unit (05C4004S, as transform_surs_slovenia_timeline.py); otherwise it goes on its historic unit (SIHIST,
statistical regions before 2015, pipeline/historic_members_si.py; user decision 2026-12-10) when its total equals
the population on the same date of that unit's municipalities; every region must be one or the other (checked).
Every other region of the catalogue at the levels used (NUTS 2024 and SIHIST): explicit 'no data'.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_surs_slovenia_timeline as tl  # noqa: E402
import historic_members_si as hist  # noqa: E402

SOURCE_ID = "eslovenia/surs_birth_regions_timeline"
RAW = schema.RAW_DIR / "eslovenia" / "surs_birth_regions_timeline"
OUT = schema.PROCESSED_DIR / "slovenija_surs_birth_regions_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "slovenija_surs_birth_regions_timeline.labels_en.json"
TABLE = "05E4021S"
LAYER, VARIABLE = "culture", "country_of_birth"
VERSION = "NUTS2024"
REGION_DIM, GROUP_DIM, YEAR_DIM = "STATISTIČNA REGIJA", "DRŽAVA PRVEGA PREBIVALIŠČA", "LETO"
TOTAL, FOREIGN, YUGOSLAV = "0", "9", "1100"
YUGOSLAV_LEAVES = ("070", "499", "901", "807", "688")
COUNTRY = "0"
LAST_YEAR = 2021          # on the map from the Census 2021 hub
NATIONAL_ELSEWHERE = {2011}  # Slovenia as a whole that year: Eurostat migr_pop3ctb timeline (every country)
OUTLINE = re.compile(r"^\d+(\.\d+)*\s+")
# SURS writes the English group names in capitals; shown in sentence case (display only, the category keeps the
# Slovenian label as published).
EN_CASE = {"FORMER YUGOSLAV COUNTRIES": "Former Yugoslav countries", "EU COUNTRIES": "EU countries",
           "OTHER EUROPEAN COUNTRIES": "Other European countries", "OTHER COUNTRIES": "Other countries"}


def read(lang: str) -> dict:
    return json.loads((RAW / f"{TABLE}.{lang}.json").read_bytes().decode("utf-8-sig"))


def label(text: str) -> str:
    return OUTLINE.sub("", text).strip()


def cube() -> tuple[dict, dict, list[int], dict]:
    sl, en = read("sl"), read("en")
    if sl["value"] != en["value"]:
        raise ValueError("en and sl extracts differ")
    ids, size = sl["id"], sl["size"]
    for k, n in zip(ids, size):
        if k not in (REGION_DIM, GROUP_DIM, YEAR_DIM) and n != 1:
            raise ValueError(f"dimension {k} has {n} values")
    cat = {k: sl["dimension"][k]["category"] for k in ids}
    groups_en = en["dimension"][GROUP_DIM]["category"]["label"]
    if list(groups_en) != list(cat[GROUP_DIM]["label"]):
        raise ValueError("English and Slovenian group codes differ")
    groups = {c: (label(cat[GROUP_DIM]["label"][c]), label(groups_en[c])) for c in cat[GROUP_DIM]["label"]}
    strides = {k: 1 for k in ids}
    for i in range(len(ids) - 2, -1, -1):
        strides[ids[i]] = strides[ids[i + 1]] * size[i + 1]
    values = {}
    for y, yi in cat[YEAR_DIM]["index"].items():
        for r, ri in cat[REGION_DIM]["index"].items():
            for g, gi in cat[GROUP_DIM]["index"].items():
                v = sl["value"][yi * strides[YEAR_DIM] + ri * strides[REGION_DIM] + gi * strides[GROUP_DIM]]
                if v is None:
                    raise ValueError(f"missing value {y} {r} {g}")
                values[(int(y), r, g)] = int(v)
    return cat[REGION_DIM]["label"], groups, sorted(int(y) for y in cat[YEAR_DIM]["index"]), values


def current_totals(year: int) -> dict[str, int]:
    """{NUTS 3 id: population on 1 January `year` of today's municipalities of the unit} (05C4004S)."""
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("SI_")]
    nuts3 = dict(zip(lau["lau_id"].str[3:], lau["nuts3"]))
    out: dict[str, int] = {}
    for code, v in tl.population("05C4004S", year, "OBČINE").items():
        if code != tl.COUNTRY:
            out[nuts3[code]] = out.get(nuts3[code], 0) + v
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / (VERSION + ".regions.csv"), dtype=str, keep_default_na=False)
    regions, groups, years, values = cube()
    fine = ["705", *YUGOSLAV_LEAVES, "1200", "1300", "4"]
    coarse = ["705", YUGOSLAV, "1200", "1300", "4"]
    if set(groups) != set(fine) | {TOTAL, FOREIGN, YUGOSLAV}:
        raise ValueError(f"unexpected groups: {sorted(groups)}")
    cat = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("SI")]
    by_name = dict(zip(cat["name"], cat["region_id"]))
    rows = []
    used: set[str] = set()
    hist_cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{hist.VERSION}.regions.csv", dtype=str)
    for year in years:
        yu_split = all(sum(values[(year, r, g)] for g in YUGOSLAV_LEAVES) == values[(year, r, YUGOSLAV)] for r in regions)
        if year >= tl.REGIONS_FROM and not yu_split:
            raise ValueError(f"{year}: former Yugoslav countries do not add up to their group")
        leaves = fine if yu_split else coarse
        for r in regions:
            v = lambda g: values[(year, r, g)]  # noqa: E731
            if sum(v(g) for g in leaves) != v(TOTAL) or v(TOTAL) - v("705") != v(FOREIGN):
                raise ValueError(f"{year} region {r}: groups do not add up")
        for g in groups:
            if sum(values[(year, r, g)] for r in regions if r != COUNTRY) != values[(year, COUNTRY, g)]:
                raise ValueError(f"{year} group {g}: regions do not add up to Slovenia")
        if year >= LAST_YEAR:
            continue
        used |= set(leaves)
        national = {} if year in NATIONAL_ELSEWHERE else {"SI": {g: values[(year, COUNTRY, g)] for g in leaves}}
        series = {"NUTS0": national, "NUTS3": {}}
        hist_series: dict[str, dict] = {}
        check = current_totals(year) if year < tl.REGIONS_FROM else None
        others = {}
        for r, name in regions.items():
            if r == COUNTRY:
                continue
            rid = by_name[tl.ALIASES.get(name, name)]
            if check is not None and check[rid] != values[(year, r, TOTAL)]:
                others[r] = values[(year, r, TOTAL)]
                continue
            series["NUTS3"][rid] = {g: values[(year, r, g)] for g in leaves}
        if others:
            found = hist.match(others, tl.population("05C4004S", year, "OBČINE"))
            if set(found) != set(others):
                raise ValueError(f"{year}: regions neither today's nor historic: {sorted(set(others) - set(found))}")
            hist_series = {u: {g: values[(year, r, g)] for g in leaves} for r, u in found.items()}
        for rid, s in hist_series.items():
            total = sum(s.values())
            rows += [dict(region_id=rid, level="NUTS3", boundary_version=hist.VERSION, year=year, layer=LAYER,
                          variable=VARIABLE, category=groups[g][0], value=float(n), share=n / total,
                          source_id=SOURCE_ID) for g, n in s.items() if n > 0]
        rows += [dict(region_id=rid, level="NUTS3", boundary_version=hist.VERSION, year=year, layer=LAYER,
                      variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in hist_cat.loc[hist_cat["level"] == "NUTS3", "region_id"] if rid not in hist_series]
        if year >= tl.REGIONS_FROM and set(series["NUTS3"]) != set(by_name.values()):
            raise ValueError(f"{year}: regions differ from the catalogue")
        for level, regs in series.items():
            for rid, s in regs.items():
                total = sum(s.values())
                rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                              variable=VARIABLE, category=groups[g][0], value=float(n), share=n / total,
                              source_id=SOURCE_ID) for g, n in s.items() if n > 0]
            rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                          variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID) for rid in nuts.loc[nuts["level"] == level, "region_id"]
                     if rid not in regs]
    labels = {VARIABLE: {groups[g][0]: EN_CASE.get(groups[g][1], groups[g][1]) for g in groups if g in used}}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False, encoding="utf-8")
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions with data", d.groupby(["year", "level"])["region_id"].nunique().to_dict())
    print(d[d["region_id"].isin(["SI", "SI041"])][["year", "region_id", "category", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
