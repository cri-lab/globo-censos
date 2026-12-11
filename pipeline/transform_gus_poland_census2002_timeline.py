"""Polish census 2002 (NSP 2002, GUS workbooks; download_gus_poland_census2002_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/polska/gus_census2002_timeline/{nsp2002_tabl3.xls, nsp2002_tabl8.xls,
        nsp2002_ludnosc_stan_i_struktura_demograficzno_spoleczna.xls}
Writes  data/processed/polska_gus_census2002_timeline.csv and the .labels_en.json sidecar

Population actually living in Poland ("ludność faktycznie zamieszkała") at the census moment of 20 May 2002; one
column per voivodeship plus "Ogółem" (the country) in every table:
  culture/ethnicity          TABELA 3, declared nationality: ONE declaration per person. Items = "Polska", every
                             non-Polish nationality row (incl. "pozostałe" and "niepolska-nieustalona"; the subtotal
                             "Niepolska" is not an item, checked) and "Nieustalona"; they add up exactly to "Ogółem".
  language/language_at_home  TAB. 8, language used at home: MULTIPLE-RESPONSE (Polish and up to two non-Polish
                             languages). As in the 2011 timeline: items = "Polski - razem" (all who use Polish), each
                             listed non-Polish language, "Nieustalony"; share = count / sum of the items of the
                             region. The non-Polish languages are listed "w tym" (not all of them): the explicit
                             residual "Not published (other languages)" = non-Polish answers - listed languages, where
                             non-Polish answers = "Niepolski - razem" (persons) + "polski i dwa niepolskie" + "dwa
                             niepolskie" (the persons who gave a second non-Polish language); a difference of published
                             figures (QUESTIONS.md Q16 = B), never painted. The subtotal rows are not items.
  culture/country_of_birth   TABLICA 27: "Urodzeni w Polsce", the countries listed "w tym" under born abroad and
                             "Kraj nieustalony", "Nieustalone miejsce urodzenia"; residual "Not published (other
                             countries of birth)" = "Urodzeni za granicą" - the listed rows. Adds up to "OGÓŁEM"
                             (checked). The rows of born in Poland / abroad / place not established are labelled
                             "w tys." in the workbook but hold persons (they add up to the population, checked).
  culture/citizenship        TABLICA 29: "wyłącznie polskie", "polskie i inne", "niepolskie", "nieustalone"; residual
                             "Not published (other)" = "Ludność ogółem" - those four (a few hundred persons per
                             country, presumably stateless; GUS does not say).
Share = value / total (except the language, above). `category` = the Polish label as published (blanks normalised).
English labels: GUS publishes no English edition of these tables; the label of the same Polish wording in the 2011
timeline sidecar or in config/categories.yaml (polska/gus_census2021), compared without case, otherwise ENGLISH.

Geography: the country (NUTS0 PL) and the voivodeships (NUTS 2; their boundaries are those of 1999, matched by name
without hyphens and blanks, and checked to add up to the country), except Mazowieckie, which NUTS 2024 splits into
PL91 / PL92 (both 'no data'): the voivodeship as published goes on the historic unit PL-HIST-14 (PLHIST, the union of
PL91 and PL92: pipeline/build_historic_units.py, user decision 2026-12-10). Every other NUTS 0 / NUTS 2 region gets
'no data'.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "polska/gus_census2002_timeline"
RAW = schema.RAW_DIR / "polska" / "gus_census2002_timeline"
OUT = schema.PROCESSED_DIR / "polska_gus_census2002_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "polska_gus_census2002_timeline.labels_en.json"
LABELS_2011 = schema.PROCESSED_DIR / "polska_gus_census2011_timeline.labels_en.json"
YEAR = 2002
BOOK = "nsp2002_ludnosc_stan_i_struktura_demograficzno_spoleczna.xls"
SPLIT_NUTS2 = {"mazowieckie"}     # PL91 + PL92 in NUTS 2024
MAZOWIECKIE, HIST_VERSION = "PL-HIST-14", "PLHIST"   # the whole voivodeship (config/historic_units/pl.yaml)
OTHER_LANGUAGES = "Not published (other languages)"
OTHER_COUNTRIES = "Not published (other countries of birth)"
OTHER_CITIZENSHIP = "Not published (other)"
ENGLISH: dict[str, dict[str, str]] = {   # plain English names of the categories without a 2011 / 2021 label
    "ethnicity": {
        "abchaska": "Abkhaz", "afroamerykańska": "African American", "estońska": "Estonian",
        "fryzyjska": "Frisian", "kolumbijska": "Colombian", "libijska": "Libyan", "niderlandzka": "Dutch",
        "niepolska-nieustalona": "Non-Polish, not established", "pozostałe": "Other", "uzbecka": "Uzbek",
        "zuluska": "Zulu"},
    "language_at_home": {
        "Polski - razem": "Polish (all users)", "Albański": "Albanian", "Fiński": "Finnish",
        "Gruziński": "Georgian", "Irański": "Iranian", "Islandzki": "Icelandic", "Łotewski": "Latvian",
        "Macedoński": "Macedonian", "Perski": "Persian", "Serbskochorwacki": "Serbo-Croatian",
        "Słoweński": "Slovene", "Syryjski": "Syriac", "Zulu": "Zulu"},
    "country_of_birth": {
        "Urodzeni w Polsce": "Born in Poland", "Ukraina": "Ukraine", "Białoruś": "Belarus", "Niemcy": "Germany",
        "Litwa": "Lithuania", "Rosja": "Russia", "Francja": "France",
        "Stany Zjednoczone Ameryki": "United States of America", "Czechy": "Czechia", "Austria": "Austria",
        "Włochy": "Italy", "Jugosławia": "Yugoslavia", "Kazachstan": "Kazakhstan", "Rumunia": "Romania",
        "Bośnia i Hercegowina": "Bosnia and Herzegovina", "Belgia": "Belgium", "Grecja": "Greece",
        "Wielka Brytania": "United Kingdom", "Łotwa": "Latvia", "Bułgaria": "Bulgaria", "Wietnam": "Vietnam",
        "Kanada": "Canada", "Słowacja": "Slovakia", "Węgry": "Hungary", "Hiszpania": "Spain",
        "Niderlandy": "Netherlands", "Armenia": "Armenia", "Chorwacja": "Croatia", "Dania": "Denmark",
        "Szwecja": "Sweden", "Chiny": "China", "Australia": "Australia", "Syria": "Syria",
        "Szwajcaria": "Switzerland", "Algieria": "Algeria", "Turcja": "Turkey", "Irak": "Iraq", "Izrael": "Israel",
        "Uzbekistan": "Uzbekistan", "Mołdowa": "Moldova", "Liban": "Lebanon", "Gruzja": "Georgia",
        "Norwegia": "Norway", "Kraj nieustalony": "Country not established",
        "Nieustalone miejsce urodzenia": "Place of birth not established"},
    "citizenship": {
        "wyłącznie polskie": "Polish only", "polskie i inne": "Polish and other", "niepolskie": "Non-Polish",
        "nieustalone": "Not established"},
}


def clean(v) -> str:
    return re.sub(r"\s+", " ", str(v)).strip()


def key(name) -> str:
    """Voivodeship name without hyphens, line breaks, blanks and case ("Warmiń-sko-\\nmazur-skie")."""
    return re.sub(r"[\s\-]", "", str(name)).lower()


def columns(header: pd.Series) -> dict[int, str]:
    """{column index: 'ogółem' or voivodeship key} of a header row."""
    out = {}
    for i, v in header.items():
        k = key(v)
        if k == "ogółem" or k.endswith("skie") or k.endswith("ckie") or k == "łódzkie":
            out[i] = k
    return out


def table(df: pd.DataFrame, header_row: int, label_col: int, first: int, last: int | None = None):
    """[(label, {column key: int})] of the rows first..last that have figures."""
    cols = columns(df.iloc[header_row])
    if len(cols) != 17:
        raise ValueError(f"{len(cols)} columns in the header {list(df.iloc[header_row])}")
    out = []
    for _, r in df.iloc[first:last].iterrows():
        lab = clean(r[label_col])
        vals = {k: r[i] for i, k in cols.items()}
        if lab in ("", "nan") or all(pd.isna(v) or str(v).strip() == "" for v in vals.values()):
            out.append((lab, None))
            continue
        out.append((lab, {k: int(v) for k, v in vals.items()}))
    return out


def ethnicity() -> dict[str, dict[str, int]]:
    rows = table(pd.read_excel(RAW / "nsp2002_tabl3.xls", header=None), 2, 1, 3)
    rows = [(lab, v) for lab, v in rows if v]
    total = dict(rows)["Ogółem"]
    non_polish = dict(rows)["Niepolska"]
    items = [(lab, v) for lab, v in rows if lab not in ("Ogółem", "Niepolska")]
    listed = [(lab, v) for lab, v in items if lab not in ("Polska", "Nieustalona")]
    return {k: {lab: v[k] for lab, v in items}
            for k in total if _check(sum(v[k] for _, v in items), total[k], f"ethnicity {k}")
            and _check(sum(v[k] for _, v in listed), non_polish[k], f"ethnicity non-Polish {k}")}


def language() -> dict[str, dict[str, int]]:
    rows = [(lab, v) for lab, v in table(pd.read_excel(RAW / "nsp2002_tabl8.xls", header=None), 2, 1, 3) if v]
    d = dict(rows)
    labels = [lab for lab, _ in rows]
    start = labels.index("Niepolski - razem") + 1
    languages = rows[start:]
    out = {}
    for k in d["OGÓŁEM"]:
        _check(d["Wyłącznie polski"][k] + d["Polski i niepolski(e) - razem"][k] + d["Wyłącznie niepolski(e) - razem"][k]
               + d["Nieustalony"][k], d["OGÓŁEM"][k], f"language {k}")
        _check(d["Wyłącznie polski"][k] + d["Polski i niepolski(e) - razem"][k], d["Polski - razem"][k],
               f"Polish {k}")
        answers = d["Niepolski - razem"][k] + d["polski i dwa niepolskie"][k] + d["dwa niepolskie"][k]
        listed = {lab: v[k] for lab, v in languages}
        rest = answers - sum(listed.values())
        if rest < 0:
            raise ValueError(f"language {k}: listed languages exceed the non-Polish answers")
        out[k] = {"Polski - razem": d["Polski - razem"][k]} | listed | {OTHER_LANGUAGES: rest,
                                                                         "Nieustalony": d["Nieustalony"][k]}
    return out


def birth() -> dict[str, dict[str, int]]:
    df = pd.read_excel(RAW / BOOK, header=None, sheet_name="TABLICA 27")
    rows = table(df, 3, 1, 5)
    # "w tys." / "w %" rows take the label of the heading above them; only the counts ("w tys.") are kept
    named, heading = [], None
    for lab, v in rows:
        if v is None:
            heading = lab if lab not in ("", "nan") else heading
            continue
        if lab == "w %":
            continue
        named.append((heading if lab == "w tys." else lab, v))
    d = dict(named)
    if len(d) != len(named):
        raise ValueError("TABLICA 27: duplicate rows")
    born_pl, abroad, unknown = d["Urodzeni w Polsce"], d["Urodzeni za granicą"], d["Nieustalone miejsce urodzenia"]
    labels = [lab for lab, _ in named]
    countries = named[labels.index("Urodzeni za granicą") + 1:labels.index("Nieustalone miejsce urodzenia")]
    out = {}
    for k in d["OGÓŁEM"]:
        _check(born_pl[k] + abroad[k] + unknown[k], d["OGÓŁEM"][k], f"birth {k}")
        listed = {lab: v[k] for lab, v in countries}
        rest = abroad[k] - sum(listed.values())
        if rest < 0:
            raise ValueError(f"birth {k}: listed countries exceed the born abroad")
        out[k] = {"Urodzeni w Polsce": born_pl[k]} | listed | {OTHER_COUNTRIES: rest,
                                                               "Nieustalone miejsce urodzenia": unknown[k]}
    return out


def citizenship() -> dict[str, dict[str, int]]:
    df = pd.read_excel(RAW / BOOK, header=None, sheet_name="TABLICA 29")
    out = {}
    for _, r in df.iloc[7:25].iterrows():
        if pd.isna(r[1]):
            continue
        k = "ogółem" if clean(r[1]) == "POLSKA" else key(r[1])
        total, polish, only, dual, foreign, unknown = (int(r[c]) for c in (2, 3, 5, 7, 9, 11))
        _check(only + dual, polish, f"citizenship Polish {k}")
        rest = total - polish - foreign - unknown
        if rest < 0:
            raise ValueError(f"citizenship {k}: items exceed the total")
        out[k] = {"wyłącznie polskie": only, "polskie i inne": dual, "niepolskie": foreign, "nieustalone": unknown,
                  OTHER_CITIZENSHIP: rest}
    if len(out) != 17:
        raise ValueError(f"TABLICA 29: {len(out)} rows")
    return out


def _check(got: int, want: int, where: str) -> bool:
    if got != want:
        raise ValueError(f"{where}: {got} != {want}")
    return True


SPECS = {   # variable: (layer, reader -> {"ogółem" or voivodeship key: {category: value}})
    "ethnicity": ("culture", ethnicity),
    "language_at_home": ("language", language),
    "country_of_birth": ("culture", birth),
    "citizenship": ("culture", citizenship),
}


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    pl2 = {key(n): r for lv, n, r in zip(reg["level"], reg["name"], reg["region_id"])
           if lv == "NUTS2" and r.startswith("PL")}
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    known: dict[str, dict[str, str]] = {}
    for var, entries in (cats.get("polska/gus_census2021") or {}).items():
        known.setdefault(var, {}).update({e["original"].lower(): e.get("en") for e in entries if e.get("en")})
    if LABELS_2011.is_file():
        for var, m in json.loads(LABELS_2011.read_text(encoding="utf-8")).items():
            known.setdefault(var, {}).update({c.lower(): e for c, e in m.items() if e})
    rows, labels, population = [], {}, None
    for variable, (layer, reader) in SPECS.items():
        per_key = reader()
        totals = {k: sum(v.values()) for k, v in per_key.items()}
        if variable in ("ethnicity", "country_of_birth", "citizenship"):
            if population is None:
                population = totals
            if totals != population:
                raise ValueError(f"{variable}: totals differ from the other tables")
        voiv = [k for k in per_key if k != "ogółem"]
        if len(voiv) != 16 or any(k not in pl2 and k not in SPLIT_NUTS2 for k in voiv):
            raise ValueError(f"{variable}: voivodeships {voiv}")
        if variable != "language_at_home":
            for cat in per_key["ogółem"]:
                _check(sum(per_key[k][cat] for k in voiv), per_key["ogółem"][cat], f"{variable} {cat}")
        for k, items in per_key.items():
            rid = "PL" if k == "ogółem" else MAZOWIECKIE if k in SPLIT_NUTS2 else pl2[k]
            denom = sum(items.values())     # = the published total, except for the multiple-response language
            rows += [dict(region_id=rid, level="NUTS0" if rid == "PL" else "NUTS2",
                          boundary_version=HIST_VERSION if rid == MAZOWIECKIE else "NUTS2024",
                          year=YEAR, layer=layer, variable=variable, category=c, value=v, share=v / denom,
                          source_id=SOURCE_ID)
                     for c, v in items.items() if v]
        names = list(dict.fromkeys(c for items in per_key.values() for c in items))
        var_known = known.get(variable, {})
        labels[variable] = {c: (c if c.startswith("Not published") else
                                ENGLISH.get(variable, {}).get(c) or var_known.get(c.lower()) or "") for c in names}
        print(variable, len(per_key) - 1, "voivodeships,", len(names), "categories; PL total", sum(per_key["ogółem"].values()),
              "; without English:", [c for c, e in labels[variable].items() if not e])
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=spec[0], variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, spec in SPECS.items()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in ("NUTS0", "NUTS2") and (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def have_raw() -> bool:
    return all((RAW / f).is_file() for f in ("nsp2002_tabl3.xls", "nsp2002_tabl8.xls", BOOK))


def main() -> int:
    df, labels = transform()
    missing = {v: [c for c, e in d.items() if not e] for v, d in labels.items()}
    if any(missing.values()):
        raise ValueError(f"categories without an English label: {missing}")
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
