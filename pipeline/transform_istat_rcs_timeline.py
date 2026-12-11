"""Italy, ISTAT RCS older years (download_istat_rcs_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/italia/istat_rcs_timeline/<year>/Dati_RCS_{cittadinanza,nascita}_<year>.zip,
        <year>/situas_paesi_esteri_<year>.json and situas_variazioni_comuni.json
Writes  data/processed/italia_istat_rcs_timeline.parquet and the .labels_en.json sidecar

Same files, categories, checks and labels as transform_istat_rcs.py (whole resident population on 1 January by single
citizenship and by single country of birth), one block per year.

Geography. ISTAT republished the older years on a recent territory, not on the municipalities and provinces of each
year: the 2002-2020 files already have the 107 provinces of 2017-2025 (Monza e della Brianza, Fermo,
Barletta-Andria-Trani, Sud Sardegna...) and the municipalities valid on 1 January 2020 (plus Baranzate from 2004 and
Mappano from 2017, the years they were created, both inside one province); 2021-2024 are on the territory of their
own 1 January. So the published codes are followed forward from that date (1 January 2020 for 2002-2020, 1 January
of the year afterwards; the script fails if a code cannot be followed) through ISTAT's list of changes (SITUAS report
129) to LAU 2024, and compared with today's regions (istat_territory.py):
  NUTS 3 the published province rows. Every province lies in its NUTS 2024 region except, in 2002-2021, Pesaro e
         Urbino (ITI31) and Rimini (ITH59): Montecopiolo and Sassofeltrio moved from the first to the second in June
         2021. Measured with the same file's municipal totals they are 0.68-0.75 % of Pesaro e Urbino's people and
         0.72-0.86 % of Rimini's (under the 1 % of the user's rule): the figures are drawn on today's regions with a
         territory note (config/territory_notes/it.yaml; the script fails if a note is missing).
  NUTS 2 sums of the published provinces of each region (Marche ITI3 and Emilia-Romagna ITH5 with the same note,
         0.16-0.17 % and 0.05-0.06 % of their people).
  LAU    as before, from ISTAT's list of changes: every municipality named in a change (other than a plain change of
         name) between 1 January of the year and 1 January 2024 gets 'no data'; the others are matched by code to LAU
         2024 (never split or reassigned).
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
import istat_territory as itt  # noqa: E402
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
REPUBLISHED_UNTIL = 2020      # files up to this year are on the municipalities of 1 January of this year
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


def geography(year: int, ch_all: pd.DataFrame, lau: pd.DataFrame) -> dict[str, list]:
    """Published provinces / regions of the year's file compared with NUTS 2024 (istat_territory.classify)."""
    df = base.read_kind("cittadinanza", year)
    m = df[df["territory"].str.len() == 6].groupby("territory")["value"].sum()
    munis = pd.DataFrame({"muni": m.index, "prov": m.index.str[:3], "pop": m.values})
    start = f"{min(year, REPUBLISHED_UNTIL)}-01-01"
    desc = itt.descendants(munis["muni"], start, ch_all, set(lau["muni"]))
    return itt.classify(munis, desc, lau)


def transform_year(year: int, ch: pd.DataFrame, ch_all: pd.DataFrame, lau: pd.DataFrame, cat: pd.DataFrame,
                   notes: dict[str, set[int]]) -> tuple[list[dict], dict, dict]:
    en = {**newest_names, **base.english_names(year)}
    munis_changed, _ = changed_units(ch, year)
    geo = geography(year, ch_all, lau)
    for units in geo.values():
        for u in units:
            if u.kind not in ("plain", "note"):
                raise ValueError(f"{year}: {u.level} {u.code} is not drawn on a NUTS 2024 region ({u.kind})")
            if u.kind == "note":
                notes.setdefault(u.target, set()).add(year)
    prov_unit = {u.code: u.target for u in geo["NUTS3"]}
    reg_of_prov = {}
    for u in geo["NUTS2"]:
        for mcode in u.munis:
            reg_of_prov[mcode[:3]] = u.target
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
        prov = wide[t.str.len() == 3]
        if set(prov.index) != set(prov_unit):
            raise ValueError(f"{year}: province rows differ from the provinces of the municipalities")
        if len(set(prov_unit.values())) != len(prov_unit):
            raise ValueError(f"{year}: two provinces on one NUTS 3 region")
        n3 = prov.set_axis([prov_unit[p] for p in prov.index])
        n2 = prov.groupby([reg_of_prov[p] for p in prov.index]).sum()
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
    lau = itt.lau_table()
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    ch = changes()
    ch_all = itt.load_changes(RAW / "situas_variazioni_comuni.json")
    notes: dict[str, set[int]] = {}
    global newest_names
    newest_names = base.english_names(base.newest_year())
    rows, labels = [], {}
    saved = base.RAW
    try:
        for folder in sorted(p for p in RAW.iterdir() if p.is_dir() and p.name.isdigit()):
            base.RAW = folder
            r, lab, info = transform_year(int(folder.name), ch, ch_all, lau, cat, notes)
            print(folder.name, info)
            rows += r
            for variable, names in lab.items():
                labels.setdefault(variable, {}).update(names)
    finally:
        base.RAW = saved
    itt.check_notes(SOURCE_ID, notes)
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
