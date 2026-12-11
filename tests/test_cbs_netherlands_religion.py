"""Netherlands, CBS "Religie naar regio, 2021/2025" (Q79 = A): survey percentages, share-only source."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_cbs_netherlands_religion as nl  # noqa: E402
import validate  # noqa: E402


@pytest.mark.skipif(not nl.RAW.is_file(), reason="run download_cbs_netherlands_religion.py")
def test_netherlands_religion():
    df, labels = nl.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d["value"].isna().all()                                    # percentages only
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 12, "NUTS3": 32}
    nld = d[d["region_id"] == "NL"].set_index("category")["share"]
    assert round(nld["Rooms-kaholiek"], 3) == 0.172 and round(nld[nl.NOT_RELIGIOUS], 3) == 0.571
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() <= 0.0016
    # Flevoland is a single COROP region: it carries the province's figure (user decision 2026-12-10, Q168)
    fl = d[d["region_id"].isin(["NL23", "NL230"])].pivot(index="category", columns="region_id", values="share")
    assert (fl["NL23"] == fl["NL230"]).all()
    assert set(labels["religion"]) == set(d["category"])
