"""Spain, INE ECEPOV-2021 most frequent initial language (transform_ine_spain_ecepov2021.py)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_ine_spain_ecepov2021 as tf  # noqa: E402

pytestmark = pytest.mark.skipif(not (tf.RAW / f"{tf.PROVINCES[-1]}.json").exists(),
                                reason="raw INE ECEPOV-2021 tables not downloaded")


@pytest.fixture(scope="module")
def result():
    return tf.transform()


def data(df):
    return df[df["category"] != schema.NO_DATA_CATEGORY]


def test_spain_total(result):
    df, _ = result
    es = data(df)[data(df)["region_id"] == "ES"]
    # Table 55485, totals of place of birth, age and sex: Total 46,181,637; Castellano 34,477,775
    assert abs(es["value"].sum() - 46181637) <= 46181637 * tf.REL_TOLERANCE
    castellano = es.loc[es["category"] == "Castellano"]
    assert castellano["value"].item() == 34477775
    assert castellano["share"].item() == pytest.approx(34477775 / 46181637)   # share of the published Total


def test_barcelona(result):
    df, labels = result
    b = data(df)[data(df)["region_id"] == "ES511"]   # Barcelona, table 55680
    assert abs(b["value"].sum() - 5489133) <= 2
    assert b.loc[b["category"] == "Castellano y catalán", "value"].item() == 600738
    assert "Otra" in set(b["category"])
    assert labels["mother_tongue"]["Catalán"]


def test_levels_and_shares(result):
    df, _ = result
    d = data(df)
    n = d.groupby("level")["region_id"].nunique().to_dict()
    assert n["NUTS0"] == 1 and n["NUTS2"] == 19
    assert n["NUTS3"] == 52 - 3   # Balearic and Canary provinces are not single NUTS 3 units
    sums = d.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 2 * tf.REL_TOLERANCE).all()
    assert set(d["year"]) == {2021} and set(d["variable"]) == {"mother_tongue"}


def test_no_duplicates_and_no_data_elsewhere(result):
    df, _ = result
    assert not df.duplicated(["region_id", "level", "variable", "year", "category"]).any()
    other = df[~df["region_id"].str.startswith("ES")]
    assert set(other["category"]) == {schema.NO_DATA_CATEGORY}


def test_suppressed_cells_residual(result):
    df, labels = result
    avila = data(df)[data(df)["region_id"] == "ES411"]   # Ávila, table 55677: the Inglés cell is empty
    assert "Inglés" not in set(avila["category"])
    # published Total 153,373 minus the published languages 153,158
    assert avila.loc[avila["category"] == tf.SUPPRESSED, "value"].item() == 215
    assert labels["mother_tongue"][tf.SUPPRESSED] == tf.SUPPRESSED
