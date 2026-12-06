"""Greenland, place of birth on 1 January 2000 (Statistics Greenland BEXST8G), timeline (Q125, Q128.1 = B)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statgl_greenland2000_timeline as gl  # noqa: E402
import validate  # noqa: E402


@pytest.mark.skipif(not (gl.RAW / "BEXST8G_2000.json").is_file(), reason="run download_statgl_greenland2000_timeline.py")
def test_greenland2000():
    df, country = gl.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    assert set(df["year"]) == {2000} and set(df["source_id"]) == {gl.SOURCE_ID}
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    whole = d[d["region_id"] == gl.base.COUNTRY_ID]
    assert country == 56124 and whole["value"].sum() == 56123        # one person short, accepted (Q128.1)
    assert abs(whole["share"].sum() - 1) < 1e-9
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9


def test_gap_is_bounded():
    import json
    raw = json.loads((gl.RAW / "BEXST8G_2000.json").read_bytes().decode("utf-8-sig")) \
        if (gl.RAW / "BEXST8G_2000.json").is_file() else None
    if raw is None:
        pytest.skip("run download_statgl_greenland2000_timeline.py")
    with pytest.raises(ValueError, match="add up to"):
        gl.base.transform(raw, gl.SOURCE_ID)                             # exact rule still rejects it
