"""Wales, Annual Population Survey July 2025 to June 2026: ability to speak Welsh (people aged 3 or older)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statswales_aps_welsh as aps  # noqa: E402
import validate  # noqa: E402


@pytest.mark.skipif(not aps.RAW.is_file(), reason="run download_statswales_aps_welsh.py")
def test_wales_aps_welsh():
    df = aps.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["category"]) == {"Can speak Welsh", "Cannot speak Welsh"}
    assert set(d["layer"]) == {"language"} and set(d["variable"]) == {"welsh_speaking_ability"}
    lad = d[d["boundary_version"] == "UKLAD2023"]
    assert lad["region_id"].str.startswith("W06").all() and lad["region_id"].nunique() == 22
    assert set(d[d["boundary_version"] == "UKITL2021"]["region_id"]) == {"TLL"}
    assert set(d[d["boundary_version"] == "UKCTRY2023"]["region_id"]) == {"W92000004"}
    assert d.groupby(["boundary_version", "region_id"])["share"].sum().sub(1).abs().max() < 1e-9
    assert set(d["year"]) == {2026} and (d["value"] % 100 == 0).all()   # rounded to 100 by the Welsh Government
    # Gwynedd has the highest share of Welsh speakers of the local authorities in this period
    top = lad[lad["category"] == "Can speak Welsh"].sort_values("share").iloc[-1]
    assert top["region_id"] == "W06000002"
