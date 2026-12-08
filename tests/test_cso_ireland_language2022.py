"""Tests for the CSO Ireland SAPS 2022 language transform (Irish ability, Irish frequency, foreign languages)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_cso_ireland_language2022 as ie  # noqa: E402

needs_raw = pytest.mark.skipif(not all(f.exists() for f in (ie.LEA_FILE, ie.NUTS3_FILE, ie.GLOSSARY)),
                               reason="CSO SAPS files missing")


@needs_raw
def test_labels_as_published():
    lab = ie.labels()
    assert [lab[c] for c in ie.TABLES["irish_ability"][0]] == ["Yes", "No", "Not stated"]
    assert lab["T3_2DIT"] == "Daily only within the education system"
    assert lab["T3_2NOEST"] == "Never speaks Irish" and lab["T3_2NST"] == "Not stated"
    assert [lab[c] for c in ie.TABLES["foreign_language_spoken"][0]] == [
        "Polish", "French", "Spanish", "Other (incl. not stated)"]


@needs_raw
def test_transform_levels_partitions_and_links():
    df = ie.transform()
    assert set(df["layer"]) == {"language"} and set(df["year"]) == {2022}
    assert set(df["source_id"]) == {ie.SOURCE_ID}
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    levels = d.groupby(["variable", "level"])["region_id"].nunique().to_dict()
    for var in ie.TABLES:
        assert {k[1]: v for k, v in levels.items() if k[0] == var} == {"LAU": 166, "NUTS3": 8, "NUTS0": 1}
    assert ((d.groupby(["variable", "region_id"])["share"].sum() - 1).abs() < 1e-9).all()
    st = d[d["region_id"] == "IE"]
    ability = st[st["variable"] == "irish_ability"].set_index("category")["value"]
    freq = st[st["variable"] == "irish_frequency"]["value"].sum()
    assert freq == ability["Yes"]   # Table 2 counts the "Yes" persons of Table 1
    # NUTS2 is not published -> 'no data'
    assert (df[(df["level"] == "NUTS2") & df["region_id"].str.startswith("IE")]["category"]
            == schema.NO_DATA_CATEGORY).all()
