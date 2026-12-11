"""Greek 2011 Population and Housing Census (ELSTAT; download_elstat_greece_census2011_timeline.py) -> common format,
older year for the timeline (QUESTIONS.md Q84).

Reads   data/raw/ellada/elstat_census2011_timeline/A1602_SAM03_TB_DC_00_2011_{A01,A04,B07}_F_GR.xls
Writes  data/processed/ellada_elstat_census2011_timeline.csv and the .labels_en.json sidecar

Tables (resident population, census of May 2011 as revised on 20-3-2014; sex = both sexes, age / marital status =
total; rule 3: categories as published, gaps never estimated):
  - Α04 citizenship -> culture/citizenship_country, the country and the 13 regions. Leaves = every citizenship row
    ("2.1.NN." EU member states, Greece included, and "2.2.K.NN." other countries by continent, "Λοιπά κράτη" =
    other countries of the continent) + "Δε δήλωσε (ξένη υπηκοότητα)" (foreign citizenship, country not stated) +
    "Χωρίς υπηκοότητα ή αδιευκρίνιστη υπηκοότητα" (stateless or citizenship not specified). The group rows
    ("2.1.", "2.2.K.") are checked against their members and left out. Countries with no resident in a region are
    not printed there (= 0). "Λοιπά κράτη" appears under five continents: written "<continent row>: Λοιπά κράτη"
    (the only change to a published label; the label alone would be the same category five times).
    "Ελλάδα(1)" keeps its footnote mark as published: (1) = dual citizens (Greek and other) included.
  - Β07 citizenship group -> culture/citizenship_group, the country, the regions and the 74 regional units:
    "Ελλάδα(1)", "Χώρες ΕΕ" (EU countries other than Greece), "Χώρες Λοιπής Ευρώπης", "Χώρες Ασίας" and "Λοιπές
    χώρες / Χωρίς υπηκοότητα ή αδιευκρίνιστη υπηκοότητα ή δε δήλωσε" (subtotal "Ξένες χώρες / Σύνολο" checked and
    left out). The groups are checked against Α04 for the country and every region.
  - Α01 place of birth -> culture/place_of_birth, the country and the 13 regions: the 13 regions of Greece and
    "Χώρα εξωτερικού" (abroad). The column header "Περιφέρεια Πελοποννή-σου" is written "Περιφέρεια Πελοποννήσου"
    (a hyphenation of the printed header, not part of the name; same fix as LABEL_FIXES in the Cyprus 2011 source).
Every partition adds up exactly to its published total, and the three tables have the same total in every region.

Geography (boundary_version NUTS2024, the version of the national timeline sources):
  - NUTS0 EL = the "ΣΥΝΟΛΟ ΧΩΡΑΣ" row, as published. It includes Mount Athos (Agion Oros, self-governed), which
    Eurostat also counts in the Greek total (the NUTS 2 regions add up to the country minus Athos in the 2021 census
    hub tables) although no NUTS polygon covers it (ELZZZ in LAU2024.nuts2024.csv).
  - Regional units (Kallikratis, 2011; unchanged by the 2019 municipal reform, which split municipalities within
    them) -> NUTS 3: the last two digits of ELSTAT's regional-unit code are the regional-unit number that opens the
    Greek LAU2024 codes (EL_<RU><municipality><community>), and data/boundaries/LAU2024.nuts2024.csv gives one NUTS 3
    region for each of them (checked: every regional unit maps to exactly one NUTS 3 region, every Greek NUTS 3
    region gets at least one unit, and each unit's region code agrees with the NUTS 2 of its NUTS 3). NUTS 3 = sum
    of its regional units. ELSTAT's "ΧΑΛΚΙΔΙΚΗΣ ΚΑΙ ΑΓΙΟ ΟΡΟΣ (ΑΥΤΟΔΙΟΙΚΗΤΟ)" (RU 13) includes Mount Athos, which
    is not in EL527 Χαλκιδική (Athos is LAU EL_99010000 -> ELZZZ) and is not published separately (Β09 joins it
    with the municipality of Aristotelis): EL527 gets 'no data' and the regional unit as published goes on the
    historic unit EL-HIST-RU-13 (ELHIST: EL527 plus the LAU of Mount Athos, config/historic_units/el.yaml,
    pipeline/historic_members_el.py, user decision 2026-12-10). Mount Athos holds 1.7 % of the people of EL527 +
    Athos (1 746 of 103 831, POPULATION column of the Eurostat LAU 2024 - NUTS 2024 file, i.e. the 2021 census; the
    2011 tables used here give no figure for Athos alone), above the 1 % limit of a territory note. The other ELHIST
    NUTS 3 units get 'no data' in citizenship_group.
  - Regions (Περιφέρειες) -> NUTS 2 through their regional units. Central Macedonia (code 112) includes Mount Athos
    (its regional units, Athos included, add up to it; checked), while EL52 does not. Mount Athos holds 0.1 % of the
    people of EL52 + Athos (1 746 of 1 795 669, same Eurostat LAU file, measured by pipeline/historic_members_el.py),
    so Central Macedonia is written on EL52 as published, with a territory note (config/territory_notes/el.yaml,
    user decision 2026-12-10: small change). The other 12 regions are written as published (= the sum of their
    units; checked).
  - Municipalities (Β09, Β02) are not used: the project has no geometry of the 2011 municipalities (the Greek
    LAU2024 units are local communities, finer than the published figures).
Every other NUTS0/2/3 region of the NUTS2024 catalogue gets 'no data' in the three variables.

English labels (sidecar): ELSTAT publishes these tables in Greek only, so the labels are the plain English names
(country names in the usual English form, the 2011 Greek names translated literally: "Πρώην Γιουγκοσλαβική
Δημοκρατία της Μακεδονίας" = "Former Yugoslav Republic of Macedonia", "Ταϊβάν Επαρχία της Κίνας" = "Taiwan, Province
of China"); region names from the NUTS2024 catalogue (name_en).
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "ellada/elstat_census2011_timeline"
RAW = schema.RAW_DIR / "ellada" / "elstat_census2011_timeline"
FILES = {t: RAW / f"A1602_SAM03_TB_DC_00_2011_{t}_F_GR.xls" for t in ("A01", "A04", "B07")}
OUT = schema.PROCESSED_DIR / "ellada_elstat_census2011_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "ellada_elstat_census2011_timeline.labels_en.json"
YEAR = 2011
VERSION = "NUTS2024"
COUNTRY = "EL"
GAP_LEVELS = ("NUTS0", "NUTS2", "NUTS3")
ATHOS_RU = "13"            # ELSTAT regional unit "Chalkidiki and Agion Oros" (Mount Athos included)
ATHOS_LAU_RU = "99"        # LAU2024 regional-unit number of Mount Athos (-> ELZZZ, outside every NUTS region)
ATHOS_HIST, HIST_VERSION = "EL-HIST-RU-13", "ELHIST"   # RU 13 with Mount Athos (config/historic_units/el.yaml)
VARIABLES = {"citizenship_country": "A04", "citizenship_group": "B07", "place_of_birth": "A01"}
LABEL_FIXES = {"Περιφέρεια Πελοποννή-σου": "Περιφέρεια Πελοποννήσου"}
OTHER = "Λοιπά κράτη"

# Α04 group rows -> English (used for the "<group>: Λοιπά κράτη" labels)
GROUPS_EN = {
    "Κράτη μέλη ΕΕ": "EU member states",
    "Ευρωπαϊκά κράτη εκτός ΕΕ": "European countries outside the EU",
    "Αφρική": "Africa",
    "Καραϊβική, Νότια ή Κεντρική Αμερική": "Caribbean, South or Central America",
    "Βόρεια Αμερική": "North America",
    "Ασία": "Asia",
    "Ωκεανία": "Oceania",
}
# Plain English names of the published categories (ELSTAT has no English edition of these tables)
ENGLISH = {
    "Βέλγιο": "Belgium", "Βουλγαρία": "Bulgaria", "Τσεχική Δημοκρατία": "Czech Republic", "Δανία": "Denmark",
    "Γερμανία": "Germany", "Εσθονία": "Estonia", "Ιρλανδία": "Ireland",
    "Ελλάδα(1)": "Greece (dual Greek and other citizenship included)",
    "Ισπανία": "Spain", "Γαλλία": "France", "Ιταλία": "Italy", "Κύπρος": "Cyprus", "Λετονία": "Latvia",
    "Λιθουανία": "Lithuania", "Λουξεμβούργο": "Luxembourg", "Ουγγαρία": "Hungary", "Μάλτα": "Malta",
    "Κάτω Χώρες": "Netherlands", "Αυστρία": "Austria", "Πολωνία": "Poland", "Πορτογαλία": "Portugal",
    "Ρουμανία": "Romania", "Σλοβενία": "Slovenia", "Σλοβακία": "Slovakia", "Φινλανδία": "Finland",
    "Σουηδία": "Sweden", "Ηνωμένο Βασίλειο": "United Kingdom",
    "Αλβανία": "Albania", "Λευκορωσία": "Belarus", "Κροατία": "Croatia",
    "Πρώην Γιουγκοσλαβική Δημοκρατία της Μακεδονίας": "Former Yugoslav Republic of Macedonia",
    "Ισλανδία": "Iceland", "Μολδαβία": "Moldova", "Μαυροβούνιο": "Montenegro", "Νορβηγία": "Norway",
    "Βοσνία-Ερζεγοβίνη": "Bosnia and Herzegovina", "Ρωσική Ομοσπονδία": "Russian Federation", "Σερβία": "Serbia",
    "Ελβετία": "Switzerland", "Ουκρανία": "Ukraine",
    "Αλγερία": "Algeria", "Μπουρκίνα Φάσο": "Burkina Faso", "Μπουρούντι": "Burundi", "Καμερούν": "Cameroon",
    "Κομόρες": "Comoros", "Κονγκό": "Congo", "Ακτή Ελεφαντοστού": "Côte d'Ivoire", "Αίγυπτος": "Egypt",
    "Ερυθραία": "Eritrea", "Αιθιοπία": "Ethiopia", "Γκάμπια": "Gambia", "Γκάνα": "Ghana", "Γουινέα": "Guinea",
    "Κένυα": "Kenya", "Λιβύη": "Libya", "Μαδαγασκάρη": "Madagascar", "Μαυριτανία": "Mauritania",
    "Μαυρίκιος": "Mauritius", "Μαρόκο": "Morocco", "Νιγηρία": "Nigeria", "Ρουάντα": "Rwanda",
    "Σενεγάλη": "Senegal", "Σεϋχέλλες": "Seychelles", "Σιέρα Λεόνε": "Sierra Leone", "Σομαλία": "Somalia",
    "Νότια Αφρική": "South Africa", "Σουδάν": "Sudan", "Τυνησία": "Tunisia", "Ουγκάντα": "Uganda",
    "Τανζανία": "Tanzania", "Ζιμπάμπουε": "Zimbabwe",
    "Αργεντινή": "Argentina", "Βραζιλία": "Brazil", "Χιλή": "Chile", "Κολομβία": "Colombia", "Κούβα": "Cuba",
    "Δομινικανή Δημοκρατία": "Dominican Republic", "Ισημερινός": "Ecuador", "Ελ Σαλβαδόρ": "El Salvador",
    "Ονδούρα": "Honduras", "Μεξικό": "Mexico", "Νικαράγουα": "Nicaragua", "Παναμάς": "Panama",
    "Παραγουάη": "Paraguay", "Περού": "Peru", "Ουρουγουάη": "Uruguay", "Βενεζουέλα": "Venezuela",
    "Καναδάς": "Canada", "Ηνωμένες Πολιτείες της Αμερικής": "United States of America",
    "Αφγανιστάν": "Afghanistan", "Αρμενία": "Armenia", "Αζερμπαϊτζάν": "Azerbaijan", "Μπαγκλαντές": "Bangladesh",
    "Κίνα": "China", "Γεωργία": "Georgia", "Ινδία": "India", "Ινδονησία": "Indonesia", "Ιράκ": "Iraq",
    "Ιράν": "Iran", "Ισραήλ": "Israel", "Ιαπωνία": "Japan", "Ιορδανία": "Jordan", "Καζακστάν": "Kazakhstan",
    "Βόρεια Κορέα": "North Korea", "Νότια Κορέα": "South Korea", "Κιργιζία": "Kyrgyzstan", "Λίβανος": "Lebanon",
    "Μαλαισία": "Malaysia", "Νεπάλ": "Nepal", "Πακιστάν": "Pakistan", "Φιλιππίνες": "Philippines",
    "Σαουδική Αραβία": "Saudi Arabia", "Σιγκαπούρη": "Singapore", "Σρι Λάνκα": "Sri Lanka", "Συρία": "Syria",
    "Ταϊβάν Επαρχία της Κίνας": "Taiwan, Province of China", "Ταϊλάνδη": "Thailand", "Τουρκία": "Turkey",
    "Τουρκμενιστάν": "Turkmenistan", "Ουζμπεκιστάν": "Uzbekistan", "Βιετνάμ": "Viet Nam",
    "Αυστραλία": "Australia", "Νέα Ζηλανδία": "New Zealand",
    "Δε δήλωσε (ξένη υπηκοότητα)": "Not stated (foreign citizenship)",
    "Χωρίς υπηκοότητα ή αδιευκρίνιστη υπηκοότητα": "Stateless or citizenship not specified",
    # Β07 groups
    "Χώρες ΕΕ": "EU countries (other than Greece)",
    "Χώρες Λοιπής Ευρώπης": "Other European countries",
    "Χώρες Ασίας": "Asian countries",
    "Λοιπές χώρες / Χωρίς υπηκοότητα ή αδιευκρίνιστη υπηκοότητα ή δε δήλωσε":
        "Other countries / stateless, citizenship not specified or not stated",
    # Α01
    "Χώρα εξωτερικού": "Abroad (foreign country)",
}


def have_raw() -> bool:
    return all(p.is_file() for p in FILES.values())


def text(v) -> str:
    return " ".join(str(v).split())


def number(v, where: str) -> int:
    if isinstance(v, float) and v >= 0 and v == int(v):
        return int(v)
    raise ValueError(f"{where}: unexpected value {v!r}")


def key(name: str) -> str:
    """Accent- and case-insensitive key of a region name ('ΠΕΡΙΦΕΡΕΙΑ ... (Έδρα: ...)' == 'Περιφέρεια ...')."""
    name = re.sub(r"\(Έδρα:.*\)", "", LABEL_FIXES.get(text(name), text(name)))
    out = "".join(c for c in unicodedata.normalize("NFD", name) if not unicodedata.combining(c)).upper().strip()
    return out.replace("ΝΗΣΙΩΝ", "ΝΗΣΩΝ")   # "Ιόνιων Νησιών" (header) = "ΙΟΝΙΩΝ ΝΗΣΩΝ" (row): spelling variants


def sheet(table: str):
    return xlrd.open_workbook(str(FILES[table])).sheet_by_index(0)


def ru_nuts3() -> dict[str, str]:
    """LAU2024 regional-unit number (2 digits) -> NUTS 3 code (Greece)."""
    m = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    m = m[m["lau_id"].str.startswith("EL_")]
    out: dict[str, set] = {}
    for lau, n3 in zip(m["lau_id"], m["nuts3"]):
        out.setdefault(lau[3:5], set()).add(n3)
    bad = {ru: s for ru, s in out.items() if len(s) != 1}
    if bad:
        raise ValueError(f"regional units in more than one NUTS 3 region: {bad}")
    return {ru: s.pop() for ru, s in out.items()}


def read_b07() -> tuple[dict, dict, dict]:
    """Β07 -> ({code: (level, name)}, {code: (total, {group: value})}, {region code: [RU codes]})."""
    sh = sheet("B07")
    head = [text(sh.cell_value(r, c)) for r in (2, 3, 4) for c in range(10)]
    expect = ["Και των δύο φύλων", "Σύνολο", "Ελλάδα(1)", "Ξένες χώρες", "Σύνολο", "Χώρες ΕΕ",
              "Χώρες Λοιπής Ευρώπης", "Χώρες Ασίας",
              "Λοιπές χώρες / Χωρίς υπηκοότητα ή αδιευκρίνιστη υπηκοότητα ή δε δήλωσε"]
    if [h for h in head if h and h not in ("Επίπεδο", "Γεωγραφικός κωδικός", "Τόπος μόνιμης διαμονής")] != expect:
        raise ValueError(f"B07: unexpected header {head}")
    groups = [text(sh.cell_value(3, 4))] + [text(sh.cell_value(4, c)) for c in range(6, 10)]
    names, data, units = {}, {}, {}
    region = None
    for r in range(7, sh.nrows):
        lv, code, name = sh.cell_value(r, 0), text(sh.cell_value(r, 1)), text(sh.cell_value(r, 2))
        if lv == "" or not code:                           # blank and footnote rows
            continue
        where = f"B07 {code}"
        total = number(sh.cell_value(r, 3), where)
        vals = [number(sh.cell_value(r, c), where) for c in (4, 6, 7, 8, 9)]
        if number(sh.cell_value(r, 5), where) != sum(vals[1:]) or sum(vals) != total:
            raise ValueError(f"{where}: groups do not add up")
        names[code] = (int(lv), name)
        data[code] = (total, dict(zip(groups, vals)))
        if lv == 3:
            region = code
            units[region] = []
        elif lv == 4:
            if not code.startswith(region):
                raise ValueError(f"{where}: regional unit outside region {region}")
            units[region].append(code)
    for reg, rus in units.items():
        for g in ["__total"] + groups:
            pick = (lambda c: data[c][0]) if g == "__total" else (lambda c: data[c][1][g])  # noqa: E731
            if sum(pick(c) for c in rus) != pick(reg):
                raise ValueError(f"B07: regional units of {reg} do not add up ({g})")
    if sum(data[r][0] for r in units) != data["000"][0]:
        raise ValueError("B07: regions do not add up to the country")
    return names, data, units


def read_a04(labels: dict) -> dict[str, tuple[int, dict[str, int]]]:
    """Α04 -> {region code ('000' = country): (total, {citizenship: value})}."""
    sh = sheet("A04")
    if [text(sh.cell_value(r, c)) for r, c in ((2, 2), (2, 3), (2, 4), (3, 4))] != \
            ["Κωδικός", "Περιγραφή", "Αμφοτέρων των φύλων", "Σύνολο"]:
        raise ValueError("A04: unexpected header")
    blocks: dict[str, list] = {}
    order = []
    for r in range(4, sh.nrows):
        lv, geo, code, name, v = (sh.cell_value(r, 0), text(sh.cell_value(r, 1)), text(sh.cell_value(r, 2)),
                                  text(sh.cell_value(r, 3)), sh.cell_value(r, 4))
        if lv == "" or not code or (code == "0" and v == ""):   # footnote / NUTS1, decentralised-administration rows
            continue
        geo = "000" if lv == 0 else geo
        if lv not in (0, 3):
            raise ValueError(f"A04 row {r}: unexpected level {lv}")
        if code == "0":
            order.append(geo)
            blocks[geo] = [(code, name, number(v, f"A04 {geo}"))]
        else:
            blocks[geo].append((code, name, number(v, f"A04 {geo} {code}")))
    out = {}
    for geo in order:
        rows = blocks[geo]
        total = rows[0][2]
        groups = {c: (n, v) for c, n, v in rows[1:] if re.fullmatch(r"2\.1\.|2\.2\.\d\.", c)}
        leaves: dict[str, int] = {}
        members: dict[str, int] = {}
        for c, n, v in rows[1:]:
            if c in groups:
                continue
            parent = next((g for g in groups if c.startswith(g)), None)
            if parent is None and c not in ("4.", "9"):
                raise ValueError(f"A04 {geo}: row {c} {n} outside a group")
            if parent:
                members[parent] = members.get(parent, 0) + v
            label = f"{groups[parent][0]}: {n}" if n == OTHER else n
            if n == OTHER:
                labels[label] = f"{GROUPS_EN[groups[parent][0]]}: other countries"
            if label in leaves:
                raise ValueError(f"A04 {geo}: {label} twice")
            leaves[label] = v
        for g, (n, v) in groups.items():
            if members.get(g, 0) != v:
                raise ValueError(f"A04 {geo}: group {n} {v} != its countries {members.get(g, 0)}")
        if sum(leaves.values()) != total:
            raise ValueError(f"A04 {geo}: citizenships add up to {sum(leaves.values())}, total {total}")
        out[geo] = (total, leaves)
    return out


def read_a01() -> dict[str, tuple[int, dict[str, int]]]:
    """Α01 -> {region code ('000' = country): (total, {place of birth: value})}, both sexes, all ages."""
    sh = sheet("A01")
    if text(sh.cell_value(2, 5)) != "Σύνολο" or text(sh.cell_value(2, 6)) != "Τόπος γέννησης":
        raise ValueError("A01: unexpected header")
    cats = [LABEL_FIXES.get(text(sh.cell_value(3, c)), text(sh.cell_value(3, c))) for c in range(6, sh.ncols)]
    if cats[-1] != "Χώρα εξωτερικού" or len(cats) != 14:
        raise ValueError(f"A01: unexpected places of birth {cats}")
    out, names = {}, {}
    for r in range(4, sh.nrows):
        sex, age, lv, code, name = (text(sh.cell_value(r, 0)), sh.cell_value(r, 1), sh.cell_value(r, 2),
                                    text(sh.cell_value(r, 3)), text(sh.cell_value(r, 4)))
        if sex != "0" or age != 0.0 or lv not in (0.0, 3.0):   # both sexes, all ages; country and regions
            continue
        geo = "000" if lv == 0 else code
        total = number(sh.cell_value(r, 5), f"A01 {geo}")
        vals = [number(sh.cell_value(r, c), f"A01 {geo}") for c in range(6, sh.ncols)]
        if sum(vals) != total:
            raise ValueError(f"A01 {geo}: places of birth add up to {sum(vals)}, total {total}")
        out[geo] = (total, dict(zip(cats, vals)))
        names[geo] = name
    regions = {key(n): g for g, n in names.items() if g != "000"}
    if sorted(regions) != sorted(key(c) for c in cats[:-1]):
        raise ValueError("A01: the places of birth are not the 13 regions of the table")
    out["__columns"] = (0, {c: regions[key(c)] for c in cats[:-1]})   # place-of-birth column -> region code
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str, keep_default_na=False)
    el = reg[reg["region_id"].str.startswith(COUNTRY)]
    n2_en = {r: n for lv, r, n in zip(el["level"], el["region_id"], el["name_en"]) if lv == "NUTS2"}
    nuts3_all = set(el.loc[el["level"] == "NUTS3", "region_id"])
    to_n3 = ru_nuts3()
    b07_names, b07, units = read_b07()

    # regional unit -> NUTS 3, region -> NUTS 2 (checked: one NUTS 2 per region, every NUTS 3 reached)
    ru_map = {}
    region_n2 = {}
    for region, rus in units.items():
        n2 = set()
        for ru in rus:
            n3 = to_n3[ru[-2:]]
            ru_map[ru] = n3
            n2.add(n3[:4])
        if len(n2) != 1:
            raise ValueError(f"region {region}: regional units in several NUTS 2 regions {n2}")
        region_n2[region] = n2.pop()
    if set(ru_map.values()) != nuts3_all or len(set(region_n2.values())) != 13:
        raise ValueError("regional units do not cover the Greek NUTS 3 / NUTS 2 regions")
    athos_ru = next(ru for ru in ru_map if ru[-2:] == ATHOS_RU)
    if "ΑΓΙΟ ΟΡΟΣ" not in b07_names[athos_ru][1] or to_n3.get(ATHOS_LAU_RU, "").startswith(COUNTRY + "5"):
        raise ValueError("Mount Athos: unexpected regional unit / LAU mapping")
    athos_n3 = ru_map[athos_ru]
    athos_region = next(r for r, rus in units.items() if athos_ru in rus)
    if region_n2[athos_region] != "EL52" or [ru for ru, n3 in ru_map.items() if n3 == athos_n3] != [athos_ru]:
        raise ValueError("Mount Athos: expected the only regional unit of EL527, in EL52")

    labels: dict[str, dict[str, str]] = {v: {} for v in VARIABLES}
    other_en: dict[str, str] = {}
    a04 = read_a04(other_en)
    a01 = read_a01()
    columns = a01.pop("__columns")[1]

    # cross-checks: same totals in the three tables; Β07 groups = Α04 groups
    for geo in a04:
        totals = {a04[geo][0], a01[geo][0], b07[geo][0]}
        if len(totals) != 1:
            raise ValueError(f"{geo}: tables have different totals {totals}")
        c = a04[geo][1]
        eu = sum(v for k, v in c.items() if k in ENGLISH and k != "Ελλάδα(1)" and _group_of(k) == "2.1.")
        if c.get("Ελλάδα(1)", 0) != b07[geo][1]["Ελλάδα(1)"] or eu != b07[geo][1]["Χώρες ΕΕ"]:
            raise ValueError(f"{geo}: Β07 groups differ from Α04")
    if set(a04) != {"000"} | set(units) or set(a01) != set(a04):
        raise ValueError("A04/A01 regions differ from B07")

    rows = []

    def write(rid: str, level: str, variable: str, total: int, part: dict[str, int]) -> None:
        bv = HIST_VERSION if rid == ATHOS_HIST else VERSION
        rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer="culture",
                         variable=variable, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                    for c, v in part.items() if v)

    for variable, source in (("citizenship_country", a04), ("citizenship_group", b07), ("place_of_birth", a01)):
        for geo, (total, part) in source.items():
            if geo == "000":
                write(COUNTRY, "NUTS0", variable, total, part)
            elif geo in units:
                write(region_n2[geo], "NUTS2", variable, total, part)
        cats = sorted({c for _, part in source.values() for c in part if part[c]})
        for c in cats:
            if variable == "place_of_birth" and c in columns:
                labels[variable][c] = f"Region of {n2_en[region_n2[columns[c]]]}"
            else:
                labels[variable][c] = other_en.get(c) or ENGLISH[c]
    n3_sum: dict[str, list] = {}
    for ru, n3 in ru_map.items():
        acc = n3_sum.setdefault(ATHOS_HIST if ru == athos_ru else n3, [0, {}])
        acc[0] += b07[ru][0]
        for c, v in b07[ru][1].items():
            acc[1][c] = acc[1].get(c, 0) + v
    for n3, (total, part) in sorted(n3_sum.items()):
        write(n3, "NUTS3", "citizenship_group", total, part)

    have = {(r["variable"], r["region_id"]) for r in rows}
    hist = pd.read_csv(schema.BOUNDARIES_DIR / f"{HIST_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    hist = hist[hist["level"] == "NUTS3"]
    gaps = [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer="culture", variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable in VARIABLES
            for bv, level, rid in zip(*(pd.concat([reg, hist]) if variable == "citizenship_group" else reg)[
                ["boundary_version", "level", "region_id"]].T.values)
            if level in GAP_LEVELS and (variable, rid) not in have]
    nat = {v: a[0] for v, a in (("A04", a04["000"]), ("B07", b07["000"]), ("A01", a01["000"]))}
    print("national totals", nat, "| NUTS3 citizenship groups:", len(n3_sum))
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


_A04_CODES: dict[str, str] = {}


def _group_of(label: str) -> str:
    """Α04 group code ("2.1." or "2.2.K.") of a published country label (country block of the table)."""
    if not _A04_CODES:
        sh = sheet("A04")
        for r in range(5, sh.nrows):
            code = text(sh.cell_value(r, 2))
            if code == "0":
                break
            m = re.match(r"(2\.1\.|2\.2\.\d\.)", code)
            _A04_CODES.setdefault(text(sh.cell_value(r, 3)), m.group(1) if m else code)
    return _A04_CODES.get(label, "")


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
