r"""Germany, Central Register of Foreigners (AZR), older years for the timeline (QUESTIONS.md Q84) -> common format.

Reads   data/raw/deutschland/destatis_azr_timeline/  (download_destatis_azr_timeline.py): Fachserie 1 Reihe 2
        "Ausländische Bevölkerung - Ergebnisse des Ausländerzentralregisters", editions 2005, 2015 and 2020, plus the
        Destatis country code list and the Eurostat CITIZEN code list
Writes  <out-dir>/deutschland_destatis_azr_timeline.csv and the .labels_en.json sidecar (default out-dir:
        data/processed)

Same variable and rules as transform_destatis_azr.py (31 Dec 2025): `foreign_citizenship_country`, foreign residents
only (base = foreign residents registered in the AZR; nothing is subtracted from another source). Reference dates
31 Dec 2005, 2010, 2015 and 2020, stored as years 2005/2010/2015/2020 like destatis_azr2025 stores 31 Dec 2025 as
2025; they are the timeline steps 1 Jan 2006/2011/2016/2021 of the other register timelines.
31 Dec 2000 (year 2000) is the first step of the timeline (QUESTIONS.md Q125: the last official figures up to 2000):
Germany only, from table 3 of the 2005 edition (Germany 1998-2005). That table has no figure for the citizenship of
the former Yugoslavia / Serbia and Montenegro before 2004 (the row is 0 with the footnote "Vor 2004 war die
Staatsangehörigkeit von Serbien und Montenegro mit der des früheren Jugoslawien identisch"), so in 2000 those
persons are part of the residual "Übrige Staatsangehörigkeiten (nicht einzeln ausgewiesen)" (published total minus
the listed citizenships). The editions before 2003 exist only as scanned PDFs, so there are no Länder for 2000.

Levels and tables:
  NUTS0  Germany. Table 10 ("nach Staatsangehörigkeit und Ländern", column Deutschland) of the 2005, 2015 and 2020
         editions; 31 Dec 2010 from table 3 of the 2015 edition (Germany 2008-2015; the 2010 edition is only a PDF).
         31 Dec 2000 from table 3 of the 2005 edition (Germany 1998-2005).
  NUTS2  - the Länder that are a single NUTS 2 2024 unit (Berlin, Brandenburg, Bremen, Hamburg,
           Mecklenburg-Vorpommern, Saarland, Sachsen-Anhalt, Schleswig-Holstein, Thüringen): table 10 (2005, 2015,
           2020). The other Länder are NUTS 1 units: in a year where none of their NUTS 2 regions has a figure
           (2005: no Regierungsbezirke are published), the Land row of table 10 is drawn on the historic unit
           DE-HIST-L<Land code> of version DEHIST (the union of its NUTS 2 2024 regions, level NUTS2; user decision
           2026-12-10, config/historic_units/de.yaml).
         - Regierungsbezirke / statistical regions / former Regierungsbezirke and Direktionsbezirke: table 18 (top 5)
           of 2015 and 2020, kept when the Kreise listed under them are exactly the Kreise of one NUTS 2 2024 unit.
  NUTS3  Kreise / kreisfreie Städte, table 18 of 2015 and 2020 (the 5 most frequent citizenships + total). The
         table is on the Kreise of its reference date, in official order (AGS); rows are matched to the Kreise of
         LAU 2024 in that order and checked by name. Each Kreis of the reference date goes where
         pipeline/build_germany_historic_units.py places the Kreise of 31 Dec of that year
         (data/boundaries/sources/de_hist_kreise.csv, user decision 2026-12-10, hybrid rule; a figure is never
         split, and top-5 lists cannot be added up): on today's NUTS 3 region when it holds the same people, or
         all but less than 1 % of them (territory note, config/territory_notes/de.yaml); otherwise on a historic
         unit of version DEHIST: 2015 -> Göttingen and Osterode am Harz (merged on 1 Nov 2016); 2015 and 2020 ->
         Eisenach and the Wartburgkreis (merged on 1 Jul 2021); the Thuringian Kreise whose municipalities merged
         across Kreis boundaries in 2019-2024 (2015: seven Kreise and Suhl, 2020: Eichsfeld and
         Unstrut-Hainich-Kreis). Measured with the Gemeindeverzeichnis of 31 Dec of the year and the populations of
         the moved pieces published in the Destatis territorial change files. Every DEHIST unit of a level used in a
         year without a figure that year gets 'no data'. Kassel city +
         district, Cottbus + Spree-Neiße and the whole Saarland are published only together: as in
         destatis_azr2025 (QUESTIONS.md Q65 = B), they are the NUTS3-level units of the derived boundary version
         DEAZR2025 (the Saarland unit takes the Saarland row of table 18).
Table 10 lists selected citizenships under continent subtotals; the subtotals are not categories, and the rest of the
total (citizenships not listed, and in 2020 the secret cells ".") is "Übrige Staatsangehörigkeiten (nicht einzeln
ausgewiesen)" = published total minus the listed citizenships. Table 18 likewise gets "Übrige Staatsangehörigkeiten
(nicht unter den 5 häufigsten)" = total minus the five (same category as destatis_azr2025). The 2020 edition
rounds every figure to a multiple of 5.

Names: German as published (footnote marks removed). Table 18 gives ISO alpha-2 codes: they take the name of the
same citizenship in the same edition's table 10 (through the Destatis code list), else the code list's short name
(XB = "ungeklärt", as in the legend of table 18). English: the label of destatis_azr2025 for an identical German
name, else the Eurostat CITIZEN label of the ISO code, else EN_EXTRA.

A (region, variable, year) given with data by another processed file is 'no data' here. Every other region of the
catalogue at the levels used in a year gets an explicit 'no data' row.

Usage:  .venv\Scripts\python.exe pipeline/transform_destatis_azr_timeline.py [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "deutschland/destatis_azr_timeline"
RAW = schema.RAW_DIR / "deutschland" / "destatis_azr_timeline"
NAME = "deutschland_destatis_azr_timeline"
LABELS_2025 = schema.PROCESSED_DIR / "deutschland_destatis_azr.labels_en.json"
LAYER = "culture"
VARIABLE = "foreign_citizenship_country"
BV, DERIVED_VERSION, HIST_VERSION = "NUTS2024", "DEAZR2025", "DEHIST"
HIST_KREISE = schema.BOUNDARIES_DIR / "sources" / "de_hist_kreise.csv"   # build_germany_historic_units.py
WB = {2005: "2010200057005.xls", 2015: "2010200157005_korr03082016.xlsx", 2020: "2010200207005_akt12042021.xlsx"}
# (year: (workbook year, sheet, kind)) kind "t10" = table 10 (Länder), "t3" = table 3 (Germany, several years)
NATIONAL = {2000: (2005, "Tabelle 3a", "t3"), 2005: (2005, "Tabelle 10 I", "t10"), 2010: (2015, "Tabelle 3a", "t3"),
            2015: (2015, "Tabelle 10 I", "t10"), 2020: (2020, "Tab10I", "t10")}
KREISE = {2015: "Tabelle 18", 2020: "Tab18"}
OTHER = "Übrige Staatsangehörigkeiten (nicht einzeln ausgewiesen)"
OTHER_EN = "Other citizenships (not shown separately)"
OTHER5 = "Übrige Staatsangehörigkeiten (nicht unter den 5 häufigsten)"   # = destatis_azr2025
OTHER5_EN = "Other citizenships (not among the 5 most frequent)"
# Continent and group subtotals of tables 3 and 10 (not categories); TOP = the ones that add up to "Insgesamt"
TOP = {"Europa", "Afrika", "Amerika", "Asien", "Australien und Ozeanien", "Sonstige Ausprägungen"}
GROUPS = TOP | {"EU-Staaten", "Eu-Staaten", "EU-Kandidatenländer", "EWR-Staaten/Schweiz", "Sonstiges Europa", "Nordafrika",
                "Westafrika", "Zentralafrika", "Ostafrika", "Südliches Afrika", "Nordamerika",
                "Mittelamerika und Karibik", "Südamerika", "Vorderasien", "Süd- und Südostasien",
                "Ost- und Zentralasien", "Insgesamt"}
LAND = {"01": "Schleswig-Holstein", "02": "Hamburg", "03": "Niedersachsen", "04": "Bremen",
        "05": "Nordrhein-Westfalen", "06": "Hessen", "07": "Rheinland-Pfalz", "08": "Baden-Württemberg",
        "09": "Bayern", "10": "Saarland", "11": "Berlin", "12": "Brandenburg", "13": "Mecklenburg-Vorpommern",
        "14": "Sachsen", "15": "Sachsen-Anhalt", "16": "Thüringen"}
AGGREGATE = ("Regierungsbezirk", "Statistische Region", "Direktionsbezirk")
# Kreise published together with another one (row Kreis: [its Kreise]); the partner has no row of its own
MERGED = {"06611": ["06611", "06633"], "12052": ["12052", "12071"]}
# Kreise of the reference date whose key is not a Kreis of LAU 2024: {year: {2024 Kreis: [(Kreis of the year, name)]}}
# (the rows of table 18 in official order); where every Kreis goes is decided by de_hist_kreise.csv; SUCCESSOR only
# places the old Kreise in their NUTS 2 unit
EISENACH = {"16063": [("16056", "Eisenach"), ("16063", "Wartburgkreis")]}            # merged 1 Jul 2021
OLD_KREISE = {2015: {"03159": [("03152", "Göttingen"), ("03156", "Osterode am Harz")], **EISENACH},  # 1 Nov 2016
              2020: EISENACH}
SUCCESSOR = {"03152": "03159", "03156": "03159", "16056": "16063"}
# Table 10/3 names whose ISO code is not found by name in the Destatis code list
ISO_ALIAS = {"Tschechische Republik": "CZ", "Vereinigte Staaten/USA": "US", "Vereinigte Staaten (USA)": "US",
             "Mazedonien": "MK", "Serbien (mit und ohne Kosovo)": "RS", "Weißrussland": "BY",
             "Palästinensischen Gebiete": "PS", "Palästinensische Gebiete": "PS", "Taiwan": "TW",
             "Hongkong": "HK", "Hong Kong": "HK"}
EN_EXTRA = {
    "Staatenlos": "Stateless",
    "Britische Überseegebiete": "British Overseas Territories",
    "Ungeklärt und ohne Angabe": "Unclear and not stated",
    "ungeklärt": "Unclear",
    "ehem. Serbien und Montenegro": "Former Serbia and Montenegro",
    "Serbien und Montenegro": "Serbia and Montenegro",
    "Serbien (mit und ohne Kosovo)": "Serbia (with and without Kosovo)",
    OTHER: OTHER_EN,
    OTHER5: OTHER5_EN,
}
EUROSTAT_CODE = {"GR": "EL", "GB": "UK"}
BUSY: set[tuple[str, int]] = set()   # (region, year) of Germany given with data by another processed file


def have_raw() -> bool:
    return (RAW / "SOURCE.md").is_file() and all((RAW / f).is_file() for f in WB.values())


def azr_totals() -> dict[int, float]:
    """{year: foreign residents in the AZR at 31 Dec} from table 1 of the 2020 edition (published in thousands with
    three decimals, i.e. persons); only used to check the transform."""
    out = {}
    for r in sheet(2020, "Tab1"):
        ref, v = r[0], num(r[10]) if len(r) > 10 else None
        y = ref.year if hasattr(ref, "year") else (int(m.group(1)) if isinstance(ref, str) and
                                                   (m := re.match(r"31\.12\.(\d{4})", ref)) else None)
        if y and v is not None:
            out[y] = round(v * 1000)
    return out


def derived_id(members) -> str:
    return "DEAZR-" + "-".join(sorted(members))


def clean(s) -> str:
    """Name without footnote marks, line breaks or repeated spaces."""
    s = re.sub(r"[¹²³⁴⁵]", " ", str(s).replace("\n", " "))
    s = re.sub(r"\s+\d$", "", s.strip())          # "Cottbus, Stadt 4"
    return re.sub(r"\s+", " ", s).strip().rstrip("…. ")


def land_header(s) -> str:
    s = re.sub(r"\s+", "", str(s)) if "-\n" in str(s) else str(s).replace("\n", " ")
    return re.sub(r"-\s*(?=[a-zäöü])", "", s).strip()


def num(x):
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)
    return None                                     # ".", "-", "–", empty: no figure


def sheet(year: int, name: str) -> list[list]:
    path = RAW / WB[year]
    if path.suffix == ".xls":
        s = xlrd.open_workbook(path).sheet_by_name(name)
        rows = [s.row_values(i) for i in range(s.nrows)]
    else:
        rows = [list(r) for r in openpyxl.load_workbook(path, read_only=True)[name].iter_rows(values_only=True)]
    return [[None if (isinstance(x, str) and not x.strip()) else x for x in r] for r in rows]


def listed_table(rows: list[list], columns: dict[str, int], name_col: int) -> dict[str, dict[str, float]]:
    """{column: {citizenship: count}} of a table 3/10 sheet: the citizenships as listed + the residual OTHER."""
    out = {}
    for col_name, col in columns.items():
        leaves, tops, total = {}, {}, None
        for r in rows:
            if name_col >= len(r) or r[name_col] is None or col >= len(r):
                continue
            name = clean(r[name_col])
            if name.startswith(("Nachrichtlich", "•")):
                break
            v = num(r[col])
            if name == "Insgesamt":
                total = v
            elif name in TOP:
                tops[name] = v or 0.0
            elif name in GROUPS:
                continue
            elif v is not None and v > 0:
                if name in leaves:
                    raise ValueError(f"{name} twice in column {col_name}")
                leaves[name] = v
        if total is None:
            raise ValueError(f"no total in column {col_name}")
        tol = max(2.0, 0.0005 * total)               # 2020: every cell rounded to a multiple of 5
        if abs(sum(tops.values()) - total) > tol:
            raise ValueError(f"{col_name}: continents add up to {sum(tops.values())}, total {total}")
        rest = total - sum(leaves.values())
        if rest < -tol:
            raise ValueError(f"{col_name}: listed citizenships exceed the total by {-rest}")
        if rest > 0:
            leaves[OTHER] = rest
        out[col_name] = leaves
    return out


def table10(year: int, sheet_name: str) -> dict[str, dict[str, float]]:
    """{"Deutschland" or Land: {citizenship: count}} from table 10."""
    rows = sheet(year, sheet_name)
    hi = next(i for i, r in enumerate(rows) if "Deutschland" in r and "Bayern" in r)
    cols = {land_header(x): j for j, x in enumerate(rows[hi]) if isinstance(x, str) and j > 0}
    cols = {k: v for k, v in cols.items() if k == "Deutschland" or k in LAND.values()}
    if len(cols) != 17:
        raise ValueError(f"{WB[year]} {sheet_name}: columns {sorted(cols)}")
    name_col = next(j for j, x in enumerate(rows[hi]) if isinstance(x, str) and x.startswith("Staatsangeh"))
    return listed_table(rows[hi + 1:], cols, name_col)


def table3(year: int, sheet_name: str, ref: int) -> dict[str, float]:
    rows = sheet(year, sheet_name)
    hi = next(i for i, r in enumerate(rows) if f"31.12.{ref}" in r)
    # the 2005 edition has a running-number column before the names
    name_col = next((j for j, x in enumerate(rows[hi]) if isinstance(x, str) and x.startswith("Staatsangeh")), 0)
    return listed_table(rows[hi + 1:], {"Deutschland": rows[hi].index(f"31.12.{ref}")}, name_col)["Deutschland"]


def table18(year: int) -> list[tuple[str, dict]]:
    """[(region name, {ISO code: count, OTHER5: rest})] of table 18 (rows "insgesamt"), in published order."""
    rows = sheet(year, KREISE[year])
    sex_col = next(j for r in rows for j, x in enumerate(r) if x == "männlich")
    blocks, cur = [], None
    for r in rows:
        sex = r[sex_col] if sex_col < len(r) else None
        if sex not in ("männlich", "weiblich", "insgesamt"):
            continue
        if sex == "männlich":
            cur = []
        if isinstance(r[0], str):
            cur.append(r[0].strip())
        if sex == "insgesamt":
            name = ""
            for part in cur:
                name = name + part if name.endswith("-") else f"{name} {part}"
            total = num(r[sex_col + 1])
            counts = {}
            for k in range(sex_col + 2, sex_col + 17, 3):
                code, v = r[k], num(r[k + 1])
                if isinstance(code, str) and code.strip() and v:
                    counts[code.strip()] = counts.get(code.strip(), 0.0) + v
            rest = total - sum(counts.values())
            if rest < -2:
                raise ValueError(f"table 18 {year}: top 5 exceed the total in {name}")
            if rest > 0:
                counts[OTHER5] = rest
            blocks.append((clean(name), counts))
    return blocks


def base(name: str) -> str:
    s = clean(name).lower()
    s = re.sub(r"^(landkreis|stadtkreis|kreis) ", "", s)
    s = re.sub(r"\bi\. ?d\. ?", "in der ", s)
    s = re.sub(r"\bopf\b\.?", "oberpfalz", s)                # NUTS: "Weiden i. d. Opf", "Neumarkt i. d. OPf."
    return s.split(",")[0].strip()


def kreise(year: int, blocks, kreis_nuts3: dict[str, str], names: dict[str, str], place: dict[str, tuple]):
    """Table 18 rows -> ({NUTS 3: counts}, {derived id: counts}, {NUTS 2: counts}, {DEHIST unit: counts}).
    place: {Kreis of the year: (kind, region id)} from de_hist_kreise.csv."""
    nuts2_kreise: dict[str, set[str]] = {}
    for k, n3 in kreis_nuts3.items():
        nuts2_kreise.setdefault(n3[:4], set()).add(k)
    expected: dict[str, list[tuple[str, str]]] = {}
    for k in sorted(kreis_nuts3):
        if k in {m for g in MERGED.values() for m in g[1:]} or k.startswith("10"):
            continue                                   # no row of their own
        for old, nm in OLD_KREISE.get(year, {}).get(k, [(k, names[kreis_nuts3[k]])]):
            expected.setdefault(k[:2], []).append((old, nm))
    for v in expected.values():
        v.sort()
    lands = sorted(LAND)
    n3, merged, n2, hist, problems = {}, {}, {}, {}, []
    li, queue, agg = -1, [], None

    def close_aggregate():
        if agg:
            units = [u for u, ks in nuts2_kreise.items() if ks == agg[1]]
            if units:
                n2[units[0]] = agg[2]
            else:
                problems.append(f"aggregate {agg[0]} is not one NUTS 2 unit")

    for name, counts in blocks:
        if name == "Deutschland":
            continue
        if li + 1 < len(lands) and name == LAND[lands[li + 1]]:
            if queue:
                problems.append(f"Kreise without a row in {LAND[lands[li]]}: {queue}")
            close_aggregate()
            agg = None
            li += 1
            queue = list(expected.get(lands[li], []))
            if lands[li] == "10":                       # Saarland: no Kreise, one derived unit
                merged[derived_id(kreis_nuts3[k] for k in kreis_nuts3 if k.startswith("10"))] = counts
            if lands[li] in ("02", "11"):               # city states: the Land row is the Kreis row
                ags, _ = queue.pop(0)
                n3[kreis_nuts3[ags]] = counts
            continue
        if name.startswith(AGGREGATE):
            close_aggregate()
            agg = (name, set(), counts)
            continue
        if not queue:
            problems.append(f"unexpected row {name}")
            continue
        ags, nm = queue.pop(0)
        if not (base(nm) in base(name) or base(name) in base(nm)
                or difflib.SequenceMatcher(None, base(nm), base(name)).ratio() >= 0.75):
            problems.append(f"row {name!r} matched to {ags} {nm!r}")
        members = MERGED.get(ags, [ags])
        if agg:
            agg[1].update(SUCCESSOR.get(m, m) for m in members)
        if len(members) > 1:
            merged[derived_id(kreis_nuts3[m] for m in members)] = counts
        elif ags not in place:
            problems.append(f"{ags} {nm!r} not in {HIST_KREISE.name} for {year}")
        elif place[ags][0] == "hist":
            hist[place[ags][1]] = counts
        else:
            if place[ags][1] in n3:
                problems.append(f"two Kreise on {place[ags][1]}")
            n3[place[ags][1]] = counts
    close_aggregate()
    if queue or li != len(lands) - 1:
        problems.append(f"table 18 {year} ended early: {queue}")
    if problems:
        raise ValueError("table 18 %d:\n  " % year + "\n  ".join(problems))
    return n3, merged, n2, hist


def taken(out_stem: str) -> set[tuple[str, int]]:
    busy = set()
    for path in sorted(schema.PROCESSED_DIR.glob("*")):
        if path.suffix not in (".csv", ".parquet") or path.stem == out_stem:
            continue
        cols = ["region_id", "variable", "year", "category"]
        try:
            df = pd.read_parquet(path, columns=cols) if path.suffix == ".parquet" else \
                pd.read_csv(path, usecols=cols, dtype=str)
        except (ValueError, KeyError):
            continue
        df = df[(df["variable"].astype(str) == VARIABLE) & df["region_id"].astype(str).str.startswith("DE")
                & (df["category"].astype(str) != schema.NO_DATA_CATEGORY)]
        busy |= {(str(r), int(float(y))) for r, y in df[["region_id", "year"]].drop_duplicates().itertuples(index=False)}
    return busy


def iso_names(t10_names: set[str]) -> tuple[dict[str, str], dict[str, str]]:
    """({ISO: German name of that edition}, {German name: ISO}) from the Destatis code list."""
    codes = json.loads((RAW / "staat_codelist.json").read_text(encoding="utf-8"))["daten"]
    by_name = {}
    for d in codes:
        for n in (d[1], d[2]):
            if n and d[7]:
                by_name.setdefault(n, d[7])
    name_iso = {n: ISO_ALIAS.get(n) or by_name.get(n) for n in t10_names}
    iso_name = {d[7]: d[1] for d in codes if d[7]}
    iso_name.update({i: n for n, i in name_iso.items() if i})
    iso_name["XB"] = "ungeklärt"
    return iso_name, {n: i for n, i in name_iso.items() if i}


def english(names: set[str], name_iso: dict[str, str]) -> dict[str, str]:
    lab25 = json.loads(LABELS_2025.read_text(encoding="utf-8")).get(VARIABLE, {}) if LABELS_2025.is_file() else {}
    citizen = pd.read_csv(RAW / "eurostat_citizen_en.tsv", sep="\t", header=None, dtype=str, keep_default_na=False,
                          names=["code", "label"])
    iso_en = dict(zip(citizen["code"], citizen["label"]))
    out, missing = {}, []
    for n in sorted(names):
        iso = name_iso.get(n)
        if n in EN_EXTRA:
            out[n] = EN_EXTRA[n]
        elif n in lab25:
            out[n] = lab25[n]
        elif iso and EUROSTAT_CODE.get(iso, iso) in iso_en:
            out[n] = iso_en[EUROSTAT_CODE.get(iso, iso)]
        else:
            missing.append(n)
    if missing:
        raise ValueError(f"no English name for {missing}")
    return out


def series_rows(year: int, level: str, bv: str, series: dict[str, dict]) -> list[dict]:
    rows = []
    for rid, s in series.items():
        if (rid, year) in BUSY:
            continue
        tot = sum(s.values())
        rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                      category=c, value=v, share=v / tot, source_id=SOURCE_ID) for c, v in s.items()]
    return rows


def no_data(year: int, level: str, bv: str, have, cat: pd.DataFrame) -> list[dict]:
    return [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=VARIABLE,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
            if rid not in have or (rid, year) in BUSY]


def transform(out_stem: str = NAME) -> tuple[pd.DataFrame, dict]:
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in (BV, DERIVED_VERSION, HIST_VERSION)])
    places = pd.read_csv(HIST_KREISE, dtype={"kreis": str})
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DE_")]
    kreis_nuts3 = dict(zip(lau["lau_id"].str[3:8], lau["nuts3"]))
    if len(set(kreis_nuts3.values())) != len(kreis_nuts3):
        raise ValueError("Kreise and NUTS 3 units are not 1:1")
    names = dict(zip(cat["region_id"], cat["name"]))
    land_nuts2 = {}
    for k, n3 in kreis_nuts3.items():
        land_nuts2.setdefault(k[:2], set()).add(n3[:4])
    single = {LAND[l]: next(iter(u)) for l, u in land_nuts2.items() if len(u) == 1}
    BUSY.clear()
    BUSY.update(taken(out_stem))

    rows, used = [], {}
    for year in sorted(NATIONAL):
        wb_year, sh, kind = NATIONAL[year]
        if kind == "t10":
            t10 = table10(wb_year, sh)
            de = t10["Deutschland"]
            n2 = {single[l]: s for l, s in t10.items() if l in single}
        else:
            de, n2 = table3(wb_year, sh, year), {}
        iso_name, name_iso = iso_names(set(de))
        n3, merged, hist = {}, {}, {}
        if year in KREISE:
            blocks = [(n, {(iso_name[c] if c != OTHER5 else c): v for c, v in s.items()}) for n, s in table18(year)]
            pl = places[places["year"] == year]
            place = {k: (kind, rid) for k, kind, rid in zip(pl["kreis"], pl["kind"], pl["region_id"])}
            n3, merged, n2_t18, hist = kreise(year, blocks, kreis_nuts3, names, place)
            n2 = {**n2_t18, **n2}                       # table 10 (all listed citizenships) wins for the Länder
            for c in {c for s in [*n3.values(), *merged.values(), *n2.values(), *hist.values()] for c in s}:
                used.setdefault(c, name_iso.get(c) or next((i for i, n in iso_name.items() if n == c), None))
        # Länder split into several NUTS 2 regions, none of them with a figure this year: the Land unit
        hist_n2 = {}
        if kind == "t10":
            for code, land in LAND.items():
                units = land_nuts2.get(code, set())
                if len(units) > 1 and not units & set(n2) and f"DE-HIST-L{code}" in set(cat["region_id"]):
                    hist_n2[f"DE-HIST-L{code}"] = t10[land]
        for c in {c for s in [de, *n2.values(), *hist_n2.values()] for c in s}:
            used.setdefault(c, name_iso.get(c))
        rows += series_rows(year, "NUTS0", BV, {"DE": de}) + no_data(year, "NUTS0", BV, {"DE"}, cat)
        if n2:
            rows += series_rows(year, "NUTS2", BV, n2) + no_data(year, "NUTS2", BV, n2, cat)
            rows += series_rows(year, "NUTS2", HIST_VERSION, hist_n2) + no_data(year, "NUTS2", HIST_VERSION, hist_n2, cat)
        if n3:
            rows += series_rows(year, "NUTS3", BV, n3) + no_data(year, "NUTS3", BV, n3, cat)
            rows += series_rows(year, "NUTS3", DERIVED_VERSION, merged)
            rows += no_data(year, "NUTS3", DERIVED_VERSION, merged, cat)
            rows += series_rows(year, "NUTS3", HIST_VERSION, hist) + no_data(year, "NUTS3", HIST_VERSION, hist, cat)
    labels = english(set(used), {n: i for n, i in used.items() if i})
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: labels}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args()
    df, labels = transform()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"{NAME}.csv"
    df.to_csv(out, index=False, encoding="utf-8")
    (args.out_dir / f"{NAME}.labels_en.json").write_text(json.dumps(labels, ensure_ascii=False, indent=1,
                                                                    sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows; regions with data",
          d.drop_duplicates(["year", "level", "region_id"]).groupby(["year", "level"]).size().to_dict(),
          "; categories", d["category"].nunique())
    return 0


if __name__ == "__main__":
    sys.exit(main())
