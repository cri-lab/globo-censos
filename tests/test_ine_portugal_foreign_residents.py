"""Portugal, INE foreign residents with legal status by nationality (transform_ine_portugal_foreign_residents.py)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_ine_portugal_foreign_residents as tf  # noqa: E402

pytestmark = pytest.mark.skipif(not tf.have_raw(), reason="raw INE files not downloaded")


@pytest.fixture(scope="module")
def result():
    return tf.transform()


def test_national_total(result):
    df, labels = result
    pt = df[(df["region_id"] == "PT") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert set(pt["year"]) == {2023} and set(pt["level"]) == {"NUTS0"}
    # INE 0013219, Portugal, Total, 31 December 2023 (foreign residents only)
    assert pt["value"].sum() == 1044238
    assert pt.loc[pt["category"] == "Brasil", "value"].item() == 368391
    assert abs(pt["share"].sum() - 1) < 1e-9
    assert "Portuguesa" not in set(pt["category"]) and tf.NOT_PUBLISHED not in set(pt["category"])
    assert set(labels[tf.VARIABLE]) == set(pt["category"])


def test_levels(result):
    df, _ = result
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 9, "NUTS3": 26, "municipality": 308}
    assert d["region_id"].str.startswith("PT").all()
    sums = d.groupby(["level", "region_id"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    # NUTS 3 regions add up to Portugal
    n3 = d[d["level"] == "NUTS3"]["value"].sum()
    assert n3 == 1044238
    # the 308 concelhos (PTCON2024, Q105.1) add up to Portugal too
    muni = d[d["level"] == "municipality"]
    assert set(muni["boundary_version"]) == {"PTCON2024"} and muni["value"].sum() == n3
    assert muni["region_id"].str.fullmatch(r"PT_\d{4}").all()
