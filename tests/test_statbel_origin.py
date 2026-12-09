"""Belgium, Statbel population by origin and place of birth, 1 January 2001-2026 (QUESTIONS.md Q154, option A)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statbel_origin as be  # noqa: E402
import validate  # noqa: E402

pytestmark = pytest.mark.skipif(not be.have_raw(), reason="run download_statbel_origin.py and download_statbel_popstranger.py")


@pytest.fixture(scope="module")
def result():
    return be.transform()


def data(df):
    return df[df["category"] != schema.NO_DATA_CATEGORY]


def test_current_2026(result):
    current, _, labels = result
    assert validate.validate(current, validate.load_region_catalog()) == []
    d = data(current)
    assert set(d["year"]) == {2026} and (d["source_id"] == "belgique/statbel_origin").all()
    assert set(d["variable"]) == {"citizenship", "country_of_birth"}
    regions = d.groupby(["variable", "level"])["region_id"].nunique()
    for v in ("citizenship", "country_of_birth"):
        assert regions[(v, "NUTS0")] == 1 and regions[(v, "NUTS2")] == 11
        assert regions[(v, "LAU")] == 551          # LAU 2024 communes unchanged by the 2025 mergers
    lau = set(d[d["level"] == "LAU"]["region_id"])
    assert "BE_11002" not in lau and "BE_21004" in lau      # Antwerp absorbed Borsbeek in 2025; Brussels city
    totals = d.groupby(["variable", "level"])["value"].sum()
    for v in ("citizenship", "country_of_birth"):
        # population of the National Register, 1 January 2026 (= the TOTAAL of Statbel's nationality table)
        assert totals[(v, "NUTS0")] == totals[(v, "NUTS2")] == 11867634
    be_ = d[d["region_id"] == "BE"].set_index(["variable", "category"])["value"]
    assert be_[("citizenship", "Non-belge")] == 1635132
    assert be_[("citizenship", "Belge ayant une origine étrangère")] == 763875 + 566621 + 1379315
    assert be_[("citizenship", "Belge d'origine belge")] == 7522691
    assert be_[("country_of_birth", "Né hors Belgique")] == 2397671
    assert all(c in labels[v] for v, c in zip(d["variable"], d["category"]))


def test_timeline(result):
    _, timeline, _ = result
    d = data(timeline)
    assert set(d["year"]) == set(range(2001, 2026)) and (d["source_id"] == "belgique/statbel_origin_timeline").all()
    sample = timeline[timeline["year"].isin([2001, 2018, 2019, 2021, 2025])]
    assert validate.validate(sample, validate.load_region_catalog()) == []
    lau = d[d["level"] == "LAU"].groupby("year")["region_id"].nunique()
    assert lau[2019] == lau[2024] == 581 and lau[2025] == 551 and lau[2001] < 581
    # citizenship (origin groups) at every level and year; country_of_birth not where Eurostat has countries
    lv = d.groupby(["variable", "year"])["level"].agg(set)
    assert all(lv[("citizenship", y)] == {"NUTS0", "NUTS2", "LAU"} for y in range(2001, 2026))
    assert lv[("country_of_birth", 2005)] == {"NUTS0", "NUTS2", "LAU"}
    assert lv[("country_of_birth", 2015)] == {"NUTS2", "LAU"}
    assert lv[("country_of_birth", 2021)] == {"LAU"}


def test_no_clash_with_eurostat(result):
    """No (region, variable, year) with data both here and in a processed Eurostat country-of-birth file."""
    current, timeline, _ = result
    ours = pd.concat([data(current), data(timeline)])[["region_id", "variable", "year"]].drop_duplicates()
    for name in ("europa_eurostat_cens_21cob_r3.parquet", "europa_eurostat_migr_pop3ctb.csv",
                 "europa_eurostat_migr_pop_timeline.parquet"):
        path = schema.PROCESSED_DIR / name
        if not path.is_file():
            continue
        e = pd.read_parquet(path) if name.endswith(".parquet") else pd.read_csv(path, dtype={"region_id": str})
        e = e[e["region_id"].astype(str).str.startswith("BE") & (e["category"] != schema.NO_DATA_CATEGORY)
              & e["variable"].isin(["country_of_birth", "citizenship"])]
        e = e[["region_id", "variable", "year"]].drop_duplicates().astype({"year": int})
        clash = ours.astype({"year": int}).merge(e)
        assert clash.empty, (name, clash.head())
