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

Geography (2001 census units, never split or estimated; user decision 2026-12-10, hybrid option). Every 2001
municipality is followed through ISTAT's list of changes (SITUAS report 129) from the census day to LAU 2024 and the
2001 provinces and regions are compared with today's regions (istat_territory.py; populations = P1 of this census):
  NUTS 3 a 2001 province = the sum of its municipalities, drawn
           - on its NUTS 2024 region when its territory is today's;
           - on today's region with a territory note (config/territory_notes/it.yaml) when the municipalities that
             left or joined hold under 1 % of its people: Bergamo / Lecco (Torre de' Busi, 2018: 0.18 % / 0.56 %),
             Belluno / Udine (Sappada, 2017: 0.65 % / 0.26 %);
           - on a historic unit (boundary version ITHIST, config/historic_units/it.yaml, built by
             build_istat_historic_config.py and build_historic_units.py) otherwise: Milano (= Milano + Monza e della
             Brianza today) and Ascoli Piceno (= Ascoli Piceno + Fermo) as unions of NUTS 2024 regions; Foggia and Bari
             (Barletta-Andria-Trani, 2009), Pesaro e Urbino and Rimini (Valmarecchia 2009, Montecopiolo and
             Sassofeltrio 2021: 5.7 % / 7.3 %) and the four Sardinian provinces of 2001 (reforms of 2005 and 2016) as
             unions of the LAU 2024 units their municipalities became.
  NUTS 2 a region (the 2001 provinces grouped by the NUTS 2 region most of their people live in today; Trentino-Alto
         Adige is two NUTS 2 units, its provinces) = the sum of its municipalities, by the same rule: Veneto / Friuli-
         Venezia Giulia (Sappada: 0.03 % / 0.11 %) and Emilia-Romagna (the nine municipalities from Marche: 0.50 %)
         with a territory note; Marche (1.35 %) on a historic unit of LAU 2024 units.
  LAU    the sections of each 2001 municipality are summed; a municipality named in a change (other than a plain change
         of name) from the census day to 1 January 2024 gets 'no data'; the others keep their code and territory and
         are matched by code to LAU 2024.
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
import istat_territory as itt  # noqa: E402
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


def geography(munis: pd.DataFrame) -> dict[str, list]:
    """2001 provinces and regions compared with NUTS 2024 (istat_territory.classify; populations = P1)."""
    lau = itt.lau_table()
    ch_all = itt.load_changes(RAW / "situas_variazioni_comuni.json")
    desc = itt.descendants(munis["muni"], CENSUS_DAY, ch_all, set(lau["muni"]))
    return itt.classify(pd.DataFrame({"muni": munis["muni"], "prov": munis["prov"], "pop": munis[POP]}), desc, lau)


def transform() -> tuple[pd.DataFrame, dict]:
    munis, names = read_sections()
    lau = itt.lau_table()
    muni_nuts3 = lau.set_index("muni")["nuts3"]
    ch = changes()
    munis_changed = set(ch["PRO_COM_T"]) | set(ch["PRO_COM_T_REL"])
    geo = geography(munis)
    hist = itt.load_hist()
    values = munis.set_index("muni")[[*ITEMS, POP]]
    entries = [("NUTS0", "NUTS2024", "IT", values.sum())]
    notes: dict[str, set[int]] = {}
    for level in ("NUTS2", "NUTS3"):
        for u in geo[level]:
            rid, bv = itt.region_for(u, hist)
            entries.append((level, bv, rid, values.loc[u.munis].sum()))
            if u.kind == "note":
                notes.setdefault(u.target, set()).add(YEAR)
            print(level, u.code, "->", bv, rid, u.kind, f"{u.share:.4%}")
    itt.check_notes(SOURCE_ID, notes)
    entries += [("LAU", "LAU2024", f"IT_{m}", values.loc[m]) for m in values.index
                if m in muni_nuts3.index and m not in munis_changed]
    keys = [(lv, rid) for lv, _, rid, _ in entries]
    if len(keys) != len(set(keys)):
        raise ValueError("two 2001 units on one region")
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv", f"{itt.HIST_VERSION}.regions.csv")])
    rows, pops = [], []
    for level, bv, rid, s in entries:
        pop, s = int(s[POP]), s[ITEMS]
        tot = s.sum()
        if tot == 0:          # a municipality without foreign residents: no breakdown to show
            continue
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER, variable=VARIABLE,
                      category=names[c], value=v, share=v / tot, source_id=SOURCE_ID)
                 for c, v in s.items() if v > 0]
        pops.append(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, population=pop,
                         source_id=SOURCE_ID, for_source=MATCH_FOR))
    used = {(lv, bv) for lv, bv, _, _ in entries}
    done = {(r["boundary_version"], r["region_id"]) for r in rows}
    for level, bv in sorted(used):
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                 if (bv, rid) not in done]
        print(level, bv, sum(1 for e in entries if e[:2] == (level, bv)), "units kept")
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
