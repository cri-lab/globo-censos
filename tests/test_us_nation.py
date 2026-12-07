"""United States as one unit (level `nation`, region_id `US`): national figures as published, never sums of states."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_acs as acs  # noqa: E402

FILES = ["eeuu_acs_B03002.csv", "eeuu_acs_B04006.parquet", "eeuu_acs_B05001.csv", "eeuu_acs_B05006.parquet",
         "eeuu_acs_B05012_B05006.parquet", "eeuu_acs_C16001.csv", "eeuu_asarb_usrc2020.parquet",
         "eeuu_census_decennial_timeline.csv", "eeuu_census_decennial_timeline_sf3.parquet",
         "eeuu_acs5_2024_timeline.parquet", "eeuu_acs1_2006_timeline.parquet", "eeuu_acs1_2007_2009_timeline.parquet",
         "eeuu_acs1_seq_timeline.parquet"]


def _read(name: str) -> pd.DataFrame:
    path = schema.PROCESSED_DIR / name
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path, dtype={"region_id": str})


def test_nation_catalog_has_one_region():
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "CB2024_nation.regions.csv", dtype=str)
    assert cat[["level", "region_id", "name"]].values.tolist() == [["nation", "US", "United States"]]


@pytest.mark.parametrize("name", FILES)
def test_every_us_source_has_nation_rows(name):
    df = _read(name)
    nation = df[df["level"] == "nation"]
    assert set(nation["region_id"]) == {"US"}
    assert set(nation["boundary_version"]) == {"CB2024"}
    real = nation[nation["category"] != schema.NO_DATA_CATEGORY]
    for (year, variable), g in real.groupby(["year", "variable"]):
        assert g["share"].sum() == pytest.approx(1, abs=0.005), (year, variable)
    # every variable of the state level exists for the nation, at least as new as the newest state figure, and
    # (timelines) every census year whose states have figures has a national figure too
    state = df[(df["level"] == "state") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert set(state["variable"]) == set(real["variable"])
    for variable, g in state.groupby("variable"):
        years = set(real.loc[real["variable"] == variable, "year"])
        assert max(years) >= g["year"].max(), variable
        if g["source_id"].nunique() == 1 and len(set(g["year"])) > 1:
            assert set(g["year"]) <= years, variable


def test_acs_nation_uses_newest_release_like_states():
    df = _read("eeuu_acs_B03002.csv")
    nation = df[df["level"] == "nation"]
    assert set(nation["year"]) == {acs.PRODUCTS[0][1]}
    assert set(nation["source_id"]) == {acs.source_id(*acs.PRODUCTS[0])}


def test_acs_nation_is_the_published_united_states_record(tmp_path, monkeypatch):
    """GEO_ID 0100000US -> region_id US; values are taken as published (not a sum of the states)."""
    d = tmp_path / "acs1_2025"
    d.mkdir()
    (d / "ACS20251YR_Table_Shells.txt").write_text(
        "Table ID|Line|Indent|Unique ID|Label\n"
        "B05001|1|0|B05001_001|Total:\nB05001|2|1|B05001_002|U.S. citizen\nB05001|3|1|B05001_003|Not a citizen\n",
        encoding="utf-8")
    (d / "acsdt1y2025-b05001.dat").write_text(
        "GEO_ID|B05001_E001|B05001_E002|B05001_E003\n"
        "0100000US|1000|900|100\n0400000US06|10|8|2\n0400000US48|20|15|5\n", encoding="utf-8")
    monkeypatch.setattr(acs, "raw_dir", lambda product, year: d)
    out = acs.transform_release("B05001", 1, 2025)
    us = out[out["level"] == "nation"].set_index("category")
    assert us.index.tolist() == ["U.S. citizen", "Not a citizen"]
    assert set(us["region_id"]) == {"US"}
    assert us.loc["U.S. citizen", "value"] == 900 and us.loc["Not a citizen", "share"] == pytest.approx(0.1)
