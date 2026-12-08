"""Belgium, Statbel nationality by municipality (transform_statbel_popstranger.py) on the downloaded raw files."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statbel_popstranger as ts  # noqa: E402

pytestmark = pytest.mark.skipif(not ts.have_raw(), reason="raw Statbel files not downloaded (not versioned)")


@pytest.fixture(scope="module")
def result():
    return ts.transform()


def test_current_and_timeline_levels(result):
    current, timeline, labels, unlabelled, unchanged, be_lau = result
    d = current[current["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["year"]) == {2026} and set(d["variable"]) == {"citizenship_country"}
    assert d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict() == \
        {"LAU": 551, "NUTS0": 1, "NUTS2": 11}
    t = timeline[timeline["category"] != schema.NO_DATA_CATEGORY]
    assert set(t["year"]) == set(range(2000, 2026))
    per_year = t[t["level"] == "LAU"].groupby("year")["region_id"].nunique()
    assert per_year[2000] == per_year[2018] == 563 and per_year[2019] == per_year[2024] == 581 and per_year[2025] == 551
    for df in (current, timeline):
        g = df[df["category"] != schema.NO_DATA_CATEGORY].groupby(["region_id", "year"])["share"].sum()
        assert ((g - 1).abs() < 1e-9).all()
    assert not unlabelled and all(labels["citizenship_country"].values())


def test_2025_mergers(result):
    *_, unchanged, be_lau = result
    gone = be_lau - unchanged
    # Antwerp kept its code when it absorbed Borsbeek on 1 January 2025: not comparable with its LAU 2024 polygon
    assert {"BE_11002", "BE_11007", "BE_44040", "BE_44043"} <= gone and "BE_21004" in unchanged
    assert len(gone) == 30


def test_belgium_total_and_categories(result):
    current, *_ = result
    be = current[(current["region_id"] == "BE") & (current["category"] != schema.NO_DATA_CATEGORY)]
    assert be["value"].sum() == 11867634                     # published TOTAAL, België, 1 January 2026
    assert be.loc[be["category"] == "België", "share"].iloc[0] > 0.75
    assert not be["category"].str.startswith("TOTAAL").any()  # continent subtotals are not categories
