"""Polish census 2011 (NSP 2011, GUS workbooks; download_gus_poland_census2011_timeline.py) -> common format, for
the timeline (QUESTIONS.md Q84).

Reads   data/raw/polska/gus_census2011_timeline/*.xlsx (from the zip of "Struktura narodowo-etniczna, językowa i
        wyznaniowa ludności Polski - NSP 2011")
Writes  data/processed/polska_gus_census2011_timeline.csv and the .labels_en.json sidecar

Same variables and rules as transform_gus_poland.py (2021):
  culture/ethnicity          national-ethnic identity, 1st or 2nd declaration   (country: Tab6, voivodeships: Tab54)
  language/language_at_home  language used at home                             (country: Tab21, voivodeships: Tab58)
  religion/religion          religious denomination                             (country: Twz43, voivodeships: Tab74)
Country only, from the first row ("OGÓŁEM", whole population) of two cross-tabulations of the same workbook:
  culture/citizenship        Tab9: "Posiadający obywatelstwo polskie", "Nieposiadający obywatelstwa polskiego",
                             "Obywatelstwo nieustalone"
  culture/country_of_birth   Tab10, columns under "Miejsce urodzenia": "Polska", "inny kraj", "nieustalone"
  One answer per person; the columns add up to the published total up to ROUNDING persons (sample estimates;
  share = value / the sum of the columns). GUS published no breakdown by country or voivodeship in this volume.
Ethnicity and language at home are MULTIPLE-RESPONSE ("dane w kolumnach nie sumują się"): items = the majority
answer ("Polska" / "Polski"), every listed non-Polish answer with a figure (the subtotal "Inna niż polska" /
"Niepolski" is not an item), the "no identity" / undetermined rows; share = count / sum of the published items of
the region. The voivodeships list only the answers given by at least 200 persons; the country lists every answer but
gives those below 200 as ranges ("(1-99)", "(100-199)"), which are left out (no figure). The census was partly a
sample survey: GUS publishes a precision indicator next to each figure (not used).

Religion has one answer per person: the listed denominations (members of "Należący do wyznania"), "Nienależący do
żadnego wyznania", "Odmawiający odpowiedzi na pytanie o wyznanie" and "Nie ustalono" partition the total (checked, up to a rounding of ROUNDING persons in these sample
estimates; share = value / the sum of the categories);
the denominations not listed (below 200, or a range in the country) are the explicit residual
"Not published (below threshold)" = members - the listed denominations (difference of published figures, QUESTIONS.md
Q16 = B; never paints).

`category` = the Polish label as published (first line, blanks normalised). English labels: the ones of the same
Polish wording in the 2021 census (config/categories.yaml, polska/gus_census2021), otherwise ENGLISH below.

Geography: the country (NUTS0 PL) and the voivodeships (NUTS 2, by name), except Mazowieckie, which NUTS 2024 splits
into PL91 / PL92 (both stay 'no data'): the voivodeship as published goes on the historic unit PL-HIST-14 (PLHIST, the
union of PL91 and PL92: pipeline/build_historic_units.py, user decision 2026-12-10). The powiat tables are not used: the powiats would have to be summed
into the NUTS 3 subregions and their boundary changes since 2011 could not be checked.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "polska/gus_census2011_timeline"
RAW = schema.RAW_DIR / "polska" / "gus_census2011_timeline"
OUT = schema.PROCESSED_DIR / "polska_gus_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "polska_gus_census2011_timeline.labels_en.json"
YEAR = 2011
NOT_PUBLISHED_THRESHOLD = "Not published (below threshold)"
VOIV_BOOK = "TABL_5_Dodatkowe_tylko_wersja_elektroniczna.xlsx"
# variable: layer, (national book, sheet), voivodeship sheet, majority, subtotal
MULTI = {
    "ethnicity": ("culture", ("TABL_1_PUBL_Narodowosc.xlsx", "Tab6"), "Tab54", "Polska", "Inna niż polska"),
    "language_at_home": ("language", ("TABL_2_PUBL_Jezyk_domowy.xlsx", "Tab21"), "Tab58", "Polski", "Niepolski"),
}
RELIGION = ("religion", ("TABL_4_PUBL_Wyznanie.xlsx", "Twz43"), "Tab74")
MEMBERS, NONE, REFUSED, UNDET = ("Należący do wyznania", "Nienależący do żadnego wyznania",
                                 "Odmawiający odpowiedzi na pytanie o wyznanie", "Nie ustalono")
# variable: sheet of TABL_1, header row(s) of the columns, {column header: English label}
CROSS_BOOK = "TABL_1_PUBL_Narodowosc.xlsx"
CROSS = {
    "citizenship": ("Tab9", {"Posiadający obywatelstwo polskie": "Polish citizenship",
                             "Nieposiadający obywatelstwa polskiego": "Without Polish citizenship",
                             "Obywatelstwo nieustalone": "Citizenship not established"}),
    "country_of_birth": ("Tab10", {"Polska": "Poland", "inny kraj": "Other country",
                                   "nieustalone": "Not established"}),
}
SPLIT_NUTS2 = {"Mazowieckie"}     # PL91 + PL92 in NUTS 2024
MAZOWIECKIE, HIST_VERSION = "PL-HIST-14", "PLHIST"   # the whole voivodeship (config/historic_units/pl.yaml)
ROUNDING = 5                      # sample-survey estimates: the head rows may miss the total by a few persons
ENGLISH: dict[str, dict[str, str]] = {   # plain English names of the 2011 categories not in the 2021 census
    "ethnicity": {
        "Bez przynależności narodowo-etnicznej": "No national-ethnic affiliation",
        "Nieustalona lub bez identyfikacji narodowościowej": "Not determined or no national identity",
        "ponadnarodowa (europejska, ogólnoświatowa itp.)": "Supranational (European, global, etc.)",
        "zagłębiowska": "Zagłębie (regional identity)"},
    "language_at_home": {
        'gwara białoruska ("język prosty")': 'Belarusian dialect ("simple language")',
        'gwara białoruska (tzw. "język prosty")': 'Belarusian dialect (so-called "simple language")',
        "gwara białorusko-ukraińka": "Belarusian-Ukrainian dialect",
        "gwara białorusko-ukraińska": "Belarusian-Ukrainian dialect",
        "gwara pogranicza polsko-białoruskiego": "Polish-Belarusian borderland dialect"},
    "religion": {
        'Chrześcijański Kościół "Miecz Ducha" w Kaliszu': '"Sword of the Spirit" Christian Church in Kalisz',
        "Kościół Chrystusowy": "Church of Christ",
        "Kościół Jezusa Chrystusa Świętych w Dniach Ostatnich": "The Church of Jesus Christ of Latter-day Saints",
        "Kościół Katolicki - obrządek ormiański (Kościół ormiański)": "Catholic Church – Armenian rite (Armenian Church)",
        "Kościół prawosławny": "Orthodox Church",
        "Misja Buddyjska Trzy Schronienia": "Three Refuges Buddhist Mission",
        "Nienależący do żadnego wyznania": "Not belonging to any religious denomination",
        "Nowoapostolski Kościół": "New Apostolic Church",
        "Stowarzyszenie Badaczy Pisma Świętego'": "Bible Students Association",
        "Wspólnota Kościołów Chrystusowych": "Fellowship of Churches of Christ",
        "Związek Buddyjski Tradycji Karma Kamtzang": "Karma Kamtsang Tradition Buddhist Union",
        "Związek Wyznania Świadków Jehowy": "Jehovah's Witnesses",
        "agnostycyzm (zadeklarowano jako wyznanie)": "Agnosticism (declared as a denomination)",
        "ateizm (zadeklarowano jako wyznanie)": "Atheism (declared as a denomination)",
        "buddyzm (ogólna deklaracja wyznaniowa)": "Buddhism (general declaration)",
        "islam (ogólna deklaracja wyznaniowa)": "Islam (general declaration)",
        "jediizm (jedaizm - religia Jedi)": "Jediism (Jedi religion)",
        "pogaństwo - rodzimowierstwo (ogólna deklaracja wyznaniowa)": "Paganism – Slavic Native Faith (general declaration)",
        "wierzący niepraktykujący (zadeklarowano jako wyznanie)": "Non-practising believers (declared as a denomination)"},
}


def clean(v) -> str:
    return re.sub(r"\s+", " ", str(v).split("\n")[0]).strip()


def rows_of(book: str, sheet: str) -> list[tuple]:
    ws = openpyxl.load_workbook(RAW / book, read_only=True)[sheet]
    return [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]


def national(book: str, sheet: str) -> list[tuple[str, int | None, bool]]:
    """[(label, value or None for a range, is a sub-item)] of the national full list (Lp. | label | sub-label | value)."""
    out = []
    for r in rows_of(book, sheet):
        if not isinstance(r[0], int):
            continue
        sub = r[1] is None
        lab = clean(r[2] if sub else r[1])
        v = r[3]
        out.append((lab, v if isinstance(v, int) else None, sub))
    return out


def voivodeships(sheet: str) -> dict[str, list[tuple[str, int, bool]]]:
    """{voivodeship (Title case): [(label, value, is a sub-item)]}; first entry = ('Ogółem', total, False)."""
    out: dict[str, list] = {}
    cur = None
    for r in rows_of(VOIV_BOOK, sheet)[2:]:
        if r[0] and isinstance(r[2], int):            # voivodeship row: name | - | total
            cur = out.setdefault(clean(r[0]).capitalize(), [("Ogółem", r[2], False)])
        elif r[0] is None and r[1] is not None and cur is not None:
            if not isinstance(r[2], int):
                raise ValueError(f"{sheet}: no figure in {r}")
            cur.append((clean(r[1]), r[2], str(r[1]).startswith(" ")))
    return out


def multi_items(entries: list[tuple[str, int | None, bool]], major: str, subtotal: str, where: str) -> dict[str, int]:
    total = next(v for lab, v, sub in entries if lab.upper() == "OGÓŁEM")
    items = {lab: v for lab, v, sub in entries
             if lab.upper() != "OGÓŁEM" and lab != subtotal and v is not None and v > 0}
    if major not in items:
        raise ValueError(f"{where}: no majority row")
    if not total <= sum(items.values()) <= 2 * total:
        raise ValueError(f"{where}: inconsistent counts {total} / {sum(items.values())}")
    return items


def religion_items(entries: list[tuple[str, int | None, bool]], where: str) -> dict[str, int]:
    head = {lab: v for lab, v, sub in entries if not sub}
    total = next(v for lab, v in head.items() if lab.upper() == "OGÓŁEM")
    listed = {lab: v for lab, v, sub in entries if sub and v is not None and v > 0}
    if abs(total - (head[MEMBERS] + head[NONE] + head[REFUSED] + head[UNDET])) > ROUNDING:
        raise ValueError(f"{where}: head rows do not add up {head}")
    rest = head[MEMBERS] - sum(listed.values())
    if rest < 0:
        raise ValueError(f"{where}: listed denominations exceed the members")
    return listed | {NOT_PUBLISHED_THRESHOLD: rest, NONE: head[NONE], REFUSED: head[REFUSED], UNDET: head[UNDET]}


def cross_items(sheet: str, columns: dict[str, str]) -> tuple[int, dict[str, int]]:
    """(published total, {column header: count}) of the row "OGÓŁEM" (whole population) of a cross-tabulation."""
    ws = openpyxl.load_workbook(RAW / CROSS_BOOK, read_only=True)[sheet]
    grid = [list(r) for r in ws.iter_rows(values_only=True)]
    first = next(i for i, r in enumerate(grid) if str(r[0] or "").strip().upper() == "OGÓŁEM")
    cols: dict[str, int] = {}
    for r in grid[:first]:                               # header rows above the first data row
        for j, cell in enumerate(r):
            name = " ".join(str(cell or "").split())
            if name in columns:
                if name in cols:
                    raise ValueError(f"{sheet}: column {name!r} twice")
                cols[name] = j
    if set(cols) != set(columns):
        raise ValueError(f"{sheet}: columns missing: {sorted(set(columns) - set(cols))}")
    row = grid[first]
    total_col = next(j for r in grid[:first] for j, cell in enumerate(r) if str(cell or "").strip() == "Ogółem")
    total, items = int(row[total_col]), {name: int(row[j]) for name, j in cols.items()}
    if abs(sum(items.values()) - total) > ROUNDING:
        raise ValueError(f"{sheet}: columns add up to {sum(items.values())}, published total {total}")
    return total, items


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    pl2 = {n: r for lv, n, r in zip(reg["level"], reg["name"], reg["region_id"]) if lv == "NUTS2" and r.startswith("PL")}
    cats = yaml.safe_load((schema.ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    en2021 = {var: {e["original"]: e.get("en") for e in entries}
              for var, entries in (cats.get("polska/gus_census2021") or {}).items()}
    rows, labels = [], {}
    specs = {v: s for v, s in MULTI.items()} | {"religion": RELIGION}
    for variable, spec in specs.items():
        layer, (book, nsheet), vsheet = spec[0], spec[1], spec[2]
        per_region: dict[str, dict[str, int]] = {}
        nat = national(book, nsheet)
        voiv = voivodeships(vsheet)
        if len(voiv) != 16:
            raise ValueError(f"{vsheet}: {len(voiv)} voivodeships")
        if variable == "religion":
            per_region["PL"] = religion_items(nat, nsheet)
        else:
            per_region["PL"] = multi_items(nat, spec[3], spec[4], nsheet)
        nat_total = next(v for lab, v, _ in nat if lab.upper() == "OGÓŁEM")
        if sum(e[0][1] for e in voiv.values()) != nat_total:
            raise ValueError(f"{vsheet}: voivodeship totals do not add up to the country")
        totals = {"PL": nat_total}
        for name, entries in voiv.items():
            if name not in pl2 and name not in SPLIT_NUTS2:
                raise ValueError(f"{vsheet}: no NUTS 2 region named {name!r}")
            rid = MAZOWIECKIE if name in SPLIT_NUTS2 else pl2[name]
            where = f"{vsheet} {name}"
            per_region[rid] = (religion_items(entries, where) if variable == "religion"
                               else multi_items(entries, spec[3], spec[4], where))
            totals[rid] = entries[0][1]
        for rid, items in per_region.items():
            denom = sum(items.values())     # religion: = the published total, up to ROUNDING (checked above)
            rows += [dict(region_id=rid, level="NUTS0" if rid == "PL" else "NUTS2",
                          boundary_version=HIST_VERSION if rid == MAZOWIECKIE else "NUTS2024",
                          year=YEAR, layer=layer, variable=variable, category=c, value=v, share=v / denom,
                          source_id=SOURCE_ID)
                     for c, v in items.items() if v]
        names = sorted({c for items in per_region.values() for c in items})
        labels[variable] = {c: (c if c.startswith("Not published") else
                                en2021.get(variable, {}).get(c) or ENGLISH[variable].get(c) or "") for c in names}
        print(variable, len(per_region), "regions,", len(names), "categories;",
              "without English:", [c for c, e in labels[variable].items() if not e])
    for variable, (sheet, columns) in CROSS.items():     # country only
        total, items = cross_items(sheet, columns)
        if total != nat_total:
            raise ValueError(f"{sheet}: total {total} differs from the other tables ({nat_total})")
        denom = sum(items.values())
        rows += [dict(region_id="PL", level="NUTS0", boundary_version="NUTS2024", year=YEAR, layer="culture",
                      variable=variable, category=c, value=v, share=v / denom, source_id=SOURCE_ID)
                 for c, v in items.items() if v]
        labels[variable] = dict(columns)
        print(variable, total, items)
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=spec[0], variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, spec in specs.items()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in ("NUTS0", "NUTS2") and (variable, rid) not in have]
    gaps += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer="culture",
                  variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
             for variable in CROSS
             for level, rid in zip(reg["level"], reg["region_id"]) if level == "NUTS0" and rid != "PL"]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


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
