"""Czechia, ČSÚ foreigners by kraj and citizenship (DataStat CIZ003, selection CIZ003T001) -> common format.

Reads   data/raw/cesko/czso_cizinci/CIZ003T001.json, cis3228_{cs,en}.csv and cis86_en.csv   (download_czso_cizinci.py)
Writes  data/processed/cesko_czso_cizinci.csv and the .labels_en.json sidecar

Newest official citizenship figures for Czechia (QUESTIONS.md Q55 answered by Q58): foreigners registered by the
Alien Police on the newest quarter-end date published (30 September 2026 at the 2026-12-08 download; year = the year of
that date). It replaces the yearly open dataset 290038 (31 December 2024), which ČSÚ discontinued in 2026. FOREIGN
RESIDENTS ONLY: variable `foreign_citizenship_country`, base = the foreign residents, labelled as such in the web;
Czech citizens are not in the dataset and are never derived from another source (Q58.3).

Levels: Czechia (NUTS 0, the published total, which includes the foreigners whose kraj is not stated, "Nezjištěno"),
the 14 kraje (published with their NUTS 3 2024 codes) and the 8 NUTS 2 units as exact sums of their kraje.

Categories: citizenship names as published by DataStat (Czech, rule 3), including "Bez státního občanství"
(stateless) and "Ostatní" (other); the subtotals "Cizinci celkem", "Celkem EU27" and "Ostatní země celkem" are not
categories. English names: the Eurostat CITIZEN label (the list downloaded with the Destatis source) of the ISO
alpha-2 code that the ČSÚ code list 3228 gives each citizenship code (`kod_sdmx`, joined on the numeric code; Eurostat
writes EL/UK for GR/GB); where it has no country code, its English edition; codes missing from 3228 take the English
edition of code list 86 (countries: Western Sahara); "Bez státního občanství" (998) is matched by name to 3228's
"bez státního občanství" (Stateless), and "Ostatní" (999, in no list) is translated "Other". Checked exactly: the citizenships add up to "Cizinci celkem" in every area, and the kraje plus "Nezjištěno"
add up to Czechia.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "cesko/czso_cizinci"
RAW = schema.RAW_DIR / "cesko" / "czso_cizinci"
OUT = schema.PROCESSED_DIR / "cesko_czso_cizinci.csv"
LABELS_OUT = schema.PROCESSED_DIR / "cesko_czso_cizinci.labels_en.json"
LAYER = "culture"
VARIABLE = "foreign_citizenship_country"
EUROSTAT_CITIZEN = schema.RAW_DIR / "deutschland" / "destatis_azr2025" / "eurostat_citizen_en.tsv"
EUROSTAT_CODE = {"GR": "EL", "GB": "UK"}


TOTAL, SUBTOTALS = "63", {"76", "77"}     # Cizinci celkem; Celkem EU27, Ostatní země celkem
UNKNOWN_KRAJ = "9"                          # Nezjištěno


def load() -> tuple[pd.DataFrame, int]:
    """Long table (citizenship code, name, area code, value) of the JSON-stat selection, and the reference year."""
    d = json.loads((RAW / "CIZ003T001.json").read_text(encoding="utf-8"))
    if d["id"] != ["IndicatorType", "CASQD", "STOBCAN5", "Uz02jk"] or d["size"][:2] != [1, 1]:
        raise ValueError(f"unexpected dimensions {d['id']} {d['size']}")
    (day,) = d["dimension"]["CASQD"]["category"]["index"]
    st, uz = d["dimension"]["STOBCAN5"]["category"], d["dimension"]["Uz02jk"]["category"]
    codes = sorted(st["index"], key=st["index"].get)
    areas = sorted(uz["index"], key=uz["index"].get)
    if len(d["value"]) != len(codes) * len(areas):
        raise ValueError("value array does not match the dimensions")
    rows = [(c, st["label"][c].strip(), a, d["value"][i * len(areas) + j])
            for i, c in enumerate(codes) for j, a in enumerate(areas)]
    df = pd.DataFrame(rows, columns=["code", "name", "area", "value"])
    df["value"] = pd.to_numeric(df["value"]).fillna(0)
    return df, int(day[:4])


def codelist(lang: str) -> dict[str, str]:
    c = pd.read_csv(RAW / f"cis3228_{lang}.csv", dtype=str, keep_default_na=False, encoding="utf-8")
    return dict(zip(c["chodnota"], c["zkrtext"]))


def english() -> tuple[dict[str, str], dict[str, str]]:
    """({numeric code: English name}, {lower-case Czech name: English name}) from code list 3228 (the Eurostat
    CITIZEN label of its ISO alpha-2 code, else the ČSÚ English edition), completed by code list 86 (countries)."""
    eu = pd.read_csv(EUROSTAT_CITIZEN, sep="	", header=None, dtype=str, keep_default_na=False, names=["code", "label"])
    eu = dict(zip(eu["code"], eu["label"]))
    c = pd.read_csv(RAW / "cis3228_en.csv", dtype=str, keep_default_na=False, encoding="utf-8")
    by_code: dict[str, str] = {}
    for code, iso, own in zip(c["chodnota"], c["kod_sdmx"], c["zkrtext"]):
        iso = EUROSTAT_CODE.get(iso, iso)
        by_code[str(int(code))] = eu[iso] if len(iso) == 2 and iso in eu else own
    c86 = pd.read_csv(RAW / "cis86_en.csv", dtype=str, keep_default_na=False, encoding="utf-8")
    for code, own in zip(c86["chodnota"], c86["zkrtext"]):
        by_code.setdefault(str(int(code)), own)
    cs = pd.read_csv(RAW / "cis3228_cs.csv", dtype=str, keep_default_na=False, encoding="utf-8")
    by_name = {n.strip().lower(): by_code[str(int(k))] for k, n in zip(cs["chodnota"], cs["zkrtext"])}
    return by_code, by_name


# The one category with no English name in any ČSÚ code list; an obvious translation.
OBVIOUS = {"Ostatní": "Other"}


def transform() -> tuple[pd.DataFrame, dict]:
    d, year = load()
    en, en_by_name = english()
    cats = d[~d["code"].isin({TOTAL, *SUBTOTALS})]
    names = cats.drop_duplicates("code").set_index("code")["name"]
    if names.duplicated().any():
        raise ValueError("two codes share one name")
    # the code lists write the numeric codes without leading zeros; codes in no list (998 stateless, 999 other) are
    # matched by their Czech name in list 3228, or take the obvious translation
    labels = {}
    for c in names.index:
        n = names[c]
        labels[n] = en.get(str(int(c))) or en_by_name.get(n.lower()) or OBVIOUS.get(n, "")
    if any(not v for v in labels.values()):
        raise ValueError("citizenship without English name")

    by_area = cats.pivot_table(index="area", columns="code", values="value", aggfunc="sum", fill_value=0)
    tot = d[d["code"] == TOTAL].set_index("area")["value"]
    if ((by_area.sum(axis=1) - tot.reindex(by_area.index)).abs() > 0).any():
        raise ValueError("citizenships do not add up to the published totals")
    kraje = [a for a in by_area.index if a.startswith("CZ0")]
    if (by_area.loc[kraje + [UNKNOWN_KRAJ]].sum() != by_area.loc["CZ"]).any():
        raise ValueError("kraje plus 'not stated' do not add up to Czechia")

    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    n3 = set(nuts.loc[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("CZ"), "region_id"])
    if set(kraje) != n3:
        raise ValueError(f"kraje and NUTS 3 do not match: {sorted(set(kraje) ^ n3)}")
    series = {
        "NUTS0": {"CZ": by_area.loc["CZ"]},
        "NUTS3": {k: by_area.loc[k] for k in kraje},
        "NUTS2": {u: by_area.loc[[k for k in kraje if k[:4] == u]].sum() for u in sorted({k[:4] for k in kraje})},
    }
    n2 = set(nuts.loc[(nuts["level"] == "NUTS2") & nuts["region_id"].str.startswith("CZ"), "region_id"])
    if set(series["NUTS2"]) != n2:
        raise ValueError(f"NUTS 2 units differ: {sorted(series['NUTS2'])} / {sorted(n2)}")

    rows = []
    for level, regions in series.items():
        for rid, s in regions.items():
            s = s[s > 0]
            total = s.sum()
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=LAYER,
                          variable=VARIABLE, category=names[code], value=float(v), share=v / total,
                          source_id=SOURCE_ID) for code, v in s.items()]
        ids = nuts.loc[nuts["level"] == level, "region_id"]   # every other region of the catalogue: explicit no data
        rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=LAYER,
                      variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID) for rid in ids if rid not in regions]
    used = {r["category"] for r in rows} - {schema.NO_DATA_CATEGORY}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: {c: labels[c] for c in used}}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False, encoding="utf-8")
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; year", sorted(df["year"].unique()), "; regions by level",
          d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
          "; categories", d["category"].nunique())
    cz = d[d["region_id"] == "CZ"].nlargest(5, "value")
    print(cz[["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
