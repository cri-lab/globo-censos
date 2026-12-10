"""Regimes of the World variant of the form-of-government mode (user request 2026-12-10): V-Dem v16 as published."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import schema  # noqa: E402
import transform_vdem_regimes as t  # noqa: E402

pytest.importorskip("pyreadr")
pytestmark = pytest.mark.skipif(not (t.RAW.is_file() and t.CODEBOOK.is_file()), reason="raw V-Dem files missing")


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return t.build()


def cat(df, area, rid, year):
    s = df[(df["area"] == area) & (df["region_id"] == rid) & (df["year"] == year)]["category"]
    assert len(s) == 1, (area, rid, year)
    return s.iloc[0]


def test_codebook_labels():
    assert t.labels() == {0: "Closed autocracy", 1: "Electoral autocracy", 2: "Electoral democracy",
                          3: "Liberal democracy"}


def test_years_and_variable(df):
    assert df["year"].min() == 2000 and df["year"].max() == 2025
    assert set(df["variable"]) == {"regimes_of_the_world"} and set(df["layer"]) == {"politics"}


def test_categories_as_published(df):
    assert cat(df, "europe", "RS", 2025) == "Electoral autocracy"
    assert cat(df, "europe", "BY", 2025) == "Closed autocracy"
    assert cat(df, "europe", "SE", 2025) == "Liberal democracy"       # V-Dem code SWE (PRW: SWD)
    assert cat(df, "europe", "RO", 2025) != schema.NO_DATA_CATEGORY   # V-Dem code ROU (PRW: ROM)
    assert cat(df, "europe", "ME", 2003) != schema.NO_DATA_CATEGORY   # Montenegro's own series
    assert cat(df, "europe", "TR211", 2025) == cat(df, "europe", "TR213", 2025)


def test_gaps(df):
    for rid in ("AD", "LI", "MC", "SM"):   # not in V-Dem
        assert cat(df, "europe", rid, 2025) == schema.NO_DATA_CATEGORY
    assert cat(df, "europe", "MD-SN", 2025) == schema.NO_DATA_CATEGORY
    nd = df["category"] == schema.NO_DATA_CATEGORY
    assert df.loc[nd, ["value", "share"]].isna().all().all() and (df.loc[~nd, "share"] == 1).all()
