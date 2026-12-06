"""DfE spring school census, January 2026 (England, pupils only) -> common format (QUESTIONS.md Q83)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_dfe_school_census as t  # noqa: E402


@pytest.mark.skipif(not t.RAW.is_file(), reason="run pipeline/download_dfe_school_census.py")
def test_transform():
    df = t.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"ethnicity_pupils", "first_language_pupils"}
    assert set(d["year"]) == {2026}
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()                              # exact partitions of the published total
    n = d.groupby("variable")["category"].nunique()
    assert n["ethnicity_pupils"] == 19 and n["first_language_pupils"] == 3   # 18 groups + Unclassified; 3 languages
    lad = d[d["boundary_version"] == "UKLAD2023"]
    assert lad["region_id"].str.startswith("E").all() and lad["region_id"].nunique() == 132
    assert not lad["region_id"].str.startswith("E10").any()             # two-tier counties are never spread
    cty = d[d["boundary_version"] == "UKCTY2023"]
    assert cty["region_id"].str.startswith("E10").all() and cty["region_id"].nunique() == 21
    assert set(cty["level"]) == {"local_authority"}
    itl = d[d["boundary_version"] == "UKITL2021"]
    assert set(itl["region_id"]) == set(t.REGION_ITL1.values())
    newham = lad[(lad["region_id"] == "E09000025") & (lad["variable"] == "ethnicity_pupils")]
    assert newham.sort_values("share").iloc[-1]["category"] == "Asian - Bangladeshi"
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert {"E07000110", "W06000015", "S12000036"} <= set(nd["region_id"])   # Maidstone (Kent), Cardiff, Edinburgh
    assert {"TLL", "TLM", "TLN"} <= set(nd["region_id"])
