"""Portugal, INE ICOT 2023 self-declared ethnic group, country level (transform_ine_portugal_icot2023.py)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_ine_portugal_icot2023 as tf  # noqa: E402

pytestmark = pytest.mark.skipif(not (tf.RAW / "Quadros_ICOT2023_rev.xlsx").exists(),
                                reason="raw INE ICOT files not downloaded")


@pytest.fixture(scope="module")
def result():
    return tf.transform()


def test_portugal_row(result):
    df, _ = result
    pt = df[(df["region_id"] == "PT") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert set(pt["year"]) == {2023} and set(pt["level"]) == {"NUTS0"}
    # Quadro 1, Portugal row, thousands of persons aged 18 to 74: Branco 6,381.8; Total 7,585.0
    assert pt.loc[pt["category"] == "Branco", "value"].item() == 6381800
    assert pt["value"].sum() == 7585000
    assert abs(pt["share"].sum() - 1) < 1e-9


def test_residual_is_not_a_published_group(result):
    df, labels = result
    pt = df[(df["region_id"] == "PT") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert pt.loc[pt["category"] == tf.RESIDUAL, "value"].item() == 667600
    assert labels["ethnicity"]["Cigano"] == "Roma (Cigano)"   # Q161: not INE's "Gypsy"
    assert len(labels["ethnicity"]) == 6


def test_other_countries_no_data(result):
    df, _ = result
    other = df[df["region_id"] != "PT"]
    assert len(other) > 30 and set(other["category"]) == {schema.NO_DATA_CATEGORY}
    assert other["share"].isna().all()
