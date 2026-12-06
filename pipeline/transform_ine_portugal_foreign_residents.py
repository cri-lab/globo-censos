"""Portugal, INE foreign population with legal status of residence by place of residence and nationality (indicator
0013219, 31 December of the newest year; download_ine_portugal_foreign_residents.py) -> common format.

Reads   data/raw/portugal/ine_foreign_residents/0013219.{PT,EN,meta.PT,meta.EN}.json
Writes  <out-dir>/portugal_ine_foreign_residents.parquet and the .labels_en.json sidecar (default data/processed)

Newest official nationality figures below the national level for Portugal (QUESTIONS.md Q58): FOREIGN RESIDENTS
ONLY (foreign citizens with a valid residence title, AIMA/SEF records compiled by INE), variable
`residence_permit_citizenship_country` (the mode of Poland's permit holders), base = the foreign residents total published by INE for each region, labelled as such
in the web. Portuguese citizens are not in this table and are never derived from another source (Q58.3).

Categories: the 11 nationalities published by name and "Outros países" (other countries), Portuguese label as
published (rule 3), INE's own English label of the same code -> sidecar. "Total" is not a category: the 12 categories
must add up exactly to it in every place of residence (checked; INE publishes every cell, nothing is confidential,
so no residual category is needed — if a future edition leaves cells blank, the difference to the published total
goes into NOT_PUBLISHED, never estimated). Categories with 0 residents are dropped.

Geography: INE's place codes are hierarchical — NUTS 2 = 2 digits ("11" -> PT11), NUTS 3 = 3 digits ("111" ->
PT111), municipality = NUTS 3 code + 4-digit municipality code ("1111601"). The NUTS 0, NUTS 2 and NUTS 3 figures are
INE's own published figures (not sums), matched to the NUTS 2024 catalogue (all 9 NUTS 2 and 26 NUTS 3 checked present);
the municipalities are checked to add up to their NUTS 3 region and the regions to Portugal. The 308 municipalities
are written on the concelho geometry PTCON2024 (dissolved from the LAU 2024 civil parishes,
transform_boundaries_portugal_concelhos.py; QUESTIONS.md Q105.1): region_id `PT_<DICO>`, DICO = the last four digits
of INE's 7-digit code, level `municipality` (every PTCON2024 unit checked present). Every other region of the NUTS
2024 catalogue at those levels gets an explicit 'no data'.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "portugal/ine_foreign_residents"
RAW = schema.RAW_DIR / "portugal" / "ine_foreign_residents"
NAME = "portugal_ine_foreign_residents"
VARCD = "0013219"
MUNI_VERSION = "PTCON2024"   # concelhos dissolved from the LAU 2024 civil parishes (Q105.1)
LAYER, VARIABLE = "culture", "residence_permit_citizenship_country"
SHORT_EN = {"United Kingdom of Great Britain and Northern Ireland (the)": "United Kingdom",
            "Moldova (the Republic of)": "Moldova", "Sao Tome and Principe": "São Tomé and Príncipe"}
VERSION = "NUTS2024"
TOTAL = "T"
NOT_PUBLISHED = "Not published (total minus the published nationalities)"
LEVEL_BY_CODE_LENGTH = {2: "NUTS2", 3: "NUTS3"}   # "PT" is NUTS 0; 1 digit = NUTS 1 (not used); 7 = municipality


def have_raw() -> bool:
    return all((RAW / f"{VARCD}.{s}.json").is_file() for s in ("PT", "EN"))


def edition(lang: str) -> tuple[int, pd.DataFrame]:
    j = json.loads((RAW / f"{VARCD}.{lang}.json").read_text(encoding="utf-8"))[0]
    (year,) = j["Dados"].keys()
    df = pd.DataFrame(j["Dados"][year])
    df["valor"] = pd.to_numeric(df.get("valor"), errors="coerce")
    return int(year), df


def transform() -> tuple[pd.DataFrame, dict]:
    year, pt = edition("PT")
    year_en, en = edition("EN")
    if year != year_en:
        raise ValueError("the Portuguese and English editions give different years")
    key = ["geocod", "dim_3"]
    both = pt.merge(en, on=key, suffixes=("", "_en"), how="outer", validate="one_to_one")
    if both["valor"].isna().ne(both["valor_en"].isna()).any() or \
            (both["valor"].fillna(-1) != both["valor_en"].fillna(-1)).any():
        raise ValueError("the Portuguese and English editions differ")
    pt_label = dict(zip(pt["dim_3"], pt["dim_3_t"].str.strip()))
    en_label = dict(zip(en["dim_3"], en["dim_3_t"].str.strip()))
    if len(set(pt_label)) != len(set(pt_label.values())):
        raise ValueError("two codes share a Portuguese label")

    wide = pt.pivot(index="geocod", columns="dim_3", values="valor")
    if TOTAL not in wide.columns or wide[TOTAL].isna().any():
        raise ValueError("a place of residence has no published total")
    cats = [c for c in wide.columns if c != TOTAL]
    published = wide[cats].sum(axis=1, min_count=0)
    gap = wide[TOTAL] - published
    if (gap < -0.5).any():
        raise ValueError(f"nationalities exceed the total in {list(gap[gap < -0.5].index[:5])}")
    if (gap.abs() > 0.5).any() and not wide[cats].isna().any().any():
        raise ValueError(f"nationalities do not add up to the total in {list(gap[gap.abs() > 0.5].index[:5])}")
    wide[NOT_PUBLISHED] = gap.where(wide[cats].isna().any(axis=1), 0.0)
    leaves = cats + [NOT_PUBLISHED]
    label = {**pt_label, NOT_PUBLISHED: NOT_PUBLISHED}

    # hierarchy checks: municipalities -> NUTS 3 -> NUTS 2 -> Portugal (complete cells only)
    codes = [c for c in wide.index if c != "PT"]
    munis = [c for c in codes if len(c) == 7]
    n3 = [c for c in codes if len(c) == 3]
    n2 = [c for c in codes if len(c) == 2]
    if len(munis) != 308:
        raise ValueError(f"{len(munis)} municipalities, expected 308")
    if not wide[cats].isna().any().any():
        for parents, children, plen in ((n3, munis, 3), (n2, n3, 2), (["PT"], n2, None)):
            sums = wide.loc[children, cats].groupby([c[:plen] if plen else "PT" for c in children]).sum()
            diff = (sums - wide.loc[parents, cats]).abs().max().max()
            if sorted(sums.index) != sorted(parents) or diff > 0.5:
                raise ValueError(f"children do not add up to their parents ({parents[:3]}...): {diff}")

    nuts = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str, keep_default_na=False)
    nuts = nuts[nuts["boundary_version"] == VERSION]
    series = {"NUTS0": {"PT": wide.loc["PT"]}}
    for code in n2 + n3:
        series.setdefault(LEVEL_BY_CODE_LENGTH[len(code)], {})["PT" + code] = wide.loc[code]
    concelhos = set(pd.read_csv(schema.BOUNDARIES_DIR / f"{MUNI_VERSION}.regions.csv", dtype=str)["region_id"])
    muni_rows = {f"PT_{c[3:]}": wide.loc[c] for c in munis}
    if set(muni_rows) != concelhos:
        raise ValueError(f"municipalities differ from {MUNI_VERSION}: {sorted(set(muni_rows) ^ concelhos)[:5]}")
    rows = []
    for rid, s in sorted(muni_rows.items()):
        total = float(s[TOTAL])
        rows += [dict(region_id=rid, level="municipality", boundary_version=MUNI_VERSION, year=year, layer=LAYER,
                      variable=VARIABLE, category=label[c], value=float(s[c]), share=float(s[c]) / total,
                      source_id=SOURCE_ID) for c in leaves if pd.notna(s[c]) and s[c] > 0]
    for level, regions in series.items():
        valid = set(nuts.loc[nuts["level"] == level, "region_id"])
        expected = {r for r in valid if r.startswith("PT")}
        if set(regions) != expected:
            raise ValueError(f"{level}: INE regions {sorted(set(regions) ^ expected)} differ from the catalogue")
        for rid, s in regions.items():
            total = float(s[TOTAL])
            rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                          variable=VARIABLE, category=label[c], value=float(s[c]), share=float(s[c]) / total,
                          source_id=SOURCE_ID) for c in leaves if pd.notna(s[c]) and s[c] > 0]
        rows += [dict(region_id=rid, level=level, boundary_version=VERSION, year=year, layer=LAYER,
                      variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                      source_id=SOURCE_ID) for rid in sorted(valid - set(regions))]
    used = set(pd.DataFrame(rows)["category"])
    labels = {VARIABLE: {pt_label[c]: en_label[c] for c in cats if pt_label[c] in used}}
    for k, v in labels[VARIABLE].items():
        labels[VARIABLE][k] = SHORT_EN.get(v, v)
    if NOT_PUBLISHED in used:
        labels[VARIABLE][NOT_PUBLISHED] = NOT_PUBLISHED
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    df, labels = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"{NAME}.parquet"
    df.to_parquet(out, index=False)
    (args.out_dir / f"{NAME}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows; year", sorted(df["year"].unique()), "; regions with data by level",
          d.groupby("level")["region_id"].nunique().to_dict())
    print(d[d["region_id"] == "PT"][["category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
