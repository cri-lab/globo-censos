"""Country-level English names (`name_en` of NUTS0 rows) come from the EU Vocabularies authority table
"Countries and territories" (EU Interinstitutional Style Guide short names), not from Wikidata."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import country_names  # noqa: E402
from country_names import ISG, ISO2, IBAN, DEPRECATED, clean_label, load_country_names  # noqa: E402

BASE = "http://publications.europa.eu/resource/authority/country/"
CURRENT = "http://publications.europa.eu/resource/authority/concept-status/CURRENT"


def _write(tmp_path: Path, labels: list[tuple[str, str]], codes: list[tuple[str, str, str, str]]) -> Path:
    with (tmp_path / "countries_en.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_ALL)
        w.writerow(["concept", "label_en"])
        w.writerows(labels)
    with (tmp_path / "country_codes.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_ALL)
        w.writerow(["concept", "status", "code_type", "code"])
        w.writerows(codes)
    return tmp_path


def test_clean_label_strips_footnote_marker():
    assert clean_label("Kosovo*") == "Kosovo"
    assert clean_label(" Czechia ") == "Czechia"


def test_style_guide_code_wins_and_deprecated_skipped(tmp_path):
    raw = _write(tmp_path,
                 [(BASE + "GRC", "Greece"), (BASE + "XKX", "Kosovo*"), (BASE + "CSK", "Czechoslovakia"),
                  (BASE + "CZE", "Czechia")],
                 [(BASE + "GRC", CURRENT, ISG, "EL"), (BASE + "GRC", CURRENT, ISO2, "GR"),
                  (BASE + "XKX", CURRENT, IBAN, "XK"), (BASE + "GRC", CURRENT, IBAN, "GR"),
                  (BASE + "CSK", DEPRECATED, ISO2, "CZ"), (BASE + "CZE", CURRENT, ISO2, "CZ")])
    names = load_country_names(raw)
    assert names == {"EL": "Greece", "GR": "Greece", "XK": "Kosovo", "CZ": "Czechia"}


def test_missing_files_give_empty_mapping(tmp_path):
    assert load_country_names(tmp_path) == {}


RAW_OK = (country_names.EUVOC_DIR / "countries_en.csv").is_file()


@pytest.mark.skipif(not RAW_OK, reason="run pipeline/download_euvoc_countries.py first")
def test_downloaded_table_has_eurostat_codes():
    names = load_country_names()
    for code in ("CZ", "BA", "UA", "XK", "EL", "UK", "TR", "DE", "MD", "RU"):
        assert names.get(code), code
    assert "*" not in names["XK"]


@pytest.mark.parametrize("version", ["NUTS2021", "NUTS2024"])
@pytest.mark.skipif(not RAW_OK, reason="run pipeline/download_euvoc_countries.py first")
def test_nuts0_rows_use_eu_country_names(version):
    names = load_country_names()
    path = ROOT / "data" / "boundaries" / f"{version}.regions.csv"
    rows = [r for r in csv.DictReader(path.open(encoding="utf-8")) if r["level"] == "NUTS0"]
    assert rows
    for r in rows:
        expected = names[r["region_id"]]
        shown = r["name_en"] or r["name"]
        assert shown == expected or (not r["name_en"] and r["name"].strip() == expected), r
