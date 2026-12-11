"""Czech census 2001 (ČSÚ, SLDB 2001; download_czso_czechia_census2001_timeline.py) -> common format, for the timeline
(QUESTIONS.md Q84).

Reads   data/raw/cesko/czso_census2001_timeline/{e-4107-03.txt (pdftotext -table of the PDF), 810pa02.xls,
        810pa06.xls, 810pd01.xls (English labels only)}
Writes  data/processed/cesko_czso_census2001_timeline.csv and the .labels_en.json sidecar

Table 111 of "Základní informace o okresech a krajích" (one page per territory; columns males | females | total |
%), usually resident population of 1 March 2001:
  culture/citizenship  "Osoby se státním občanstvím": Česká republika, Slovenská republika, státy EU, ostatní
  culture/ethnicity    "Obyvatelstvo podle národnosti": 10 nationalities, ostatní, nezjištěna (one answer per row:
                       persons who declared two nationalities are counted under the first one, as published)
  religion/religion    "Obyv. podle náboženského vyznání": the 8 listed churches and "ostatní a nepřesně určené"
                       (together = "věřící", the believers, a subtotal that is not an item), "bez vyznání",
                       "nezjištěno"
Each partition must add up exactly to "Obyvatelstvo úhrnem" (checked), and every row's males + females must equal its
total (checked: guards against a misread line); share = value / total; '-' is zero. Nothing is hidden, so there is no
residual. `category` = the Czech row label as printed (abbreviations included). English labels: ČSÚ's own English
names of the same categories in its bilingual SLDB 2001 tables (A.2, A.6, D.1 of the Ostrava regional office; matched
through FULL_NAME below), otherwise the label of the same nationality in the 2011 timeline sidecar, otherwise ENGLISH.

Geography: the territorial structure of 1 March 2001: the country (NUTS0 CZ), the 14 kraje (NUTS 3) and the 8
cohesion regions (NUTS 2) as sums of their kraje. Kraj boundaries changed later (user decision 2026-12-10, hybrid
rule; sizes measured by pipeline/historic_members_cz.py with ČSÚ's municipal populations of 1 January 2001):
  - 1 Jan 2005, Act No. 387/2004 Coll.: 25 municipalities moved from Vysočina to Jihomoravský kraj (1.36 % of
    Vysočina) -> both kraje go on their historic units CZ-HIST-2001-CZ063 / CZ-HIST-2001-CZ064 (CZHIST, HISTORIC);
    3 municipalities moved from Moravskoslezský to Olomoucký kraj (0.35 % / 0.70 %) -> today's codes with a note;
  - 1 Jan 2016, Act No. 15/2015 Coll. § 7 (military areas): land of Brdy, Hradiště, Březina and Libavá handed to
    municipalities across kraj boundaries (at most 0.2 % of any kraj) -> today's codes with a note.
Every region on today's code whose territory differed (NOTED) must stay under 1 % (checked with
historic_members_cz.shares when the population file is present); the notes are in config/territory_notes/cz.yaml.
The okresy are not used (many municipalities changed okres on 1 Jan 2007). Every other region of the levels used gets
'no data'.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import historic_members_cz as hc  # noqa: E402

SOURCE_ID = "cesko/czso_census2001_timeline"
RAW = schema.RAW_DIR / "cesko" / "czso_census2001_timeline"
TEXT = RAW / "e-4107-03.txt"
OUT = schema.PROCESSED_DIR / "cesko_czso_census2001_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "cesko_czso_census2001_timeline.labels_en.json"
LABELS_2011 = schema.PROCESSED_DIR / "cesko_czso_census2011_timeline.labels_en.json"
YEAR = 2001
TOTAL = "Obyvatelstvo úhrnem"
BELIEVERS = "věřící"
# section heading -> (layer, variable, expected rows in order); rows not listed here (subtotals) are not items
SECTIONS = {
    "Osoby se státním občanstvím:": ("culture", "citizenship",
                                     ["Česká republika", "Slovenská republika", "státy EU", "ostatní"]),
    "Obyvatelstvo podle národnosti:": ("culture", "ethnicity",
                                       ["česká", "moravská", "slezská", "slovenská", "romská", "polská", "německá",
                                        "ruská", "ukrajinská", "vietnamská", "ostatní", "nezjištěna"]),
    "Obyv. podle náboženského vyznání:": ("religion", "religion",
                                          ["Církev římskokatolická", "Církev československá husitská",
                                           "Českobratr. církev evangelická", "Slezská církev evangelická a. v.",
                                           "Pravoslavná církev v čes. zemích", "Náb. spol. Svědkové Jehovovi",
                                           "Církev adventistů sedmého dne", "Starokatolická církev v ČR",
                                           "ostatní a nepřesně určené", "bez vyznání", "nezjištěno"]),
}
OTHER_HEADINGS = ("Osoby podle způsobu bydlení:",)
CHURCHES = SECTIONS["Obyv. podle náboženského vyznání:"][2][:9]       # = věřící
KRAJ_ALIASES = {"Vysočina": "Kraj Vysočina"}                          # name in table 111 -> NUTS 2024 name
HISTORIC = {"CZ063": "CZ-HIST-2001-CZ063", "CZ064": "CZ-HIST-2001-CZ064"}   # kraj of 2001 -> CZHIST unit
NOTED = {"CZ020", "CZ032", "CZ041", "CZ042", "CZ071", "CZ080", "CZ02", "CZ03", "CZ06", "CZ07", "CZ08"}
NUTS2_SUMS = {"CZ01": ["CZ010"], "CZ02": ["CZ020"], "CZ03": ["CZ031", "CZ032"], "CZ04": ["CZ041", "CZ042"],
              "CZ05": ["CZ051", "CZ052", "CZ053"], "CZ06": ["CZ063", "CZ064"], "CZ07": ["CZ071", "CZ072"],
              "CZ08": ["CZ080"]}
# row label of table 111 -> label of the same category in ČSÚ's bilingual tables (file, Czech column, English column)
FULL_NAME = {
    "citizenship": ("810pa02.xls", 0, 5, {"Česká republika": "z toho: České republiky",
                                          "Slovenská republika": "Slovenské republiky"}),
    "ethnicity": ("810pd01.xls", 0, 16, {"česká": "české", "moravská": "moravské", "slezská": "slezské",
                                         "slovenská": "slovenské"}),
    "religion": ("810pa06.xls", 0, 4, {
        "Církev římskokatolická": "Církev římskokatolická",
        "Církev československá husitská": "Církev československá husitská",
        "Českobratr. církev evangelická": "Českobratrská církev evangelická",
        "Slezská církev evangelická a. v.": "Slezská církev evangelická augsburského vyznání",
        "Pravoslavná církev v čes. zemích": "Pravoslavná církev v českých zemích",
        "Náb. spol. Svědkové Jehovovi": "Náboženská společnost Svědkové Jehovovi",
        "Církev adventistů sedmého dne": "Církev Adventistů sedmého dne",
        "Starokatolická církev v ČR": "Starokatolická církev v ČR",
        "ostatní a nepřesně určené": "ostatní a nepřesně určené",
        "bez vyznání": "bez vyznání", "nezjištěno": "nezjištěno"}),
}
ENGLISH = {   # plain English where neither ČSÚ's bilingual tables nor the 2011 sidecar have the category
    "citizenship": {"státy EU": "EU states", "ostatní": "Other"},
    "ethnicity": {"ruská": "Russian", "ostatní": "Other", "nezjištěna": "Not identified"},
}
# label (words separated by at most two blanks: a wider gap means the line went on into the right-hand page) and the
# first three figures (males, females, total)
ROW = re.compile(r"^(\S+(?: {1,2}\S+)*?)\s{2,}(-|\d+)\s+(-|\d+)\s+(-|\d+)(?:\s|$)")


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", str(s)).strip()


def pages() -> dict[str, dict[str, int]]:
    """{territory name: {row label: total}} for every table-111 page."""
    out: dict[str, dict[str, int]] = {}
    for page in TEXT.read_text(encoding="utf-8").split("\f"):
        if "Tab. č. 111" not in page:
            continue
        head = next(line for line in page.splitlines() if "podle pohlaví a podle druhu pobytu," in line)
        name = clean(head.split("podle pohlaví a podle druhu pobytu,", 1)[1].split("podle pohlaví a podle", 1)[0])
        rows: dict[str, int] = {}
        section = None
        for line in page.splitlines():
            heading = next((h for h in (*SECTIONS, *OTHER_HEADINGS) if line.startswith(h)), None)
            if heading:             # the right-hand page (table 112) may continue on the same line
                section = heading
                continue
            m = ROW.match(line)
            if not m:
                continue
            label = clean(m.group(1))
            males, females, total = (0 if v == "-" else int(v) for v in m.group(2, 3, 4))
            if males + females != total:
                raise ValueError(f"{name}, {label!r}: {males} + {females} != {total}")
            key = label if label == TOTAL or label == BELIEVERS else f"{section}|{label}"
            if key in rows:
                raise ValueError(f"{name}: row {key!r} twice")
            rows[key] = total
        if name in out:
            raise ValueError(f"territory {name!r} twice")
        out[name] = rows
    return out


def bilingual(variable: str) -> dict[str, str]:
    """{table-111 label: ČSÚ English} through FULL_NAME."""
    book, cz_col, en_col, names = FULL_NAME[variable]
    x = pd.read_excel(RAW / book, header=None, dtype=str)
    en = {}
    for cz, e in zip(x[cz_col], x[en_col]):
        if isinstance(cz, str) and isinstance(e, str):
            en.setdefault(clean(cz), clean(e))
    missing = [full for full in names.values() if full not in en]
    if missing:
        raise ValueError(f"{book}: no English label for {missing}")
    return {label: en[full] for label, full in names.items()}


def check_small() -> None:
    """The regions kept on today's code (NOTED) changed by less than 1 %, the historic ones by more (Vysočina)."""
    if not hc.OBY.exists():
        return
    shares = hc.shares(YEAR)
    big = {r for r, v in shares.items() if v >= hc.SMALL}
    if big - set(HISTORIC) or not set(shares) - set(HISTORIC) <= NOTED or "CZ063" not in big:
        raise ValueError(f"{YEAR}: territorial changes {shares} do not match HISTORIC/NOTED")


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    cz = reg[reg["region_id"].str.startswith("CZ")]
    nuts3_by_name = {n: r for lv, n, r in zip(cz["level"], cz["name"], cz["region_id"]) if lv == "NUTS3"}
    data = pages()
    if len(data) != 106:     # the country, 14 kraje, 76 okresy and the 15 districts of Prague ("Okres Praha 1"...)
        raise ValueError(f"{len(data)} territories (expected 106)")
    country = data.pop("Česká republika")
    kraje = {}
    for name, rows in data.items():
        if name.startswith("Okres "):
            continue
        rid = nuts3_by_name.get(KRAJ_ALIASES.get(name, name))
        if rid is None:
            raise ValueError(f"kraj {name!r} without a NUTS 3 region of that name")
        kraje[rid] = rows
    if len(kraje) != 14:
        raise ValueError(f"{len(kraje)} kraje")
    for key in country:
        if sum(r[key] for r in kraje.values()) != country[key]:
            raise ValueError(f"{key}: kraje do not add up to the country")

    check_small()
    units = {"CZ": country} | {HISTORIC.get(rid, rid): r for rid, r in kraje.items()}
    for n2, parts in NUTS2_SUMS.items():
        units[n2] = {k: sum(kraje[p][k] for p in parts) for k in country}
    en2011 = json.loads(LABELS_2011.read_text(encoding="utf-8")) if LABELS_2011.is_file() else {}
    rows, labels = [], {}
    for heading, (layer, variable, items) in SECTIONS.items():
        for rid, r in units.items():
            got = [k.split("|", 1)[1] for k in r if k.startswith(heading + "|")]
            if got != items:
                raise ValueError(f"{rid} {variable}: rows {got}")
            total = r[TOTAL]
            cats = {c: r[f"{heading}|{c}"] for c in items}
            if sum(cats.values()) != total:
                raise ValueError(f"{rid} {variable}: {sum(cats.values())} != total {total}")
            if variable == "religion" and sum(cats[c] for c in CHURCHES) != r[BELIEVERS]:
                raise ValueError(f"{rid}: churches do not add up to the believers")
            level = "NUTS0" if rid == "CZ" else "NUTS2" if len(rid) == 4 else "NUTS3"
            bv = hc.VERSION if rid in HISTORIC.values() else "NUTS2024"
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer,
                          variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                     for c, v in cats.items() if v]
        official = bilingual(variable)
        old = {k.replace("národnost ", ""): v for k, v in en2011.get(variable, {}).items()}
        labels[variable] = {c: official.get(c) or old.get(c) or ENGLISH.get(variable, {}).get(c, "") for c in items}
        print(variable, len(units), "regions; CZ:", {c: country[f"{heading}|{c}"] for c in items[:3]}, "...")
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for layer, variable, _ in SECTIONS.values()
            for level, rid in zip(reg["level"], reg["region_id"])
            if level in ("NUTS0", "NUTS2", "NUTS3") and (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def have_raw() -> bool:
    return all((RAW / f).is_file() for f in ("e-4107-03.txt", "810pa02.xls", "810pa06.xls", "810pd01.xls"))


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
