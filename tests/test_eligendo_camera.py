"""Italian Chamber of Deputies election 2022 (Ministero dell'Interno, Eligendo; Q164)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_eligendo_camera as it  # noqa: E402
import validate  # noqa: E402


@pytest.mark.skipif(not (it.RAW / "camera-20220925.zip").is_file(), reason="run download_eligendo_camera.py")
def test_italy_chamber_2022():
    df, labels, fams = it.build()
    assert validate.validate(df.assign(layer="politics", variable="national_election", source_id=it.SOURCE_ID),
                             validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    # Country and comuni only: the provinces are EU-NED's (one source per region, level and year)
    assert set(d["level"]) == {"NUTS0", "LAU"}
    nat = d[d["region_id"] == "IT"].set_index("category")["value"]
    assert nat["FRATELLI D'ITALIA CON GIORGIA MELONI"] == 7_098_555   # territory "Italia", list votes
    # Comuni merged after the election (SITUAS "ES") and Calliano, renamed six weeks before it
    for rid in ("IT_018026", "IT_005122", "IT_012144", "IT_005014"):
        assert rid in set(d["region_id"])
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9
    assert fams[it.COUNTRY]["LEGA PER SALVINI PREMIER"] != "Unaligned"     # same family as EU-NED's NUTS 3 figures
    assert set(labels) == set(d["category"])
