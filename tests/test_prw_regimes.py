"""Form-of-government mode (QUESTIONS.md Q165): Political Regimes of the World v3.0 as published."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import schema  # noqa: E402
import transform_prw_regimes as t  # noqa: E402

pytestmark = pytest.mark.skipif(not t.RAW.is_file(), reason="raw workbook missing")


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return t.build()


def cat(df, area, rid, year):
    s = df[(df["area"] == area) & (df["region_id"] == rid) & (df["year"] == year)]["category"]
    assert len(s) == 1, (area, rid, year)
    return s.iloc[0]


def test_years_and_layer(df):
    assert df["year"].min() == 2000 and df["year"].max() == 2024
    assert set(df["layer"]) == {"politics"} and "politics" in schema.LAYERS


def test_categories_as_published(df):
    assert cat(df, "europe", "DE", 2024) == "Parliamentarism, republic"
    assert cat(df, "europe", "ES", 2024) == "Parliamentarism, monarchy"
    assert cat(df, "europe", "FR", 2024) == "Semi-presidentialism, republic"
    assert cat(df, "us", "US", 2024) == "Presidentialism, republic"
    assert cat(df, "europe", "RU", 2024) == "Personalist rule"


def test_changes_over_time(df):
    assert cat(df, "europe", "AM", 2017) == "Personalist rule" and cat(df, "europe", "AM", 2018).startswith("Parliamentarism")
    assert cat(df, "europe", "TR211", 2015) != cat(df, "europe", "TR211", 2016) == "Personalist rule"
    assert cat(df, "europe", "RS", 2003) == cat(df, "europe", "ME", 2003)   # Federal Republic of Yugoslavia


def test_every_unit_of_a_country_and_gaps(df):
    # Ukraine and Andorra as one unit each at the Countries level (user request 2026-12-10), not their oblasts/parishes.
    for bv, rid in (("UAADM2017", "UA"), ("ADADM2007", "AD")):
        one = df[(df["boundary_version"] == bv) & (df["year"] == 2024)]
        assert list(one["region_id"]) == [rid] and one["category"].iloc[0] != schema.NO_DATA_CATEGORY
    assert not df["boundary_version"].isin(["UAOBL2017", "ADPAR2007"]).any()
    assert cat(df, "europe", "MD-SN", 2024) == schema.NO_DATA_CATEGORY   # Transnistria
    assert cat(df, "europe", "XK", 2005) == schema.NO_DATA_CATEGORY
    nuts_ua = df[(df["boundary_version"] == "NUTS2024") & (df["region_id"] == "UA") & (df["year"] == 2024)]
    assert list(nuts_ua["category"]) == [schema.NO_DATA_CATEGORY]      # NUTS 0 Ukraine is not drawn
    nd = df["category"] == schema.NO_DATA_CATEGORY
    assert df.loc[nd, ["value", "share"]].isna().all().all() and (df.loc[~nd, "share"] == 1).all()
