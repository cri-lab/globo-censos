"""Greek 2001 Population and Housing Census (ELSTAT; download_elstat_greece_census2001_timeline.py) -> common format,
older year for the timeline (QUESTIONS.md Q84).

Reads   data/raw/ellada/elstat_census2001_timeline/A1602_SAM03_TB_DC_00_2001_{M02,M17,M28}_F_GR.xls
Writes  <out-dir>/ellada_elstat_census2001_timeline.csv and the .labels_en.json sidecar ({variable: {Greek category:
        English label}}); <out-dir> = data/processed.

Variable (resident population, census of 18 March 2001; sex = both sexes, age = total; rule 3: categories as
published, gaps never estimated): culture/citizenship_country (same variable name as the 2011 timeline source),
one breakdown per area made of
  - "Ελληνική (1)" and "Χωρίς υπηκοότητα - Αδιευκρίνιστη υπηκοότητα" from Μ17 (footnote (1): dual citizens, Greek and
    other, included; the footnote mark is kept as published);
  - every foreign citizenship of Μ28 ("Αλλοδαποί κατά υπηκοότητα"), whose total is the "Ξένη" row of Μ17 in every
    area (checked), so the "Ξένη" row itself is left out. Μ28 also publishes "Περιοχές μη οριζόμενες" (areas not
    specified), kept as a category. Countries with no resident in a nomos are not printed there (= 0).
The three parts add up exactly to the Μ17 total of every area, and the Μ17 totals equal the Μ02 totals of every
nomos and of the country (checked). Same census, same population and reference date: no source is subtracted from
another.

Geography (boundary_version NUTS2024, as the 2011 timeline source). The 2001 tables are by nomos (prefecture; Attica
by its four nomarchies, Mount Athos separate). Μ02 gives the composition of the 13 regions (περιφέρειες, NUTS II in
2001) in nomoi; the 13 regions of 2001 are the 13 NUTS 2 regions of today. The 2011 Kallikratis regional units kept
the territory of the former nomoi (island nomoi split into several regional units, the Attica nomarchies into
regional units), so each nomos is either one current NUTS 3 region or the exact union of the regional units that make
up one (NOMOS_NUTS3 below, checked against the NUTS 3 names and against the Μ02 region of the nomos):
  - one nomos = one NUTS 3 region (e.g. Λάρισα), including the nomoi that NUTS 3 now lists as several regional units:
    Κυκλάδων -> EL422, Δωδεκανήσου -> EL421, Λέσβου -> EL411 (Λέσβος, Λήμνος), Σάμου -> EL412 (Ικαρία, Σάμος),
    Καβάλας -> EL515 (Θάσος, Καβάλα), Μαγνησίας -> EL613 (Μαγνησία, Σποράδες), Κεφαλληνίας -> EL623 (Ιθάκη,
    Κεφαλληνία), Νομαρχία Πειραιώς -> EL307 (Πειραιάς, Νήσοι);
  - two nomoi = one NUTS 3 region (summed): Γρεβενών + Κοζάνης (EL531), Άρτης + Πρεβέζης (EL541), Καρδίτσης +
    Τρικάλων (EL611), Αργολίδος + Αρκαδίας (EL651), Λακωνίας + Μεσσηνίας (EL653);
  - Νομαρχία Αθηνών covers four NUTS 3 regions (EL301–EL304, the four sectors of Athens): never split, so EL301–EL304
    get 'no data'; the nomarchy as published goes at NUTS 3 on the historic unit EL-HIST-NA-ATH (ELHIST, the exact
    union of EL301-EL304: config/historic_units/el.yaml, pipeline/build_historic_units.py, user decision
    2026-12-10), and counts in EL30 and EL. The other ELHIST NUTS 3 units get 'no data'.
  - Άγιον Όρος (Mount Athos, self-governed) is in no NUTS 2/3 polygon (ELZZZ): it counts in EL only. ELSTAT's region
    "Κεντρική Μακεδονία" includes it; EL52 is written as the sum of its seven nomoi without Athos, which is the area
    of the EL52 polygon (the published regional total with Athos is not used for EL52).
NUTS 2 = sum of the nomoi of the region (the other 12 regions equal the Μ02 regional totals; checked). NUTS0 EL = the
"ΣΥΝΟΛΟ ΕΛΛΑΔΟΣ" rows as published (Mount Athos included), checked against the sum of the nomoi. Municipalities
are not used (Μ29: foreigners only; the 2001 municipalities have no geometry in the project). Every other
NUTS0/2/3 region of the NUTS2024 catalogue (Greek or not: a timeline year covers the whole geometry) gets 'no data'.

English labels (sidecar): ELSTAT publishes these tables in Greek only (the English publication page has no tables),
so the labels are the plain English names chosen by this project (country names in the usual English form,
abbreviations written out, the 2001 names kept: "Γιουγκοσλαβία" = Yugoslavia, "Π.Γ.Δ.Μ." = Former Yugoslav Republic
of Macedonia, "Λαϊκή Δημοκρατία του Κογκό" translated literally). They need review (see the source notes).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "ellada/elstat_census2001_timeline"
RAW = schema.RAW_DIR / "ellada" / "elstat_census2001_timeline"
FILES = {t: RAW / f"A1602_SAM03_TB_DC_00_2001_{t}_F_GR.xls" for t in ("M02", "M17", "M28")}
STEM = "ellada_elstat_census2001_timeline"
YEAR = 2001
VERSION = "NUTS2024"
COUNTRY = "EL"
VARIABLE = "citizenship_country"
GAP_LEVELS = ("NUTS0", "NUTS2", "NUTS3")
GREEK = "Ελληνική (1)"
FOREIGN = "Ξένη"
STATELESS = "Χωρίς υπηκοότητα - Αδιευκρίνιστη υπηκοότητα"
ATHOS = "65"
ATHENS = "A1"
ATHENS_HIST, HIST_VERSION = "EL-HIST-NA-ATH", "ELHIST"   # nomarchy of Athens (config/historic_units/el.yaml)

# Μ02 region code (NUTS II of 2001) -> current NUTS 2 code
REGION_NUTS2 = {
    "11": "EL51", "12": "EL52", "13": "EL53", "14": "EL61", "21": "EL54", "22": "EL62", "23": "EL63",
    "24": "EL64", "25": "EL65", "31": "EL30", "41": "EL41", "42": "EL42", "43": "EL43",
}
# nomos code (Μ02 / Μ28) -> current NUTS 3 region it makes up (alone or with another nomos); None = not one region
NOMOS_NUTS3 = {
    "01": "EL631", "03": "EL641", "04": "EL642", "05": "EL643", "06": "EL644", "07": "EL645",
    "11": "EL651", "12": "EL651", "13": "EL632", "14": "EL633", "15": "EL652", "16": "EL653", "17": "EL653",
    "21": "EL621", "22": "EL622", "23": "EL623", "24": "EL624",
    "31": "EL541", "32": "EL542", "33": "EL543", "34": "EL541",
    "41": "EL611", "42": "EL612", "43": "EL613", "44": "EL611",
    "51": "EL531", "52": "EL514", "53": "EL521", "54": "EL522", "55": "EL515", "56": "EL532", "57": "EL523",
    "58": "EL531", "59": "EL524", "61": "EL525", "62": "EL526", "63": "EL533", "64": "EL527", ATHOS: None,
    "71": "EL511", "72": "EL512", "73": "EL513",
    "81": "EL421", "82": "EL422", "83": "EL411", "84": "EL412", "85": "EL413",
    "91": "EL431", "92": "EL432", "93": "EL433", "94": "EL434",
    ATHENS: None, "A2": "EL305", "A3": "EL306", "A4": "EL307",
}
# nomoi whose current NUTS 3 name lists the regional units, not the former nomos (name check skipped)
NAME_CHECK_SKIP = {"81", "82"}

# Plain English names of the published categories (ELSTAT has no English edition of these tables)
ENGLISH = {
    GREEK: "Greek (dual Greek and other citizenship included)",
    STATELESS: "Stateless or citizenship not specified",
    "Περιοχές μη οριζόμενες": "Areas not specified",
    "Αγία Ελένη": "Saint Helena", "Άγιος Βικέντιος-Γρεναδίνες": "Saint Vincent and the Grenadines",
    "Άγιος Κιτς & Νέβις": "Saint Kitts and Nevis", "Άγιος Μαρίνος": "San Marino", "Αγκόλα": "Angola",
    "Αγκουίλλα": "Anguilla", "Αζερμπαϊτζάν": "Azerbaijan", "Αίγυπτος": "Egypt", "Αιθιοπία": "Ethiopia",
    "Αϊτή": "Haiti", "Ακτή Ελεφαντοστού": "Côte d'Ivoire", "Αλβανία": "Albania", "Αλγερία": "Algeria",
    "Ανδόρα": "Andorra", "Αντίγκουα & Μπαρμπούντα": "Antigua and Barbuda",
    "Αντίλλες Ολλανδικές": "Netherlands Antilles", "Αργεντινή": "Argentina", "Αρμενία": "Armenia",
    "Αρούμπα": "Aruba", "Αυστραλία": "Australia", "Αυστρία": "Austria", "Αφγανιστάν": "Afghanistan",
    "Βανουάτου": "Vanuatu", "Βατικανό": "Vatican", "Βέλγιο": "Belgium", "Βενεζουέλα": "Venezuela",
    "Βερμούδες": "Bermuda", "Βιέτ Ναμ": "Viet Nam", "Βολιβία": "Bolivia",
    "Βοσνία-Ερζεγοβίνη": "Bosnia and Herzegovina", "Βουλγαρία": "Bulgaria", "Βραζιλία": "Brazil",
    "Κατεχόμενα Παλαιστινιακά Εδάφη": "Occupied Palestinian Territories", "Γαλλία": "France",
    "Γερμανία": "Germany", "Γεωργία": "Georgia", "Γιβραλτάρ": "Gibraltar", "Γιουγκοσλαβία": "Yugoslavia",
    "Γκάμπια": "Gambia", "Γκαμπόν": "Gabon", "Γκάνα": "Ghana", "Γκουάμ": "Guam", "Γκουινέα": "Guinea",
    "Γκουινέα-Μπισάου": "Guinea-Bissau", "Γουαδελούπη": "Guadeloupe", "Γουατεμάλα": "Guatemala",
    "Γουιάνα": "Guyana", "Γουιάνα Γαλλική": "French Guiana", "Γρενάδα": "Grenada", "Γροινλανδία": "Greenland",
    "Δανία": "Denmark", "Δομηνικανική Δημοκρ.": "Dominican Republic", "Δομήνικος": "Dominica",
    "Δυτική Σαχάρα": "Western Sahara", "Ελβετία": "Switzerland", "Εμιράτα (Ηνωμ. Αραβ.)": "United Arab Emirates",
    "Ερυθραία": "Eritrea", "Εσθονία": "Estonia",
    "Λαϊκή Δημοκρατία του Κογκό": "People's Republic of the Congo (as published)",
    "Ζάμπια": "Zambia", "Ζιμπάμπουε": "Zimbabwe", "Ζουαζιλάνδη": "Swaziland",
    "Ηνωμένες Πολιτείες": "United States", "Ηνωμένο Βασίλειο": "United Kingdom", "Ιαπωνία": "Japan",
    "Ινδία": "India", "Ινδονησία": "Indonesia", "Ιορδανία": "Jordan", "Ιράκ": "Iraq", "Ιράν": "Iran",
    "Ιρλανδία": "Ireland", "Ισημερινή Γουινέα": "Equatorial Guinea", "Ισημερινός": "Ecuador",
    "Ισλανδία": "Iceland", "Ισπανία": "Spain", "Ισραήλ": "Israel", "Ιταλία": "Italy", "Καζακστάν": "Kazakhstan",
    "Καμερούν": "Cameroon", "Καμπότζη": "Cambodia", "Καναδάς": "Canada",
    "Καναλιού (Καλέ) Νήσοι": "Channel Islands", "Κατάρ": "Qatar", "Κάυμαν (Νήσοι)": "Cayman Islands",
    "Κεντροαφρικανική Δημοκ.": "Central African Republic", "Κένυα": "Kenya", "Κίνα": "China",
    "Κιργιστάν": "Kyrgyzstan", "Κονγκό": "Congo", "Κολομβία": "Colombia", "Κορέα": "Korea",
    "Κορέα Λ. Δ.": "Korea, Democratic People's Republic", "Κόστα Ρίκα": "Costa Rica", "Κούβα": "Cuba",
    "Κουβέιτ": "Kuwait", "Κουκ Νήσοι": "Cook Islands", "Κροατία": "Croatia", "Κύπρος": "Cyprus",
    "Λάος Λ. Δ.": "Lao People's Democratic Republic", "Λάτβια": "Latvia", "Λεσότο": "Lesotho",
    "Λευκορωσία": "Belarus", "Λίβανος": "Lebanon", "Λιβερία": "Liberia", "Λιβύη": "Libya",
    "Λιθουανία": "Lithuania", "Λιχτενστάιν": "Liechtenstein", "Λουξεμβούργο": "Luxembourg",
    "Μαδαγασκάρη": "Madagascar", "Μαλαισία": "Malaysia", "Μαλδίβες": "Maldives", "Μάλι": "Mali",
    "Μάλτα": "Malta", "Μαν (Νήσος)": "Isle of Man", "Μαριάνες Νήσοι (Βόρειες)": "Northern Mariana Islands",
    "Μαρόκο": "Morocco", "Μάρσαλ (Νήσοι)": "Marshall Islands", "Μαρτινίκα": "Martinique",
    "Μαυρίκιος": "Mauritius", "Μαυριτανία": "Mauritania", "Μεξικό": "Mexico", "Μογγολία": "Mongolia",
    "Μοζαμβίκη": "Mozambique", "Μολδαβία": "Moldova", "Μονακό": "Monaco", "Μοντσεράτ": "Montserrat",
    "Μπανγκλαντές": "Bangladesh", "Μπαρμπάντος": "Barbados", "Μπαχάμες": "Bahamas", "Μπαχρέιν": "Bahrain",
    "Μπελίζε": "Belize", "Μπενίν": "Benin", "Μποτσουάνα": "Botswana", "Μπουρκίνα Φάσο": "Burkina Faso",
    "Μπουρούντι": "Burundi", "Μπουτάν": "Bhutan", "Μυανμάρ": "Myanmar", "Ναμίμπια": "Namibia",
    "Νέα Ζηλανδία": "New Zealand", "Νεπάλ": "Nepal", "Νίγηρας": "Niger", "Νιγηρία": "Nigeria",
    "Νικαράγουα": "Nicaragua", "Νορβηγία": "Norway", "Νόρφολκ (Νήσος)": "Norfolk Island",
    "Νότιος Αφρική": "South Africa", "Ολλανδία": "Netherlands", "Ομάν": "Oman", "Ονδούρα": "Honduras",
    "Ουάλλις & Φιουτούνα Νήσοι": "Wallis and Futuna", "Ουγγαρία": "Hungary", "Ουγκάντα": "Uganda",
    "Ουζμπεκιστάν": "Uzbekistan", "Ουκρανία": "Ukraine", "Ουρουγουάη": "Uruguay", "Πακιστάν": "Pakistan",
    "Παλάου": "Palau", "Παναμάς": "Panama", "Παπούα": "Papua New Guinea", "Παραγουάη": "Paraguay",
    "Παρθένοι (Νήσοι) Βρετανία": "British Virgin Islands", "Παρθένοι Νήσοι (Η.Π.Α.)": "United States Virgin Islands",
    "Περού": "Peru", "Πίτκερν": "Pitcairn", "Πολυνησία Γαλλική": "French Polynesia", "Πολωνία": "Poland",
    "Πόρτο Ρίκο": "Puerto Rico", "Πορτογαλία": "Portugal", "Πράσινο Ακρωτήριο": "Cape Verde",
    "Ρεούνιον": "Réunion", "Ρουάντα": "Rwanda", "Ρουμανία": "Romania", "Ρωσική Ομοσπ.": "Russian Federation",
    "Σαιντ Πιέρ & Μικελόν": "Saint Pierre and Miquelon", "Σαμόα": "Samoa", "Σαμόα Αμερικανική": "American Samoa",
    "Σάο Τόμε": "São Tomé and Príncipe", "Σαουδική Αραβία": "Saudi Arabia", "Σενεγάλη": "Senegal",
    "Σεϋχέλλες": "Seychelles", "Σιγκαπούρη": "Singapore", "Σιέρρα Λεόνε": "Sierra Leone",
    "Π.Γ.Δ.Μ.": "Former Yugoslav Republic of Macedonia", "Σλοβακία": "Slovakia", "Σλοβενία": "Slovenia",
    "Σολομώντος (Νήσοι)": "Solomon Islands", "Σομαλία": "Somalia", "Σουδάν": "Sudan", "Σουηδία": "Sweden",
    "Σουρινάμ": "Suriname", "Σρι Λάνκα": "Sri Lanka", "Συρία": "Syria", "Ταϊβάν": "Taiwan",
    "Ταϊλάνδη": "Thailand", "Τανζανία": "Tanzania", "Τατζικιστάν": "Tajikistan", "Τζαμάικα": "Jamaica",
    "Τζιμπουτί": "Djibouti", "Τόγκο": "Togo", "Τοκελάου": "Tokelau", "Τουβαλού": "Tuvalu", "Τουρκία": "Turkey",
    "Τουρκμενιστάν": "Turkmenistan", "Τρινιτάντ-Τομπάγκο": "Trinidad and Tobago", "Τσαντ": "Chad",
    "Τσεχία": "Czech Republic", "Τυνησία": "Tunisia", "Υεμένη": "Yemen", "Φερόες (Νήσοι)": "Faroe Islands",
    "Φιλιππίνες": "Philippines", "Φινλανδία": "Finland", "Φίτζι": "Fiji", "Χιλή": "Chile",
    "Χονγκ Κονγκ": "Hong Kong", "Ελ Σαλβαδόρ": "El Salvador",
}


def have_raw() -> bool:
    return all(p.is_file() for p in FILES.values())


def text(v) -> str:
    return " ".join(str(v).split())


def number(v, where: str) -> int:
    if isinstance(v, float) and v >= 0 and v == int(v):
        return int(v)
    raise ValueError(f"{where}: unexpected value {v!r}")


def plain(s: str) -> str:
    """Upper case without accents, Latin N written as Greek Ν (Μ17 prints 'ΑΓΙΟN ΟΡΟΣ')."""
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).upper()
    return s.replace("N", "Ν")


def key(name: str) -> str:
    """Nomos key shared by Μ02, Μ17 and Μ28 ('ΝΟΜΟΣ  ΑΡΤΗΣ' == 'ΝΟΜΟΣ ΑΡΤΗΣ', 'ΑΓΙΟN ΟΡΟΣ' == 'ΑΓΙΟΝ ΟΡΟΣ(...)')."""
    s = plain(text(re.sub(r"\(ΑΥΤΟΔΙΟΙΚΗΤΟ\)", "", name)))
    return s


def code(v) -> str:
    """Nomos code of a Μ02 / Μ28 cell: 1.0 -> '01', 'A1' -> 'A1'."""
    return f"{int(v):02d}" if isinstance(v, float) else text(v)


def sheet(table: str):
    return xlrd.open_workbook(str(FILES[table])).sheet_by_index(0)


def read_m02() -> tuple[int, dict, dict]:
    """Μ02 -> (country total, {region code: (name, total)}, {nomos code: (region code, name, total)})."""
    sh = sheet("M02")
    if text(sh.cell_value(5, 3)) != "Σύνολο" or "Αμφοτέρων" not in text(sh.cell_value(4, 3)):
        raise ValueError("M02: unexpected header")
    country, regions, nomoi = None, {}, {}
    for r in range(6, sh.nrows):
        a, b, name = text(sh.cell_value(r, 0)), text(sh.cell_value(r, 1)), text(sh.cell_value(r, 2))
        if not a or len(b) > 2:                           # municipalities, districts, footnotes
            continue
        total = number(sh.cell_value(r, 3), f"M02 {a} {b}")
        if a == "00":
            country = total
        elif b == "00" and len(a) == 2:
            regions[a] = (name, total)
        elif b != "00":
            nomoi[b] = (a, name, total)
    for reg, (name, total) in regions.items():
        if sum(t for a, _, t in nomoi.values() if a == reg) != total:
            raise ValueError(f"M02: nomoi of region {name} do not add up")
    if sum(t for _, t in regions.values()) != country:
        raise ValueError("M02: regions do not add up to the country")
    return country, regions, nomoi


def read_m17() -> dict[str, tuple[int, dict[str, int]]]:
    """Μ17 -> {'000' (country) or nomos key: (total, {Ελληνική (1), Ξένη, Χωρίς υπηκοότητα...: value})}."""
    sh = sheet("M17")
    if text(sh.cell_value(4, 1)) != "Αμφοτέρων των φύλων":
        raise ValueError("M17: unexpected header")
    out: dict = {}
    blocks: list = []
    for r in range(5, sh.nrows):
        name, v = text(sh.cell_value(r, 0)), sh.cell_value(r, 1)
        if v == "":
            continue
        if name in (GREEK, FOREIGN, STATELESS):
            if not blocks:
                raise ValueError(f"M17 row {r}: breakdown before any area")
            blocks[-1][2].append((name, number(v, f"M17 {blocks[-1][0]} {name}")))
        else:
            blocks.append((name, number(v, f"M17 {name}"), []))
    for name, total, parts in blocks:
        if [p for p, _ in parts] != [GREEK, FOREIGN, STATELESS] or sum(v for _, v in parts) != total:
            raise ValueError(f"M17 {name}: unexpected breakdown {parts}")
        if name == "ΣΥΝΟΛΟ ΕΛΛΑΔΟΣ":
            out["000"] = (total, dict(parts))
        elif re.match(r"\d+\.\d+ ", name):                # nomos rows "1.2 ΝΟΜΟΣ ΒΟΙΩΤΙΑΣ"
            out[key(name.split(" ", 1)[1])] = (total, dict(parts))
        elif not re.match(r"\d+\. ", name):               # geographic departments "1. ..." are not used
            raise ValueError(f"M17: unexpected row {name}")
    return out


def read_m28() -> tuple[dict[str, str], dict[str, tuple[int, dict[str, int]]]]:
    """Μ28 -> ({nomos code: name}, {'000' or nomos code: (foreign total, {citizenship: value})})."""
    sh = sheet("M28")
    if text(sh.cell_value(4, 3)) != "Σύνολο" or "υπηκοότητα" not in text(sh.cell_value(4, 2)):
        raise ValueError("M28: unexpected header")
    names, out, cur = {}, {}, None
    for r in range(7, sh.nrows):
        a, b, name = sh.cell_value(r, 0), sh.cell_value(r, 1), text(sh.cell_value(r, 2))
        if a == "":
            if name:
                raise ValueError(f"M28 row {r}: unexpected row {name}")
            continue
        v = number(sh.cell_value(r, 3), f"M28 {name}")
        if b == 0.0:
            cur = "000" if name == "ΣΥΝΟΛΟ ΕΛΛΑΔΟΣ" else code(a)
            if cur != "000":
                names[cur] = name
            out[cur] = (v, {})
        else:
            if name in out[cur][1]:
                raise ValueError(f"M28 {cur}: {name} twice")
            out[cur][1][name] = v
    for geo, (total, part) in out.items():
        if sum(part.values()) != total:
            raise ValueError(f"M28 {geo}: citizenships add up to {sum(part.values())}, total {total}")
    return names, out


def transform() -> tuple[pd.DataFrame, dict]:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{VERSION}.regions.csv", dtype=str, keep_default_na=False)
    el = reg[reg["region_id"].str.startswith(COUNTRY)]
    n3_names = {r: n for lv, r, n in zip(el["level"], el["region_id"], el["name"]) if lv == "NUTS3"}
    country, regions, m02_nomoi = read_m02()
    m17 = read_m17()
    m28_names, m28 = read_m28()

    # the three tables list the same nomoi; Μ02 and Μ17 totals agree; Μ28 foreigners = Μ17 "Ξένη"
    if set(m02_nomoi) != set(m28_names) or set(m02_nomoi) != set(NOMOS_NUTS3):
        raise ValueError("M02 / M28 nomoi differ from NOMOS_NUTS3")
    if set(regions) != set(REGION_NUTS2) or set(REGION_NUTS2.values()) != set(
            el.loc[el["level"] == "NUTS2", "region_id"]):
        raise ValueError("M02 regions differ from the Greek NUTS 2 regions")
    nomoi = {}
    for c, (region, name, total) in m02_nomoi.items():
        if key(name) != key(m28_names[c]) or key(name) not in m17:
            raise ValueError(f"nomos {c}: names differ between tables ({name} / {m28_names[c]})")
        t17, p17 = m17[key(name)]
        if t17 != total or p17[FOREIGN] != m28[c][0]:
            raise ValueError(f"nomos {c} {name}: totals differ between M02, M17 and M28")
        part = {GREEK: p17[GREEK], **m28[c][1], STATELESS: p17[STATELESS]}
        nomoi[c] = (region, name, total, part)
    t17, p17 = m17["000"]
    if not (t17 == country == sum(n[2] for n in nomoi.values())) or p17[FOREIGN] != m28["000"][0]:
        raise ValueError("country totals differ between tables / from the sum of the nomoi")
    national = {GREEK: p17[GREEK], **m28["000"][1], STATELESS: p17[STATELESS]}
    for cat in set(national) | {k for n in nomoi.values() for k in n[3]}:
        if sum(n[3].get(cat, 0) for n in nomoi.values()) != national.get(cat, 0):
            raise ValueError(f"nomoi do not add up to the country for {cat}")

    # nomos -> NUTS 3 checks: same NUTS 2 as the Μ02 region of the nomos, name of the nomos in the NUTS 3 name
    for c, n3 in NOMOS_NUTS3.items():
        region, name = nomoi[c][0], nomoi[c][1]
        if n3 is None:
            continue
        if n3 not in n3_names or n3[:4] != REGION_NUTS2[region]:
            raise ValueError(f"nomos {c} {name}: {n3} not in region {REGION_NUTS2[region]}")
        stem = plain(re.sub(r"^(ΝΟΜΟΣ|ΝΟΜΑΡΧΙΑ) ", "", text(name)))[:3]
        words = re.findall(r"\w+", plain(n3_names[n3]))
        if c not in NAME_CHECK_SKIP and not any(w.startswith(stem) for w in words):
            raise ValueError(f"nomos {c} {name}: does not look like {n3} {n3_names[n3]}")
    if "ΑΘΗΝΩΝ" not in plain(nomoi[ATHENS][1]) or "ΟΡΟΣ" not in plain(nomoi[ATHOS][1]):
        raise ValueError("unexpected names for Athens / Mount Athos")
    covered = {n3 for n3 in NOMOS_NUTS3.values() if n3}
    athens = {r for r in n3_names if r.startswith("EL30") and r not in covered}
    if covered | athens != set(n3_names) or athens != {"EL301", "EL302", "EL303", "EL304"}:
        raise ValueError(f"nomoi do not cover the Greek NUTS 3 regions: {set(n3_names) - covered}")

    def add(acc: dict, part: dict) -> None:
        for k, v in part.items():
            acc[k] = acc.get(k, 0) + v

    n2_sum: dict[str, dict] = {}
    n3_sum: dict[str, dict] = {}
    for c, (region, _, _, part) in nomoi.items():
        if c == ATHOS:
            continue
        add(n2_sum.setdefault(REGION_NUTS2[region], {}), part)
        if NOMOS_NUTS3[c]:
            add(n3_sum.setdefault(NOMOS_NUTS3[c], {}), part)
        elif c == ATHENS:
            add(n3_sum.setdefault(ATHENS_HIST, {}), part)
    for region, (name, total) in regions.items():
        n2 = REGION_NUTS2[region]
        expect = total - (nomoi[ATHOS][2] if nomoi[ATHOS][0] == region else 0)
        if sum(n2_sum[n2].values()) != expect:
            raise ValueError(f"{n2}: nomoi add up to {sum(n2_sum[n2].values())}, expected {expect}")

    rows = []

    def write(rid: str, level: str, part: dict[str, int]) -> None:
        total = sum(part.values())
        bv = HIST_VERSION if rid == ATHENS_HIST else VERSION
        rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer="culture",
                         variable=VARIABLE, category=c, value=v, share=v / total, source_id=SOURCE_ID)
                    for c, v in part.items() if v)

    write(COUNTRY, "NUTS0", national)
    for n2, part in sorted(n2_sum.items()):
        write(n2, "NUTS2", part)
    for n3, part in sorted(n3_sum.items()):
        write(n3, "NUTS3", part)
    have = {r["region_id"] for r in rows}
    hist = pd.read_csv(schema.BOUNDARIES_DIR / f"{HIST_VERSION}.regions.csv", dtype=str, keep_default_na=False)
    cat = pd.concat([reg, hist[hist["level"] == "NUTS3"]])
    gaps = [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer="culture", variable=VARIABLE,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for bv, level, rid in zip(cat["boundary_version"], cat["level"], cat["region_id"])
            if level in GAP_LEVELS and rid not in have]
    labels = {VARIABLE: {c: ENGLISH[c] for c in sorted({r["category"] for r in rows})}}
    print("national total", t17, "| NUTS2", len(n2_sum), "| NUTS3", len(n3_sum), "| no data", len(gaps))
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
    print(out, len(df), "rows; regions by level", d.drop_duplicates(["level", "region_id"]).groupby("level").size()
          .to_dict(), "; categories", d["category"].nunique())
    return 0


if __name__ == "__main__":
    sys.exit(main())
