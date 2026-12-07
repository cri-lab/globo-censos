"""Italy, 14th General Population Census of 21 October 2001 (ISTAT census variables by section,
download_istat_census2001_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/italia/istat_census2001_timeline/{dati-cpa_2001.zip, situas_variazioni_comuni.json}
Writes  data/processed/italia_istat_census2001_timeline.parquet and the .labels_en.json sidecar
        data/processed/population_matched/italia_istat_census2001.csv: P1 «Popolazione residente - totale» of the
        same census, summed over exactly the same units (user decision 2026-12-07: the Italian citizens are shown
        as this same-date population minus the foreign residents counted; nothing is derived in the data)

FOREIGN RESIDENTS ONLY: variable `foreign_citizenship_country` (as Germany's AZR, Czechia's ČSÚ and Slovenia's SURS
foreigners), base = the foreign and stateless residents (ST07). Categories = the census variables ST01-ST06, the
foreign residents by continent of citizenship and the stateless, named as in the workbooks' `Metadati` sheet; they
are checked to add up exactly to ST07 in every census section. Italian citizens are not in these variables and are
never derived (the web divides by the region's population, QUESTIONS.md Q58.3). ISTAT publishes no 2001 table of the
foreign residents by single citizenship per municipality any more (the DaWinci warehouse is offline), so continents
are the only breakdown; the newer register years (italia/istat_rcs_timeline, 2006-2021) give single citizenships.

Geography (2001 census units, kept only where the territory is today's, never split or reassigned): from ISTAT's list
of changes (SITUAS report 129), every change effective from the census day (21 October 2001) to 1 January 2024 except a
plain change of name, as transform_istat_rcs_timeline.py:
  LAU    the sections of each 2001 municipality are summed; a municipality named in such a change gets 'no data'; the
         others keep their code and territory and are matched by code to LAU 2024.
  NUTS 3 a 2001 province = the sum of its municipalities; kept when its code is a province of LAU 2024 and it is not
         named in a change between two provinces (e.g. Milano, Bergamo: Monza e Brianza; Ascoli Piceno: Fermo; Bari
         and Foggia: Barletta-Andria-Trani; the Sardinian provinces; Pesaro e Urbino and Rimini).
  NUTS 2 a region (workbook R01-R20; Trentino-Alto Adige split into its two provinces, NUTS ITH1/ITH2) = the sum of its
         municipalities; kept unless a municipality moved between regions (a change between two provinces of different
         regions: Marche / Emilia-Romagna 2009 and 2021, Veneto / Friuli-Venezia Giulia 2017). Provinces created after
         2001 and abolished before 2024 (Sardinia 2005-2016) get the region of the provinces they exchange
         municipalities with.
  NUTS 0 Italy = every section.
Every other region of the levels used across Europe: explicit 'no data'.
"""
from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "italia/istat_census2001_timeline"
RAW = schema.RAW_DIR / "italia" / "istat_census2001_timeline"
OUT = schema.PROCESSED_DIR / "italia_istat_census2001_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "italia_istat_census2001_timeline.labels_en.json"
YEAR = 2001
CENSUS_DAY, LAU_DATE = "2001-10-21", "2024-01-01"
LAYER, VARIABLE = "culture", "foreign_citizenship_country"
ITEMS = ["ST01", "ST02", "ST03", "ST04", "ST05", "ST06"]
TOTAL = "ST07"
POP = "P1"                   # resident population, total (same census, same sections): same-date population
MATCH_OUT = schema.PROCESSED_DIR / "population_matched" / "italia_istat_census2001.csv"
MATCH_FOR = "italia/istat_census2001"   # web: baseSource of italia/istat_census2001_timeline
NAME_CHANGE = "CD-"
TRENTINO = 4                 # workbook R04 = Trentino-Alto Adige/Südtirol: two NUTS 2 units (its two provinces)
# English labels (sidecar; display only): the continent of citizenship / stateless
EN = {"ST01": "Europe", "ST02": "Africa", "ST03": "Americas", "ST04": "Asia", "ST05": "Oceania", "ST06": "Stateless"}


