"""Greek 2001 census (ELSTAT) for the timeline (QUESTIONS.md Q84)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_elstat_greece_census2001_timeline as gr  # noqa: E402
import validate  # noqa: E402


def _value(d, rid, category):
    (v,) = d.loc[(d["region_id"] == rid) & (d["category"] == category), "value"]
    return v


@pytest.mark.skipif(not gr.have_raw(), reason="run download_elstat_greece_census2001_timeline.py")
def test_greece_census2001():
    df, labels = gr.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["year"]) == {2001} and set(d["variable"]) == {"citizenship_country"}
    assert (d["source_id"] == "ellada/elstat_census2001_timeline").all()
    total = d.groupby(["level", "region_id"])["value"].sum()
    assert total["NUTS0", "EL"] == 10934097                                  # census of 18 March 2001 (Μ17, Μ02)
    athos = 1961                                                              # Άγιον Όρος, in no NUTS 2/3 polygon
    assert total["NUTS2"].sum() == 10934097 - athos
    assert total["NUTS2", "EL52"] == 1876558 - athos                          # Central Macedonia without Athos
    assert total["NUTS2", "EL30"] == 3894573
    assert total["NUTS3", "EL651"] == 102392 + 91326                         # Argolida + Arcadia
    regions = d.drop_duplicates("region_id").groupby("level").size()
    assert regions["NUTS2"] == 13 and regions["NUTS3"] == 49
    gaps = set(df.loc[df["category"] == schema.NO_DATA_CATEGORY, "region_id"])
    assert {"EL301", "EL302", "EL303", "EL304"} <= gaps                       # Athens nomarchy never split
    assert _value(d, "EL", "Ελληνική (1)") == 10171906
    assert _value(d, "EL", "Αλβανία") == 438036
    assert _value(d, "EL", "Χωρίς υπηκοότητα - Αδιευκρίνιστη υπηκοότητα") == 378
    assert _value(d, "EL422", "Ελληνική (1)") == 99098                        # nomos of the Cyclades
    assert labels["citizenship_country"]["Π.Γ.Δ.Μ."] == "Former Yugoslav Republic of Macedonia"
