"""Greek 1991 Population Census (ELSTAT; download_elstat_greece_census1991_timeline.py) -> common format: what Greece
shows at the first step of the timeline (QUESTIONS.md Q125, the last census up to 2000).

Reads   data/raw/ellada/elstat_census1991_timeline/A1602_SAM03_TB_DC_00_1991_{15,17}_F_GR.xls
        data/raw/ellada/elstat_census2001_timeline/A1602_SAM03_TB_DC_00_2001_M02_F_GR.xls (composition of the 13
        regions in nomoi, through transform_elstat_greece_census2001_timeline.py)
Writes  <out-dir>/ellada_elstat_census1991_timeline.csv and the .labels_en.json sidecar; <out-dir> = data/processed.

De facto (πραγματικός) population on census day, 17 March 1991, both sexes (the 2001 and later censuses publish
the usual residents). Rule 3: categories as published, gaps never estimated.

  culture/citizenship_country   table 15, block "ΣΥΝΟΛΟ ΕΛΛΑΔΟΣ (ΣΥΝΟΛΟ ΠΕΡΙΟΧΩΝ)": every citizenship listed (the
                                leaves of the table: "Ελληνική", "Ελληνική και ΗΠΑ", "Ελληνική και άλλη (εκτός
                                ΗΠΑ)", each foreign citizenship, the "Λοιπών χωρών ..." rows and "Χωρίς
                                Υπηκοότητα"). Every group heading is checked against its members and the leaves
                                add up to the published total. The footnote marks are kept: "Αλβανική (1)" and
                                "Τουρκική (2)" (persons of Albanian / Turkish citizenship but Greek ethnicity,
                                as the table's footnotes say). Whole country only (NUTS 0).
  culture/citizenship_group     table 17: "Ελληνική (1)" (dual citizens included), "Ξένη", "Χωρίς υπηκοότητα" for
                                the country and each nomos; the three rows add up to the total of every area, the
                                areas of each geographic department to the department, and the country row
                                equals table 15 (Greek = its three Greek rows; stateless; total). NUTS 0, 2, 3.

Geography (boundary_version NUTS2024), same rules as the 2001 timeline source, whose nomos -> NUTS 3 table
(NOMOS_NUTS3) and region -> NUTS 2 table are reused; the nomoi of 1991 are the nomoi of 2001 (matched by name):
  - a nomos, or two whole nomoi, = one current NUTS 3 region (summed where two);
  - Attica: table 17 gives "0. ΠΕΡΙΦΕΡΕΙΑ ΠΡΩΤΕΥΟΥΣΗΣ" (Greater Athens) and "ΝΟΜΟΣ ΑΤΤΙΚΗΣ (ΥΠΟΛΟΙΠΟ)" (rest of the
    nomos of Attica): together the nomos of Attica of 1991, which was the whole region of Attica (EL30, NUTS 2).
    Neither part is a NUTS 3 region, so EL301-EL307 get 'no data' (never split); their sum, the nomos, goes at NUTS 3
    on the historic unit EL-HIST-N-ATT (ELHIST, the union of EL301-EL307: config/historic_units/el.yaml,
    pipeline/build_historic_units.py, user decision 2026-12-10). The other ELHIST NUTS 3 units get 'no data';
  - Άγιον Όρος (Mount Athos) is in no NUTS 2/3 polygon: it counts in EL only;
  - NUTS 2 = sum of the whole nomoi of the region (composition from Μ02 of 2001), NUTS 0 = the "ΣΥΝΟΛΟ ΕΛΛΑΔΟΣ"
    block as published.
Every other NUTS 0/2/3 region of the NUTS2024 catalogue gets 'no data'.

English labels (sidecar): ELSTAT publishes these tables in Greek only; the labels are plain English names chosen by
this project (the citizenship adjectives written as country names, the 1991 names kept: USSR, Yugoslavia,
Czechoslovakia, Zaire). They need review (see the source notes).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_elstat_greece_census2001_timeline as c2001  # noqa: E402

SOURCE_ID = "ellada/elstat_census1991_timeline"
RAW = schema.RAW_DIR / "ellada" / "elstat_census1991_timeline"
FILES = {t: RAW / f"A1602_SAM03_TB_DC_00_1991_{t}_F_GR.xls" for t in ("15", "17")}
STEM = "ellada_elstat_census1991_timeline"
YEAR = 1991
VERSION = "NUTS2024"
COUNTRY = "EL"
GAP_LEVELS = ("NUTS0", "NUTS2", "NUTS3")
GREEK, FOREIGN, STATELESS = "Ελληνική (1)", "Ξένη", "Χωρίς υπηκοότητα"
GREEK_ROWS_15 = ["Ελληνική", "Ελληνική και ΗΠΑ", "Ελληνική και άλλη (εκτός ΗΠΑ)"]
STATELESS_15 = "Χωρίς Υπηκοότητα"
CAPITAL = "0. ΠΕΡΙΦΕΡΕΙΑ ΠΡΩΤΕΥΟΥΣΗΣ"
REST_OF_ATTICA = "ΑΤΤΙΚΗΣ(ΥΠΟΛΟΙΠΟ)"
ATHOS = "ΑΓΙΟΝΟΡΟΣ"
ATTICA_NUTS2 = "EL30"
ATTICA_HIST, HIST_VERSION = "EL-HIST-N-ATT", "ELHIST"   # nomos of Attica (config/historic_units/el.yaml)

ENGLISH_GROUP = {GREEK: "Greek (dual Greek and other citizenship included)", FOREIGN: "Foreign",
                 STATELESS: "Stateless"}
ENGLISH = {
    "Ελληνική": "Greek", "Ελληνική και ΗΠΑ": "Greek and United States",
    "Ελληνική και άλλη (εκτός ΗΠΑ)": "Greek and other (not United States)",
    "Ισπανική": "Spain", "Πορτογαλική": "Portugal", "Αγγλική": "United Kingdom", "Βελγική": "Belgium",
    "Γαλλική": "France", "Γερμανική": "Germany", "Δανική": "Denmark", "Ιρλανδική": "Ireland", "Ιταλική": "Italy",
    "Λουξεμβούργου": "Luxembourg", "Ολλανδική": "Netherlands",
    "Αλβανική (1)": "Albania (1)", "Βουλγαρική": "Bulgaria", "Γιουγκοσλαβική": "Yugoslavia", "Ουγγρική": "Hungary",
    "Πολωνική": "Poland", "Ρουμανική": "Romania", "Ρωσική (ΕΣΣΔ)": "Russia (USSR)",
    "Τσεχοσλοβακική": "Czechoslovakia",
    "Λοιπών χωρών Κεντρικής και Ανατολικής Ευρώπης": "Other countries of Central and Eastern Europe",
    "Αυστριακή": "Austria", "Ελβετική": "Switzerland", "Κυπριακή": "Cyprus", "Μάλτας": "Malta",
    "Νορβηγική": "Norway", "Σουηδική": "Sweden", "Φινλανδική": "Finland",
    "Λοιπών Χωρών Δυτικής Ευρώπης": "Other countries of Western Europe",
    "Λιβανική": "Lebanon", "Ιορδανική": "Jordan", "Ιρακινή": "Iraq", "Ιρανική": "Iran", "Ισραηλινή": "Israel",
    "Σαουδικής Αραβίας": "Saudi Arabia", "Συριακή": "Syria", "Τουρκική (2)": "Turkey (2)", "Υεμενική": "Yemen",
    "Λοιπών χωρών Μέσης Ανατολής": "Other countries of the Middle East",
    "Βιετναμική": "Viet Nam", "Ιαπωνική": "Japan", "Ινδική": "India", "Ινδονησιακή": "Indonesia",
    "Κινεζική": "China", "Κορεατική (Νότιος)": "South Korea", "Πακιστανική": "Pakistan",
    "Ταυλάνδης (Σιάμ)": "Thailand (Siam)", "Φιλιππιννέζικη": "Philippines",
    "Λοιπών χωρών Ασίας": "Other countries of Asia",
    "Αιγυπτιακή (Η.Α.Δ.)": "Egypt (U.A.R.)", "Αλγερινή": "Algeria", "Λιβυακή": "Libya", "Μαροκινή": "Morocco",
    "Σουδανική": "Sudan", "Τυνησιακή": "Tunisia",
    "Αιθιοπική": "Ethiopia", "Ζαϊρ": "Zaire", "Ζάμπιας (Βόρειος Ροδεσία)": "Zambia (Northern Rhodesia)",
    "Κένυας": "Kenya", "Κονγκολεζική": "Congo", "Νιγηριανή": "Nigeria",
    "Νοτιοαφρικανικής Ενώσεως": "South Africa (Union of South Africa)", "Ουγκάντας": "Uganda",
    "Ζιμπάμπουε (Νότιος Ροδεσία)": "Zimbabwe (Southern Rhodesia)", "Λοιπών χωρών Αφρικής": "Other countries of Africa",
    "Αμερικανική (Η.Π.Α.)": "United States", "Αργεντινής": "Argentina", "Βενεζουέλας": "Venezuela",
    "Βραζιλιανή": "Brazil", "Καναδική": "Canada", "Κολομβιανή": "Colombia", "Μεξικανική": "Mexico",
    "Παναμαϊκή": "Panama", "Χιλιανή": "Chile", "Λοιπών χωρών Αμερικής": "Other countries of America",
    "Αυστραλιανή": "Australia", "Νεοζηλανδική": "New Zealand", "Λοιπών χωρών Ωκεανίας": "Other countries of Oceania",
    STATELESS_15: "Stateless",
}

text, number, plain = c2001.text, c2001.number, c2001.plain


def have_raw() -> bool:
    return all(p.is_file() for p in FILES.values()) and c2001.FILES["M02"].is_file()


def sheet(table: str):
    return xlrd.open_workbook(str(FILES[table])).sheet_by_index(0)


def nomos_key(name: str) -> str:
    """'ΝΟΜΟΣ  ΑΡΤΗΣ' == 'ΝΟΜΟΣ ΑΡΤΗΣ' == 'ΝΟΜΟΣΑΡΤΗΣ' (table 17 drops some spaces) -> 'ΑΡΤΗΣ'."""
    s = plain(text(re.sub(r"\(ΑΥΤΟΔΙΟΙΚΗΤΟ\)", "", name)))
    return re.sub(r"^(ΝΟΜΟΣ|ΝΟΜΑΡΧΙΑ)\s*", "", s).replace(" ", "")


def read_15() -> tuple[int, dict[str, int]]:
    """Table 15, block of the whole country -> (published total, {citizenship: value}), leaves only."""
    sh = sheet("15")
    if "Πίνακας 15" not in text(sh.cell_value(1, 1)) or text(sh.cell_value(5, 2)) != "Αμφοτέρων των φύλων":
        raise ValueError("table 15: unexpected header")
    start = next(r for r in range(sh.nrows) if text(sh.cell_value(r, 1)) == "ΣΥΝΟΛΟ ΕΛΛΑΔΟΣ")
    if text(sh.cell_value(start + 1, 1)) != "(ΣΥΝΟΛΟ ΠΕΡΙΟΧΩΝ)":
        raise ValueError("table 15: first block is not the whole country")
    end = next(r for r in range(start + 1, sh.nrows) if text(sh.cell_value(r, 1)).startswith("α. ΑΣΤΙΚΕΣ"))
    runs: list[list[tuple[str, int]]] = [[]]          # runs of consecutive rows with a figure
    for r in range(start + 2, end):
        name, v = text(sh.cell_value(r, 1)), sh.cell_value(r, 2)
        if name and v != "":
            runs[-1].append((name, number(v, f"table 15 {name}")))
        elif runs[-1]:
            runs.append([])
    runs = [run for run in runs if run]
    if runs[0][0][0] != "ΣΥΝΟΛΟ" or len(runs[0]) != 1 or runs[-1] != [(STATELESS_15, runs[-1][0][1])]:
        raise ValueError("table 15: unexpected first / last rows")
    total, leaves, headings = runs[0][0][1], {}, {}
    pending: list[tuple[str, int]] = []                # one-row runs: headings waiting for their members
    for run in runs[1:-1]:
        if len(run) == 1:
            pending.append(run[0])
            continue
        if not pending or pending[-1][1] != sum(v for _, v in run):
            raise ValueError(f"table 15: rows {run[0][0]}... do not add up to their heading {pending[-1:]}")
        headings[pending[-1][0]] = pending[-1][1]
        for name, v in run:
            if name in leaves:
                raise ValueError(f"table 15: {name} twice")
            leaves[name] = v
    leaves[STATELESS_15] = runs[-1][0][1]
    if sum(leaves.values()) != total:
        raise ValueError(f"table 15: citizenships add up to {sum(leaves.values())}, published total {total}")
    # upper headings (rest of Europe, Asia, Africa) = sum of the group headings that follow them
    for i, (name, v) in enumerate(pending):
        if name in headings:
            continue
        acc = 0
        for member, mv in pending[i + 1:]:
            if member not in headings or acc >= v:
                break
            acc += mv
        if acc != v:
            raise ValueError(f"table 15: heading {name} ({v}) != the groups that follow it ({acc})")
    return total, leaves


def read_17() -> tuple[dict, dict[str, list[str]]]:
    """Table 17 -> ({area name: (total, {Greek, foreign, stateless})}, {department: [area names]})."""
    sh = sheet("17")
    if "Πίνακας 17" not in text(sh.cell_value(1, 1)) or text(sh.cell_value(5, 2)) != "Αμφοτέρων των φύλων":
        raise ValueError("table 17: unexpected header")
    areas: dict[str, tuple[int, dict[str, int]]] = {}
    departments: dict[str, list[str]] = {}
    name, total, parts, dep = None, None, {}, None
    for r in range(6, sh.nrows):
        label, v = text(sh.cell_value(r, 1)), sh.cell_value(r, 2)
        if not label:
            continue
        if v == "":
            name, total, parts = label, None, {}
            if re.match(r"\d+\. ", label):
                dep = label
                departments[dep] = []
            elif re.match(r"\d+\.\d+ ", label):
                departments[dep].append(label)
            elif label != "ΣΥΝΟΛΟ ΕΛΛΑΔΟΣ":
                raise ValueError(f"table 17: unexpected row {label}")
        elif label == "ΣΥΝΟΛΟ":
            total = number(v, f"table 17 {name}")
        elif label in (GREEK, FOREIGN, STATELESS):
            parts[label] = number(v, f"table 17 {name} {label}")
            if len(parts) == 3:
                if sum(parts.values()) != total or name in areas:
                    raise ValueError(f"table 17 {name}: {parts} != {total}")
                areas[name] = (total, dict(parts))
        else:
            raise ValueError(f"table 17: unexpected row {label}")
    for dep, members in departments.items():
        if members and any(sum(areas[m][1][c] for m in members) != areas[dep][1][c]
                           for c in (GREEK, FOREIGN, STATELESS)):
            raise ValueError(f"table 17: nomoi of {dep} do not add up")
    return areas, departments


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str, keep_default_na=False)
    el = reg[reg["region_id"].str.startswith(COUNTRY)]
    total15, national = read_15()
    areas, departments = read_17()
    _, _, m02_nomoi = c2001.read_m02()               # {2001 nomos code: (region code, name, total)}
    code_of = {nomos_key(name): code for code, (_, name, _) in m02_nomoi.items()}

    country_total, country = areas["ΣΥΝΟΛΟ ΕΛΛΑΔΟΣ"]
    if (country_total != total15 or country[GREEK] != sum(national[c] for c in GREEK_ROWS_15)
            or country[STATELESS] != national[STATELESS_15]
            or country[FOREIGN] != total15 - country[GREEK] - country[STATELESS]):
        raise ValueError("tables 15 and 17 disagree for the whole country")
    leaves = [a for a in areas if re.match(r"\d+\.\d+ ", a)] + [CAPITAL]
    for c in (GREEK, FOREIGN, STATELESS):
        if sum(areas[a][1][c] for a in leaves) != country[c]:
            raise ValueError(f"table 17: areas do not add up to the country for {c}")

    def add(acc: dict, part: dict) -> None:
        for k, v in part.items():
            acc[k] = acc.get(k, 0) + v

    n2: dict[str, dict] = {}
    n3: dict[str, dict] = {}
    seen = set()
    for a in leaves:
        part = areas[a][1]
        if a == CAPITAL:
            add(n2.setdefault(ATTICA_NUTS2, {}), part)
            add(n3.setdefault(ATTICA_HIST, {}), part)
            continue
        k = nomos_key(a.split(" ", 1)[1])
        if k == REST_OF_ATTICA:
            add(n2.setdefault(ATTICA_NUTS2, {}), part)
            add(n3.setdefault(ATTICA_HIST, {}), part)
            continue
        if k == ATHOS:
            continue                                   # in no NUTS 2 / NUTS 3 polygon: country figure only
        code = code_of.get(k)
        if code is None or code in seen or c2001.NOMOS_NUTS3.get(code) is None:
            raise ValueError(f"table 17: nomos {a} not matched to a 2001 nomos / NUTS 3 region")
        seen.add(code)
        add(n2.setdefault(c2001.REGION_NUTS2[m02_nomoi[code][0]], {}), part)
        add(n3.setdefault(c2001.NOMOS_NUTS3[code], {}), part)
    expected = {c for c, n in c2001.NOMOS_NUTS3.items() if n is not None and not c.startswith("A")}
    if seen != expected:
        raise ValueError(f"nomoi of 2001 missing in 1991: {sorted(expected - seen)}")
    if set(n2) != set(el.loc[el["level"] == "NUTS2", "region_id"]):
        raise ValueError("the nomoi do not cover the 13 NUTS 2 regions")
    if not set(n3) - {ATTICA_HIST} <= set(el.loc[el["level"] == "NUTS3", "region_id"]):
        raise ValueError("unknown NUTS 3 codes")

    rows = []

    def write(rid: str, level: str, variable: str, part: dict[str, int]) -> None:
        total = sum(part.values())
        bv = HIST_VERSION if rid == ATTICA_HIST else VERSION
        rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer="culture",
                         variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                    for c, v in part.items() if v)

    write(COUNTRY, "NUTS0", "citizenship_country", national)
    write(COUNTRY, "NUTS0", "citizenship_group", country)
    for rid, part in sorted(n2.items()):
        write(rid, "NUTS2", "citizenship_group", part)
    for rid, part in sorted(n3.items()):
        write(rid, "NUTS3", "citizenship_group", part)
    have = {(r["variable"], r["region_id"]) for r in rows}
    hist = pd.read_csv(schema.BOUNDARIES_DIR / f"{HIST_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat = pd.concat([reg, hist[hist["level"] == "NUTS3"]])
    gaps = [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer="culture", variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, levels in (("citizenship_country", ("NUTS0",)), ("citizenship_group", GAP_LEVELS))
            for bv, level, rid in zip(cat["boundary_version"], cat["level"], cat["region_id"])
            if level in levels and (variable, rid) not in have]
    missing = set(national) - set(ENGLISH)
    if missing:
        raise ValueError(f"no English label for {sorted(missing)}")
    labels = {"citizenship_country": {c: ENGLISH[c] for c in sorted(national)},
              "citizenship_group": dict(ENGLISH_GROUP)}
    print("national total", total15, "| NUTS2", len(n2), "| NUTS3", len(n3), "| no data", len(gaps))
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, labels = transform()
    out = args.out_dir / f"{STEM}.csv"
    df.to_csv(out, index=False)
    (args.out_dir / f"{STEM}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows; regions", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