def have_raw() -> bool:
    return (RAW / "dati-cpa_2001.zip").is_file() and (RAW / "situas_variazioni_comuni.json").is_file()


def read_sections() -> tuple[pd.DataFrame, dict[str, str]]:
    """One row per municipality of 2001 (sums of its sections): reg, prov, muni and ST01-ST07; and the variable names."""
    parts, names = [], None
    with zipfile.ZipFile(RAW / "dati-cpa_2001.zip") as z:
        for member in sorted(z.namelist()):
            m = re.search(r"R(\d\d)_DatiCPA_2001\.xls$", member.replace("\\", "/"))
            if not m:
                continue
            book = pd.ExcelFile(io.BytesIO(z.read(member)))
            meta = book.parse("Metadati", header=None)
            labels = {str(r[0]).strip(): str(r[1]).strip() for r in meta.itertuples(index=False)
                      if str(r[0]).strip() in [*ITEMS, TOTAL, POP]}
            if names is None:
                names = labels
            elif labels != names:
                raise ValueError(f"{member}: variable names differ from the other workbooks")
            df = book.parse(book.sheet_names[0], usecols=["COD_PRO", "PRO_COM", *ITEMS, TOTAL, POP])
            bad = df[df[ITEMS].sum(axis=1) != df[TOTAL]]
            if len(bad):
                raise ValueError(f"{member}: {len(bad)} sections whose items differ from {TOTAL}")
            if (df["PRO_COM"] // 1000 != df["COD_PRO"]).any():
                raise ValueError(f"{member}: PRO_COM does not start with COD_PRO")
            if (df[TOTAL] > df[POP]).any():
                raise ValueError(f"{member}: more foreign residents than residents in a section")
            g = df.groupby("PRO_COM")[[*ITEMS, TOTAL, POP]].sum().reset_index()
            g["reg"] = int(m.group(1))
            parts.append(g)
            print(member, len(df), "sections,", len(g), "municipalities")
    if len(parts) != 20 or set(names) != {*ITEMS, TOTAL, POP}:
        raise ValueError("expected 20 regional workbooks with ST01-ST07 and P1")
    out = pd.concat(parts, ignore_index=True)
    out["muni"] = out["PRO_COM"].map("{:06d}".format)
    out["prov"] = out["muni"].str[:3]
    if out["muni"].duplicated().any():
        raise ValueError("a municipality in two workbooks")
    return out, names


def changes() -> pd.DataFrame:
    js = json.loads((RAW / "situas_variazioni_comuni.json").read_text(encoding="utf-8"))
    df = pd.DataFrame(js["body"])
    df["date"] = df["DATA_INIZIO_AMMINISTRATIVA"].str[:10]
    df = df[~df["DESC_COD_VARIAZIONE"].str.startswith(NAME_CHANGE)]
    return df[(df["date"] >= CENSUS_DAY) & (df["date"] <= LAU_DATE)]


def transform() -> tuple[pd.DataFrame, dict]:
    munis, names = read_sections()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("IT_")].copy()
    lau["muni"] = lau["lau_id"].str[3:]
    lau["prov"] = lau["muni"].str[:3]
    if lau.groupby("prov")["nuts3"].nunique().max() != 1:
        raise ValueError("an ISTAT province in two NUTS 3 units")
    prov_nuts3 = lau.drop_duplicates("prov").set_index("prov")["nuts3"]
    muni_nuts3 = lau.set_index("muni")["nuts3"]
    ch = changes()
    munis_changed = set(ch["PRO_COM_T"]) | set(ch["PRO_COM_T_REL"])
    across = ch[ch["COD_UTS"] != ch["COD_UTS_REL"]]
    provs_changed = set(across["COD_UTS"]) | set(across["COD_UTS_REL"])

    # NUTS 2 of each 2001 region (or Trentino province), from its municipalities that did not change
    munis["unit"] = [f"{r:02d}" + (p if r == TRENTINO else "") for r, p in zip(munis["reg"], munis["prov"])]
    stable = munis[munis["muni"].isin(muni_nuts3.index) & ~munis["muni"].isin(munis_changed)]
    unit_n2 = stable.groupby("unit")["muni"].apply(lambda s: set(muni_nuts3[s].str[:4]))
    if (unit_n2.map(len) != 1).any() or len(unit_n2) != munis["unit"].nunique():
        raise ValueError(f"2001 regions do not map one to one to NUTS 2: {unit_n2[unit_n2.map(len) != 1]}")
    unit_n2 = unit_n2.map(lambda s: next(iter(s)))
    # NUTS 2 of every province code in the changes: 2001 provinces, LAU 2024 provinces, then the partners of the rest
    prov_n2 = {**munis.drop_duplicates("prov").set_index("prov")["unit"].map(unit_n2).to_dict(),
               **prov_nuts3.str[:4].to_dict()}
    pairs = list(zip(across["COD_UTS"], across["COD_UTS_REL"]))
    for _ in range(5):
        for a, b in pairs:
            if a in prov_n2 and b not in prov_n2:
                prov_n2[b] = prov_n2[a]
            elif b in prov_n2 and a not in prov_n2:
                prov_n2[a] = prov_n2[b]
    unknown = {p for pair in pairs for p in pair} - set(prov_n2)
    if unknown:
        raise ValueError(f"provinces without a region: {sorted(unknown)}")
    n2_changed = {prov_n2[x] for a, b in pairs if prov_n2[a] != prov_n2[b] for x in (a, b)}

    values = munis.set_index("muni")[[*ITEMS, POP]]
    series = {
        ("NUTS0", "NUTS2024"): {"IT": values.sum()},
        ("NUTS2", "NUTS2024"): {n2: g.sum() for n2, g in values.groupby(munis.set_index("muni")["unit"].map(unit_n2))
                                if n2 not in n2_changed},
        ("NUTS3", "NUTS2024"): {prov_nuts3[p]: g.sum() for p, g in values.groupby(munis.set_index("muni")["prov"])
                                if p in prov_nuts3.index and p not in provs_changed},
        ("LAU", "LAU2024"): {f"IT_{m}": values.loc[m] for m in values.index
                             if m in muni_nuts3.index and m not in munis_changed},
    }
    if len(series[("NUTS3", "NUTS2024")]) != len({p for p in munis["prov"]
                                                  if p in prov_nuts3.index and p not in provs_changed}):
        raise ValueError("two 2001 provinces on one NUTS 3 unit")
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    rows, pops = [], []
    for (level, bv), data in series.items():
        for rid, s in data.items():
            pop, s = int(s[POP]), s[ITEMS]
            tot = s.sum()
            if tot == 0:          # a municipality without foreign residents: no breakdown to show
                continue
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER, variable=VARIABLE,
                          category=names[c], value=v, share=v / tot, source_id=SOURCE_ID)
                     for c, v in s.items() if v > 0]
            pops.append(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, population=pop,
                             source_id=SOURCE_ID, for_source=MATCH_FOR))
        done = {r["region_id"] for r in rows if r["level"] == level}
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                 if rid not in done]
        print(level, len(data), "units kept")
    labels = {VARIABLE: {names[c]: EN[c] for c in ITEMS}}
    transform.population = pd.DataFrame(pops)
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    MATCH_OUT.parent.mkdir(parents=True, exist_ok=True)
    transform.population.to_csv(MATCH_OUT, index=False)
    print(MATCH_OUT, len(transform.population), "same-date populations; Italy",
          transform.population.loc[transform.population["region_id"] == "IT", "population"].tolist())
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows")
    print(d.groupby("level")["region_id"].nunique().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
