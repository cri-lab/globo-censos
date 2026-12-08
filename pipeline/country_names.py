"""English short country names from the EU Vocabularies "Countries and territories" authority table.

Source: data/raw/europa/euvoc_countries/ (pipeline/download_euvoc_countries.py): `countries_en.csv`
(concept, English preferred label) and `country_codes.csv` (concept, status, code type, code). The English
labels are the short names of the EU Interinstitutional Style Guide (Annex A5).

`load_country_names()` -> {code: English name} for current (not deprecated) concepts, keyed by the Style
Guide code (EL, UK, as used by Eurostat/NUTS), then by the ISO 3166-1 alpha-2 code, then by the IBAN
country code (the only code the table gives Kosovo as XK, the code Eurostat uses). Trailing asterisks
(designation footnote markers, e.g. "Kosovo*") are stripped: only the name is kept.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EUVOC_DIR = ROOT / "data" / "raw" / "europa" / "euvoc_countries"
ISG = "http://publications.europa.eu/ontology/euvoc#ISG_COU"
ISO2 = "http://publications.europa.eu/ontology/euvoc#ISO_3166_1_ALPHA_2"
IBAN = "http://publications.europa.eu/ontology/euvoc#IBAN_COU"
DEPRECATED = "http://publications.europa.eu/resource/authority/concept-status/DEPRECATED"


def clean_label(label: str) -> str:
    """Drop the footnote marker of a published label ("Kosovo*" -> "Kosovo")."""
    return label.strip().rstrip("*").strip()


def load_country_names(raw_dir: Path = EUVOC_DIR) -> dict[str, str]:
    """{Style Guide / ISO alpha-2 code: English short name}; empty if the raw files are missing."""
    labels_path, codes_path = raw_dir / "countries_en.csv", raw_dir / "country_codes.csv"
    if not (labels_path.is_file() and codes_path.is_file()):
        print(f"Warning: {raw_dir} incomplete; country-level name_en keeps its previous source")
        return {}
    with labels_path.open(encoding="utf-8", newline="") as fh:
        labels = {r["concept"]: clean_label(r["label_en"]) for r in csv.DictReader(fh)}
    by_isg: dict[str, str] = {}
    by_iso: dict[str, str] = {}
    by_iban: dict[str, str] = {}
    with codes_path.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            name = labels.get(r["concept"], "")
            if not name or r.get("status") == DEPRECATED:
                continue
            code = r["code"].strip()
            if r["code_type"] == ISG:
                by_isg.setdefault(code, name)
            elif r["code_type"] == ISO2:
                by_iso.setdefault(code, name)
            elif r["code_type"] == IBAN:
                by_iban.setdefault(code, name)
    # The Style Guide code wins (EL = Greece, UK = United Kingdom); ISO, then IBAN, fill the rest.
    return {**by_iban, **by_iso, **by_isg}
