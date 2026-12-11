"""2001 censuses of Spain (INE) and Portugal (INE) for the timeline (QUESTIONS.md Q84)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_ine_portugal_census2001_timeline as pt  # noqa: E402
import transform_ine_spain_censo2001_timeline as es  # noqa: E402
import validate  # noqa: E402


def _data(df, prefix):
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["year"]) == {2001}
    assert (d["source_id"] == f"{prefix}_timeline").all()
    return d


def _value(d, rid, variable, category):
    (v,) = d.loc[(d["region_id"] == rid) & (d["variable"] == variable) & (d["category"] == category), "value"]
    return v


@pytest.mark.skipif(not es.have_raw(), reason="run download_ine_spain_censo2001_timeline.py")
def test_spain_census2001():
    df, labels = es.transform()
    d = _data(df, "espana/ine_censo2001")
    total = d.groupby(["variable", "level"])["value"].sum()
    assert (total.xs("NUTS0", level="level") == 40847371).all()           # census population, 1 Nov 2001
    assert (total.xs("NUTS2", level="level") == 40847371).all()
    counts = d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size()
    assert counts.xs("NUTS2", level="level").eq(19).all()
    assert counts.xs("NUTS3", level="level").eq(49).all()                   # island provinces stay 'no data'
    assert _value(d, "ES", "citizenship_country", "Marruecos") == 247941
    assert _value(d, "ES", "country_of_birth", "España") == 38675170
    assert _value(d, "ES300", "citizenship_country", "Ecuador") == 86246
    assert labels["citizenship_country"]["Burkina Fasso"] == "Burkina Faso"
    assert not d["level"].eq("LAU").any()                                   # no country detail by municipality


@pytest.mark.skipif(not pt.have_raw(), reason="run download_ine_portugal_census2001_timeline.py")
def test_portugal_census2001():
    df, labels = pt.transform()
    d = _data(df, "portugal/ine_census2001")
    pt_total = d[d["region_id"] == "PT"].groupby("variable")["value"].sum()
    assert pt_total["citizenship_country"] == pt_total["country_of_birth"] == 10356117
    assert pt_total["religion"] == 8699515                                  # aged 15+
    regions = d.drop_duplicates(["variable", "region_id"]).groupby("variable")["region_id"].apply(set)
    assert regions["citizenship_country"] == {"PT", "PT11", "PT15", "PT20", "PT30", "PT150", "PT200", "PT300",
                                              "PT-HIST-16", "PT-HIST-17", "PT-HIST-18"}   # NUTS 2002 regions (Q168)
    assert {"PT111", "PT112", "PT1A0", "PT1B0", "PT1A", "PT1B"} <= regions["religion"]
    assert not regions["religion"] & {"PT16", "PT1C", "PT1D", "PT119", "PT11A"}  # redrawn since 2002
    assert _value(d, "PT", "citizenship_country", "Cabo Verde") == 33145
    assert _value(d, "PT", "country_of_birth", "Angola") == 174210
    assert _value(d, "PT1A0", "religion", "Católica") == 1241525
    assert labels["country_of_birth"]["Portuguesa"] == "Portugal"
