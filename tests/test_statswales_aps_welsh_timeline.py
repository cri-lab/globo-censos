"""Wales, Annual Population Survey, years ending 31 December 2001-2025: ability to speak Welsh (timeline)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statswales_aps_welsh as aps  # noqa: E402
import transform_statswales_aps_welsh_timeline as tl  # noqa: E402
import validate  # noqa: E402


@pytest.mark.skipif(not aps.RAW.is_file(), reason="run download_statswales_aps_welsh.py")
def test_wales_aps_welsh_timeline():
    df = tl.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    assert set(df["source_id"]) == {"uk/statswales_aps_welsh_timeline"}
    assert set(df["year"]) == set(range(2001, 2026))          # 2026 is the current source, not repeated
    # every year covers the whole geometry of the current source (explicit 'no data' elsewhere)
    current = aps.transform()
    keys = set(map(tuple, current[["boundary_version", "level", "region_id"]].drop_duplicates().values))
    for _, g in df.groupby("year"):
        assert set(map(tuple, g[["boundary_version", "level", "region_id"]].drop_duplicates().values)) == keys
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["category"]) == {"Can speak Welsh", "Cannot speak Welsh"}
    assert (d.groupby("year")["region_id"].nunique() == 24).all()   # 22 authorities + Wales (ITL1 and nation)
    assert d.groupby(["year", "boundary_version", "region_id"])["share"].sum().sub(1).abs().max() < 1e-9
    assert (d["value"] % 100 == 0).all()
    # the derived "cannot" share (before 2020) agrees with the published counts within the rounding
    w = d.pivot_table(index=["year", "region_id"], columns="category", values=["value", "share"])
    gap = (w[("value", "Cannot speak Welsh")] / w["value"].sum(axis=1) - w[("share", "Cannot speak Welsh")]).abs()
    assert gap.max() < 0.01
