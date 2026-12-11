"""Ukraine 2001 census (Ukrstat) and the first-level geometry (geoBoundaries UKR ADM1)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_ukrstat_ukraine as tu  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "ukraine_ukrstat_census2001.csv"
CATALOG = schema.BOUNDARIES_DIR / "UAOBL2017.regions.csv"


def test_cells():
    assert tu.cell("1234") == 1234 and tu.cell("-") == 0 and tu.cell("x") is None
    with pytest.raises(ValueError):
        tu.cell("1 234")


def test_mother_tongue_is_built_from_published_cells_only():
    # [total, own language, Ukrainian, Russian, other]
    rows = {
        "Total population": [1000, 800, 20, 150, 10],
        "Ukrainian": [600, 500, None, 99, 1],
        "Russians": [300, 280, 15, None, 5],
        "Crimean Tatars": [90, 20, 5, 50, 4],
        "not specified": [10, 0, 0, 1, 0],
    }
    got = dict(tu.mother_tongue(rows))
    assert got[tu.UKRAINIAN] == 500 + 20
    assert got[tu.RUSSIAN] == 280 + 150
    assert got[tu.OWN_LANGUAGE.format("Crimean Tatars")] == 20
    assert tu.OWN_LANGUAGE.format("not specified") not in got  # zero own-language cell
    assert got[tu.OTHER_LANGUAGE] == 10
    assert got[tu.NOT_STATED] == 1000 - (520 + 430 + 20 + 10)
    assert sum(got.values()) == 1000


def test_catalog_has_the_27_first_level_units():
    cat = pd.read_csv(CATALOG, dtype=str)
    assert sorted(cat["region_id"]) == sorted(tu.TERRITORY_ISO.values())
    assert set(cat["level"]) == {"oblast"} and set(cat["country"]) == {"UA"}


def test_processed_file_partitions_each_total():
    df = schema.coerce(schema.read_table(PROCESSED))
    # the oblasts plus Ukraine as one country unit ("UA")
    assert set(df["region_id"]) == set(tu.TERRITORY_ISO.values()) | {"UA"}
    assert set(df["variable"]) == {"ethnicity", "mother_tongue", "place_of_birth", "citizenship_country"}
    assert set(df["year"]) == {2001}
    cz = df[df["variable"] == "citizenship_country"]
    df = df[df["variable"] != "citizenship_country"]
    sums = df.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    # Citizenship (Q72 = A): rows as published; in 10 territories they exceed the total by 4-48 persons
    cz_sums = cz.groupby("region_id")["share"].sum()
    assert (cz_sums >= 1 - 1e-9).all() and (cz_sums < 1.0001).all()
    assert (cz_sums > 1 + 1e-9).sum() == 10
    assert cz[cz["category"] == tu.CZ_NOT_STATED]["region_id"].nunique() == 17 + 1   # 17 oblasts and the country
    # Same total population in both variables of a region (the same census table).
    totals = df.groupby(["region_id", "variable"])["value"].sum().unstack()
    assert (totals.nunique(axis=1) == 1).all()
    assert int(totals["ethnicity"].drop("UA").sum()) == int(totals.at["UA", "ethnicity"]) == 48_240_902  # "Total population" of the Ukraine table (k_t=00)
    assert (df["value"] > 0).all()
    ns = df[df["category"] == tu.NOT_STATED]
    assert ns["share"].max() < 0.05


def test_place_of_birth_rows():
    df = schema.coerce(schema.read_table(PROCESSED))
    pob = df[df["variable"] == "place_of_birth"]
    cats = set(pob["category"])
    assert {"Autonomous Republic of Crimea", "Russian Federation", tu.BP_ABROAD_REST, tu.BP_NOT_STATED} <= cats
    assert tu.BP_ABROAD_ROW not in cats and "" not in cats  # the subtotal is replaced by its parts
    kyiv = pob[pob["region_id"] == "UA-30"].set_index("category")["value"]
    assert kyiv["The city of Kyiv (town's council)"] == 1_229_826  # table 6.1W, k_t=80
    assert kyiv[tu.BP_NOT_STATED] == 41_372
