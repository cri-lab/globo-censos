"""Religious Congregations and Membership Study 2000 (ASARB via the ARDA), timeline year 2000 (QUESTIONS.md Q127.2)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_arda_rcms2000_timeline as t  # noqa: E402
import transform_census_us_decennial_timeline as sf1  # noqa: E402

pytestmark = pytest.mark.skipif(not t.have_raw(), reason="run pipeline/download_arda_rcms2000_timeline.py")


@pytest.fixture(scope="module")
def df():
    return t.transform()


def test_partitions_and_national_total(df):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["year"]) == {2000} and set(d["variable"]) == {"religious_adherents"}
    assert set(d["level"]) == {"nation", "state", "county"}
    sums = d.groupby(["level", "region_id"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    states = d[d["level"] == "state"]
    assert states["region_id"].nunique() == 51
    assert states["value"].sum() == 141_371_963                         # ARDA summary: adherents of the 149 groups
    assert states.groupby("category")["value"].sum().idxmax() == "Catholic Church"


def test_counties_changed_since_2000_left_out(df):
    d = df[(df["level"] == "county") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert not set(d["region_id"]) & sf1.CHANGED[2000]
    assert not d["region_id"].str.startswith("09").any()               # Connecticut: planning regions in CB2024
    nd = df[(df["level"] == "county") & (df["category"] == schema.NO_DATA_CATEGORY)]
    assert "30113" not in set(d["region_id"])                          # Yellowstone National Park: no adherents
    assert d["region_id"].nunique() + nd["region_id"].nunique() == df[df["level"] == "county"]["region_id"].nunique()


def test_group_names_as_published(df):
    cats = set(df["category"])
    assert {"Presbyterian Church (USA)", "Jewish Estimate", "Muslim Estimate", "Baha'i",
            "General Six Principle Baptists", "Association of Free Lutheran Congregations"} <= cats
    assert not any(c.endswith(("-", "--")) for c in cats)


def test_nation_is_the_sum_of_the_states(df):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    nation = d[d["level"] == "nation"].set_index("category")["value"]
    states = d[d["level"] == "state"].groupby("category")["value"].sum()
    assert set(d.loc[d["level"] == "nation", "region_id"]) == {"US"}
    assert nation.sort_index().equals(states.sort_index()) and nation.sum() == t.NATIONAL_TOTAL
