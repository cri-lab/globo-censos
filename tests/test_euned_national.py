"""Election mode (QUESTIONS.md Q164): EU-NED national parliamentary elections as published; party families."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import schema  # noqa: E402
import election_families as ef  # noqa: E402
import transform_euned_national as t  # noqa: E402

pytestmark = pytest.mark.skipif(not (t.RAW.is_file() and (ef.REF / "external-parties.csv").is_file()),
                                reason="raw EU-NED / Party Facts files missing")


@pytest.fixture(scope="module")
def built():
    return t.build()


def test_election_order():
    assert t.election_order("2024 (Oct.)") == (2024, 10) and t.election_order("2024 (June)") == (2024, 6)
    assert t.election_order("2023") == (2023, 0)


def test_shares_and_regions(built):
    current, timeline, _, _ = built
    for df in (current, timeline):
        data = df[df["category"] != schema.NO_DATA_CATEGORY]
        sums = data.groupby(["region_id", "year"])["share"].sum()
        assert ((sums - 1).abs() < 1e-9).all()
    cur = current[current["category"] != schema.NO_DATA_CATEGORY]
    assert set(cur.loc[cur["region_id"].str.startswith("TR"), "region_id"]) == {"TR211", "TR212", "TR213"}
    assert not cur["region_id"].str.startswith("UK").any()            # United Kingdom: no ITL 2 geometry yet
    assert cur.groupby("region_id")["year"].nunique().max() == 1
    assert cur.loc[cur["region_id"] == "DE300", "year"].iloc[0] == 2025


def test_two_elections_in_a_year_keep_the_later(built):
    current, _, _, _ = built
    bg = current[(current["region_id"] == "BG411") & (current["category"] != schema.NO_DATA_CATEGORY)]
    assert set(bg["year"]) == {2024} and len(bg) > 0


def test_valid_votes_not_attributed_get_their_own_row(built):
    _, timeline, _, _ = built
    es = timeline[(timeline["region_id"] == "ES300") & (timeline["year"] == 2011)]   # blank votes are valid in Spain
    assert t.UNATTRIBUTED_CATEGORY in set(es["category"])


def test_families(built):
    *_, fams = built
    assert fams["IT"]["MOVIMENTO 5 STELLE"] == ef.UNALIGNED                      # "no family" in ParlGov
    assert ef.family("PL", "KO", None) == "Conservative"                        # Civic Coalition -> PO
    assert ef.family("HR", "KUKURIKU", None) == "Social democracy"             # leader SDP
    assert ef.family("FR", "NUP", None) == ef.family("FR", "UG", None) == "Communist/Socialist"   # leader LFI
    assert ef.family("TR", "INDEPENDENT", None) == "Independents"
    assert ef.family("AT", "OTHER", None) == ef.OTHER
    assert fams["BE"]["Socialistische Partij"] != fams["NL"]["Socialistische Partij"]
