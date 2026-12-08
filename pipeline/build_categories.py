"""Build/extend config/categories.yaml from data/processed/.

For each (source_id, variable) it lists every category exactly as published
by the census (`original`) and its English display name (`en`).
Sources that already publish in English (checked against their raw files)
get en = original; bilingual sources whose transform writes a sidecar
data/processed/<name>.labels_en.json ({variable: {original: English label as
published by the census}}) get that label; a timeline source (`<source>_timeline`, older years of a source) takes
the reviewed translation of the same category of its base source; anything else gets en empty + status needs_review
(translations of ethnonyms/religions are never invented, see QUESTIONS.md).
Existing entries are never overwritten, except an untranslated entry (needs_review, empty en) of a timeline source
whose base source has since got a reviewed translation for it.

Usage:  .venv\\Scripts\\python.exe pipeline/build_categories.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

CATEGORIES_FILE = schema.ROOT / "config" / "categories.yaml"

# Sources whose published labels are already English.
ENGLISH_SOURCES = {
    "eeuu/acs5_2024",                       # US Census Bureau ACS: English labels
    "eeuu/acs1_2025",                       # US Census Bureau ACS 1-year: English labels
    "eeuu/acs1_seq",                        # base of eeuu/acs1_seq_timeline (ACS 1-year sequence files): English labels
    "eeuu/acs1_2007_2009",                  # base of eeuu/acs1_2007_2009_timeline (ACS 1-year 2007-2009): English labels
    "eeuu/asarb_usrc2020",                  # ASARB U.S. Religion Census: English group names
    "europa/eurostat_cens_21cob_r3",        # Eurostat API requested with lang=EN
    "europa/eurostat_cens_21ctz_r3",        # Eurostat API requested with lang=EN
    "europa/eurostat_migr_pop1ctz",         # Eurostat API requested with lang=EN
    "europa/eurostat_migr_pop3ctb",         # Eurostat API requested with lang=EN
    "canada/census2021_profile",            # StatCan Census Profile 2021, English edition
    "eire/cso_saps2022",                    # CSO Ireland SAPS 2022: English glossary labels
    "eire/cso_language2022",                # CSO Ireland SAPS 2022 (language tables): English glossary labels
    "uk/statswales_aps_welsh",              # Welsh Government APS (StatsWales): English labels
    "eire/cso_pea25",                       # CSO Ireland Population and Migration Estimates: English edition
    "switzerland/bfs_statpop",              # FSO STATPOP: English edition of the PxWeb table
    "suomi/statfi_vaerak",                  # Statistics Finland StatFin: English edition of the PxWeb tables
    "sverige/scb",                          # Statistics Sweden: English edition of the Statistical Database
    "norge/ssb",                            # Statistics Norway StatBank: English edition
    "island/hagstofa",                      # Statistics Iceland PxWeb: English edition
    "danmark/dst_folk1b",                   # Statistics Denmark StatBank: English edition
    "danmark/dst_folk1c",
    "island/hagstofa_religion",             # Statistics Iceland PxWeb: English edition                   # Statistics Denmark StatBank: English edition
    "danmark/dst_bef5",                     # Statistics Denmark StatBank: English edition
    "uk/ons_census2021_ew",                 # ONS Census 2021 (Nomis): English labels
    "uk/nisra_census2021",                  # NISRA Census 2021 main statistics: English labels
    "uk/nrs_census2022",                    # NRS Scotland's Census 2022 table builder: English labels
    "uk/dfe_spc",                           # DfE school census (Explore Education Statistics): English labels
    "uk/sg_pupil_census",                   # Scottish Government pupil census: English labels
    "ukraine/ukrstat_census2001",           # Ukrstat 2001 census: English edition of the census website
    "greenland/statgl_bexst8g",             # Statistics Greenland Statbank: English edition of the PxWeb table
    "turkey/tuik_adnks_t4",                 # TurkStat data browser: English edition of the ADNKS table
    "faroe/hagstova_census2011",            # Hagstova Føroya Statbank: English edition of the PxWeb tables
    "faroe/hagstova_register",              # Hagstova Føroya Statbank: English edition of the register tables
    "gibraltar/census2022",                 # Census of Gibraltar 2022 report: published in English
    "jersey/statsjersey_census2021_report", # Statistics Jersey census 2021 report: published in English
    "guernsey/ecensus",                     # States of Guernsey Electronic Census spreadsheet: English labels
    "isle_of_man/census2021",               # 2021 Isle of Man Census report: published in English
}


def load(path: Path = CATEGORIES_FILE) -> dict:
    if path.is_file():
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {}


def update(cfg: dict, df, published_en: dict | None = None) -> int:
    """Add missing categories from df to cfg. Return the number added.

    published_en: {variable: {original: en}} with English labels published by the census itself.
    """
    added = 0
    published_en = published_en or {}
    df = df[df["category"] != schema.NO_DATA_CATEGORY]
    for (sid, var), g in df.groupby(["source_id", "variable"]):
        entries = cfg.setdefault(str(sid), {}).setdefault(str(var), [])
        base_sid = str(sid).removesuffix("_timeline")
        base_en = {} if base_sid == str(sid) else {
            e["original"]: e["en"] for e in cfg.get(base_sid, {}).get(str(var), [])
            if e.get("status") == "ok" and e.get("en")}
        for e in entries:
            if e.get("status") == "needs_review" and not e.get("en") and e["original"] in base_en:
                e["en"], e["status"] = base_en[e["original"]], "ok"
        known = {e["original"] for e in entries}
        for cat in sorted(set(g["category"].astype(str)) - known):
            en_pub = published_en.get(str(var), {}).get(cat)
            if base_sid in ENGLISH_SOURCES:   # older years: same edition
                entries.append({"original": cat, "en": cat, "status": "ok"})
            elif cat in base_en:
                entries.append({"original": cat, "en": base_en[cat], "status": "ok"})
            elif en_pub:
                entries.append({"original": cat, "en": en_pub, "status": "ok"})
            else:
                entries.append({"original": cat, "en": "", "status": "needs_review"})
            added += 1
    return added


def main() -> int:
    cfg = load()
    added = 0
    for f in sorted(schema.PROCESSED_DIR.glob("*")):
        if f.suffix in (".csv", ".parquet"):
            sidecar = f.with_name(f.stem + ".labels_en.json")
            pub = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.is_file() else None
            added += update(cfg, schema.read_table(f), pub)
    CATEGORIES_FILE.parent.mkdir(parents=True, exist_ok=True)
    CATEGORIES_FILE.write_text(
        yaml.safe_dump(cfg, allow_unicode=True, sort_keys=True, width=1000),
        encoding="utf-8")
    print(f"categories.yaml: {added} categories added")
    return 0


if __name__ == "__main__":
    sys.exit(main())
