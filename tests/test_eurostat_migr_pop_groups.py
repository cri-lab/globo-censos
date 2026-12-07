"""Eurostat broad groups of citizenship / country of birth for Croatia, Greece and Cyprus (transform_eurostat_migr_pop_groups.py)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_eurostat_migr_pop_groups as tg  # noqa: E402

pytestmark = pytest.mark.skipif(not (tg.RAW / "migr_pop1ctz.json").is_file(), reason="raw Eurostat files not downloaded")


def test_groups_partition_whole_population():
    df = tg.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["region_id"]) == {"HR", "EL", "CY", "PL", "MT", "IE", "LI"} and set(d["level"]) == {"NUTS0"}
    assert set(d["variable"]) == {"citizenship_group", "country_of_birth_group"}
    for (rid, _), g in d.groupby(["region_id", "variable"]):
        assert abs(g["share"].sum() - 1) < 1e-9 and g["category"].is_unique
        if rid != "LI":   # Liechtenstein: most residents are foreign citizens / foreign-born
            assert g.set_index("category")["share"].idxmax() == "Reporting country"
    # overlapping aggregates are never used
    assert not {"Foreign country", "Foreign country and stateless", "Total"} & set(d["category"])
    assert not any("EFTA" in c or "Candidate" in c for c in d["category"])
