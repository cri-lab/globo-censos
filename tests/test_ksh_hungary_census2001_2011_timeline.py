"""Hungary 2001 and 2011 censuses, population by country of citizenship (KSH 2011 regional tables 1.1.2.3)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_ksh_hungary_census2001_2011_timeline as t  # noqa: E402

needs_raw = pytest.mark.skipif(not t.have_raw(),
                               reason="run pipeline/download_ksh_hungary_census2001_2011_timeline.py")


def test_number():
    assert t.number(12.0) == 12 and t.number("–") == 0 and t.number(float("nan")) is None
    with pytest.raises(ValueError):
        t.number("..")


def test_changed_regions():
    assert t.changed_regions(2001) == t.changed_regions(2011) == {"HU213", "HU232", "HU21", "HU23"}
    assert t.changed_regions(2022) == set()


@needs_raw
def test_territories():
    names = {xx: t.territory(f"{xx:02d}") for xx in range(21)}
    assert names[0] == "HU" and names[1] == "Budapest" and names[6] == "Csongrád" and names[20] == "Zala"


@needs_raw
def test_erratum_is_still_published():
    # the national file still lists Croatia 2001 = 1246 while its European subtotal implies 369
    with pytest.raises(ValueError, match="continent subtotal"):
        t.parse("00")


@needs_raw
def test_transform():
    df, labels = t.transform()
    assert (df["source_id"] == t.SOURCE_ID).all() and set(df["year"]) == {2001, 2011}
    assert set(zip(df["layer"], df["variable"])) == {("culture", "citizenship_country")}
    hu = df[df["region_id"].str.startswith("HU")]
    data = hu[hu["category"] != schema.NO_DATA_CATEGORY]
    nd = hu[hu["category"] == schema.NO_DATA_CATEGORY]
    for y in (2001, 2011):
        # Balatonvilágos (< 1 %): the changed counties keep their figures (territory note), nothing is 'no data'
        assert nd.loc[nd["year"] == y, "region_id"].empty
        assert data.loc[data["year"] == y, "region_id"].nunique() == 1 + 8 + 20
    assert (data.groupby(["region_id", "year"])["share"].sum() - 1).abs().max() < 1e-9
    tot = data.groupby(["region_id", "year"])["value"].sum()
    assert tot[("HU", 2001)] == 10198315 and tot[("HU", 2011)] == 9937628      # census populations (table)
    assert tot[("HU11", 2011)] == tot[("HU110", 2011)] and tot[("HU12", 2011)] == tot[("HU120", 2011)]
    cro = data[(data["region_id"] == "HU") & (data["year"] == 2001) & (data["category"] == "Horvátország")]
    assert cro["value"].tolist() == [369]
    assert set(data["category"]) == set(labels["citizenship_country"])
    assert labels["citizenship_country"]["Magyarország"] == "Hungary"
    # nothing outside Hungary has data
    assert (df.loc[~df["region_id"].str.startswith("HU"), "category"] == schema.NO_DATA_CATEGORY).all()


def test_processed_file():
    f = schema.PROCESSED_DIR / f"{t.NAME}.parquet"
    if not f.exists():
        pytest.skip("processed file not written")
    df = pd.read_parquet(f)
    assert (df["source_id"] == t.SOURCE_ID).all()
