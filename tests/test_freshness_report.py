"""Tests for pipeline/freshness_report.py (Phase 0c, F0)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import freshness_report as fr  # noqa: E402
import schema  # noqa: E402

UNIFIED = {
    "birthplace": {"europe": ["culture__country_of_birth__national", "culture__country_of_birth"],
                   "us": ["culture__nativity_place_of_birth"]},
    "religion": {"europe": ["religion__religion"]},
}
KINDS = {"europa/eurostat_cens_21cob_r3": "census", "xx/register": "population register, 1 Jan",
         "eeuu/acs5_2024": "ACS 5-year estimates"}


def _rows(source, region, level, year, layer, variable, cats):
    return [{"region_id": region, "level": level, "boundary_version": "V", "year": year, "layer": layer,
             "variable": variable, "category": c, "value": 1.0, "share": 1.0 / len(cats), "source_id": source}
            for c in cats]


def _write(tmp: Path) -> Path:
    rows = (_rows("europa/eurostat_cens_21cob_r3", "XX1", "NUTS3", 2021, "culture", "country_of_birth", ["A", "B"])
            + _rows("europa/eurostat_cens_21cob_r3", "YY1", "NUTS3", 2021, "culture", "country_of_birth", ["A"])
            + _rows("europa/eurostat_cens_21cob_r3", "ZZ1", "NUTS3", 2021, "culture", "country_of_birth",
                    [schema.NO_DATA_CATEGORY])
            + _rows("xx/register", "XX1", "NUTS3", 2026, "culture", "country_of_birth", ["A"])
            + _rows("xx/register", "XX1", "NUTS3", 2026, "religion", "religion", ["R"])
            + _rows("eeuu/acs5_2024", "06037", "county", 2024, "culture", "nativity_place_of_birth", ["Native"]))
    folder = tmp / "processed"
    folder.mkdir()
    pd.DataFrame(rows).to_csv(folder / "t.csv", index=False)
    return folder


def test_matrix_main_and_variants(tmp_path):
    mat = fr.matrix(fr.read_processed(_write(tmp_path)), UNIFIED, KINDS)
    xx = mat[(mat["country"] == "XX") & (mat["mode"] == "birthplace")].set_index("source_id")
    # The national register (key "...__national", first in priority) is main; Eurostat is a variant.
    assert xx.loc["xx/register", "main"] and not xx.loc["europa/eurostat_cens_21cob_r3", "main"]
    assert xx.loc["xx/register", "year_max"] == 2026
    assert xx.loc["xx/register", "kind"] == "population register, 1 Jan"
    # Where only Eurostat exists, it is the main variable even though it is second in the list.
    yy = mat[mat["country"] == "YY"]
    assert yy["main"].tolist() == [True]
    # `no data` padding is not a country with data; US sources are country US whatever the FIPS code.
    assert "ZZ" not in set(mat["country"])
    assert mat[mat["source_id"] == "eeuu/acs5_2024"]["country"].tolist() == ["US"]


def test_render_lists_missing_modes_and_candidates(tmp_path):
    mat = fr.matrix(fr.read_processed(_write(tmp_path)), UNIFIED, KINDS)
    cands = [{"country": "YY", "modes": ["birthplace"], "source": "Stat office", "url": "https://example.org",
              "status": "todo"}]
    text = fr.render(mat, cands)
    assert "| YY | Religion, Form of government |" in text.replace("Ethnicity, Nationality, Language, ", "")
    assert "[Stat office](https://example.org)" in text


def test_check_candidates():
    ok = {"country": "XX", "modes": ["religion"], "source": "S", "status": "unknown"}
    assert fr.check_candidates([ok]) == []
    assert fr.check_candidates([{**ok, "status": "maybe"}])
    assert fr.check_candidates([{**ok, "modes": ["wealth"]}])
    # done / none-newer must say what was searched; done / todo need the URL.
    assert fr.check_candidates([{**ok, "status": "none-newer"}])
    assert fr.check_candidates([{**ok, "status": "todo"}])


def test_config_candidates_are_valid():
    assert fr.check_candidates(fr.load_candidates()) == []


def test_source_kinds_strip_year():
    kinds = fr.source_kinds({"sourcekind.a": "census {year}", "sourcekind.b": "ACS 5-year estimates, 2020–{year}",
                             "sourcekind.default": "{year}"})
    assert kinds == {"a": "census", "b": "ACS 5-year estimates"}


def test_web_rows_keep_main_variables(tmp_path):
    mat = fr.matrix(fr.read_processed(_write(tmp_path)), UNIFIED, KINDS)
    rows = fr.web_rows(mat)
    assert [r["source_id"] for r in rows["XX"]["birthplace"]] == ["xx/register"]
    assert rows["XX"]["birthplace"][0]["years"] == "2026"
    assert rows["YY"]["birthplace"][0]["kind"] == "census"
