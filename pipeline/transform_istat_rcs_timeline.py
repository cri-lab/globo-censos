"""Italy, ISTAT RCS older years (download_istat_rcs_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/italia/istat_rcs_timeline/<year>/Dati_RCS_{cittadinanza,nascita}_<year>.zip,
        <year>/situas_paesi_esteri_<year>.json and situas_variazioni_comuni.json
Writes  data/processed/italia_istat_rcs_timeline.parquet and the .labels_en.json sidecar

Same files, categories, checks and labels as transform_istat_rcs.py (whole resident population on 1 January by single
citizenship and by single country of birth), one block per year. Each year is published in the municipalities and
provinces of that year, while the map uses LAU 2024 and NUTS 2024, so only units whose territory did not change are
kept (never split or reassigned). From ISTAT's list of changes (SITUAS report 129), every change effective between
1 January of the year and 1 January 2024 (both included, to be safe) except a plain change of name:
  LAU    every municipality named in such a change (as itself or as the related municipality: extinctions, creations,
         mergers, transfers of territory, changes of province, renumbering) gets 'no data' for that year; the others
         keep their code and territory and are matched by code to LAU 2024.
  NUTS 3 a province named in a change between two provinces (change of province, transfer of territory or merger
         across provinces) gets 'no data'; the others are the published province rows, matched one to one to NUTS
         2024 as in the base transform (e.g. the Sardinian provinces before the 2016 reform are left out of 2006 and
         2011, Pesaro e Urbino and Rimini out of 2021: Montecopiolo and Sassofeltrio changed province in June 2021).
  NUTS 2 the sum of its NUTS 3 units, only when all of them are kept.
  NUTS 0 the published "IT" row (the country did not change).
English labels: SITUAS names valid on 1 January of the year; a code not yet in that list (2006: Serbia, Montenegro
and Kosovo, which the RCS series already gives under their later codes) takes the name of the newest list
(../istat_rcs/), since an ISTAT country code always means the same country.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_istat_rcs as base  # noqa: E402

SOURCE_ID = "italia/istat_rcs_timeline"
RAW = schema.RAW_DIR / "italia" / "istat_rcs_timeline"
OUT = schema.PROCESSED_DIR / "italia_istat_rcs_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "italia_istat_rcs_timeline.labels_en.json"
# Every year from 2002 is ~70 MB: written as two files (years before SPLIT_YEAR, and from it) so that none exceeds
# GitHub's 50 MB recommendation; same source, disjoint years, each with its own labels sidecar.
SPLIT_YEAR = 2014
OUT_LATE = schema.PROCESSED_DIR / f"italia_istat_rcs_timeline_{SPLIT_YEAR}.parquet"
LAU_DATE = "2024-01-01"
NAME_CHANGE = "CD-"
newest_names: dict[int, str] = {}


def changes() -> pd.DataFrame:
    js = json.loads((RAW / "situas_variazioni_comuni.json").read_text(encoding="utf-8"))
    df = pd.DataFrame(js["body"])
    df["date"] = df["DATA_INIZIO_AMMINISTRATIVA"].str[:10]
    return df[~df["DESC_COD_VARIAZIONE"].str.startswith(NAME_CHANGE)]


def changed_units(ch: pd.DataFrame, year: int) -> tuple[set[str], set[str]]:
    """(municipality codes, province codes) whose territory may differ between 1 Jan `year` and the LAU 2024 date."""
    w = ch[(ch["date"] >= f"{year}-01-01") & (ch["date"] <= LAU_DATE)]
    munis = set(w["PRO_COM_T"]) | set(w["PRO_COM_T_REL"])
    across = w[w["COD_UTS"] != w["COD_UTS_REL"]]
    provs = set(across["COD_UTS"]) | set(across["COD_UTS_REL"])
    return munis, provs


def transform_year(year: int, ch: pd.DataFrame, lau: pd.DataFrame, cat: pd.DataFrame) -> tuple[list[dict], dict, dict]:
    en = {**newest_names, **base.english_names(year)}
    munis_changed, provs_changed = changed_units(ch, year)
    prov_nuts3 = lau.drop_duplicates("prov").set_index("prov")["nuts3"]
    lau_ids = set(lau["muni"])
    rows, labels, info = [], {}, {}
    for kind, variable in base.KINDS.items():
        df = base.read_kind(kind, year)
        names = df.drop_duplicates("code").set_index("code")["name"]
        lab = {}
        for code, name in names.items():
            if code == base.STATELESS[0]:
                lab[name] = base.STATELESS[2]
            elif code in en:
                lab[name] = en[code]
            else:
                raise ValueError(f"{year} {kind}: country code {code} ({name}) not in SITUAS")
        labels[variable] = lab
        wide = df.pivot(index="territory", columns="code", values="value").fillna(0)
        base.check_sums(kind, wide)
        wide.columns = [names[c] for c in wide.columns]
        t = wide.index.to_series()
        prov = wide[(t.str.len() == 3) & t.isin(prov_nuts3.index) & ~t.isin(provs_changed)]
        n3 = prov.set_axis([prov_nuts3[p] for p in prov.index])
        all_n3 = pd.Series(prov_nuts3.values)
        complete = [n2 for n2, g in all_n3.groupby(all_n3.str[:4]) if set(g) <= set(n3.index)]
        n2 = n3.groupby(n3.index.str[:4]).sum().loc[complete]
        munis = [m for m in wide.index if len(m) == 6 and m in lau_ids and m not in munis_changed]
        series = [("NUTS0", "NUTS2024", {"IT": wide.loc["IT"]}), ("NUTS2", "NUTS2024", dict(n2.iterrows())),
                  ("NUTS3", "NUTS2024", dict(n3.iterrows())),
                  ("LAU", "LAU2024", {f"IT_{m}": wide.loc[m] for m in munis})]
        for level, bv, data in series:
            for rid, s in data.items():
                s = s[s > 0]
                tot = s.sum()
                rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=base.LAYER,
                              variable=variable, category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                         for c, v in s.items()]
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=base.LAYER,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                     if rid not in data]
        info[variable] = {lv: len(d) for lv, _, d in series}
    return rows, labels, info


def transform() -> tuple[pd.DataFrame, dict]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("IT_")].copy()
    lau["muni"] = lau["lau_id"].str[3:]
    lau["prov"] = lau["muni"].str[:3]
    if lau.groupby("prov")["nuts3"].nunique().max() != 1 or lau.groupby("nuts3")["prov"].nunique().max() != 1:
        raise ValueError("ISTAT provinces are not one NUTS 3 unit each")
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    ch = changes()
    global newest_names
    newest_names = base.english_names(base.newest_year())
    rows, labels = [], {}
    saved = base.RAW
    try:
        for folder in sorted(p for p in RAW.iterdir() if p.is_dir() and p.name.isdigit()):
            base.RAW = folder
            r, lab, info = transform_year(int(folder.name), ch, lau, cat)
            print(folder.name, info)
            rows += r
            for variable, names in lab.items():
                labels.setdefault(variable, {}).update(names)
    finally:
        base.RAW = saved
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    text = json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True)
    for out, part in ((OUT, df[df["year"] < SPLIT_YEAR]), (OUT_LATE, df[df["year"] >= SPLIT_YEAR])):
        part.to_parquet(out, index=False, compression="zstd")
        out.with_name(out.stem + ".labels_en.json").write_text(text, encoding="utf-8")
        print(out, len(part), "rows", f"{out.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
