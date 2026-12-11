"""Older years for the timeline (QUESTIONS.md Q84): Italian census 2001 (ISTAT) and Luxembourg censuses 2001/2011
(STATEC)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_istat_census2001_timeline as it  # noqa: E402
import transform_statec_census_timeline as lu  # noqa: E402


def _check(df, years, source_id):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert sorted(d["year"].unique()) == years
    assert (df["source_id"] == source_id).all()
    sums = d.groupby(["region_id", "variable", "year"])["share"].sum()
    assert ((sums - 1).abs() < 0.005).all()
    assert not df.duplicated(["region_id", "layer", "variable", "year", "category"]).any()
    return d


@pytest.mark.skipif(not it.have_raw(), reason="run download_istat_census2001_timeline.py")
def test_italy_census2001():
    df, labels = it.transform()
    d = _check(df, [2001], it.SOURCE_ID)
    assert set(d["variable"]) == {"foreign_citizenship_country"}
    assert d[d["region_id"] == "IT"]["value"].sum() == 1334889         # foreign and stateless residents, 21 Oct 2001
    n2 = set(d[d["level"] == "NUTS2"]["region_id"])
    assert "ITI3" not in n2 and "IT-HIST-ITI3" in n2                  # Marche with the Montefeltro (moved 2009/2021)
    assert "ITI4" in n2 and "ITG2" in n2                               # Lazio; Sardinia (whole region unchanged)
    n3 = set(d[d["level"] == "NUTS3"]["region_id"])
    assert not {"ITC4C", "ITC4D", "ITF47", "ITF48", "ITI35"} & n3      # provinces split after 2001
    assert len(labels[it.VARIABLE]) == 6


@pytest.mark.skipif(not lu.have_raw(), reason="run download_statec_census_timeline.py")
def test_luxembourg_censuses():
    df, _ = lu.transform()
    d = _check(df, [1991, 2001, 2011], lu.SOURCE_ID)
    tot = d[d["region_id"] == "LU"].groupby(["variable", "year"])["value"].sum()
    assert tot[("citizenship_country", 2001)] == 439539 and tot[("citizenship_country", 2011)] == 512353
    assert tot[("country_of_birth", 2011)] == 512353
    assert tot[("citizenship_country", 1991)] == tot[("country_of_birth", 1991)] == 384634   # census of 1 March 1991
    lux = d[(d["region_id"] == "LU") & (d["year"] == 1991) & (d["variable"] == "citizenship_country")]
    assert dict(zip(lux["category"], lux["value"]))["Portuguese"] == 39303
    assert set(d["region_id"]) == {"LU", "LU00", "LU000"}
