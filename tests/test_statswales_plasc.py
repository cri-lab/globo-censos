"""Wales, Welsh Government PLASC January 2026: pupils by ethnic background (Q83, Q86 = A)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_statswales_plasc as wa  # noqa: E402
import validate  # noqa: E402


@pytest.mark.skipif(not wa.RAW.is_file(), reason="run download_statswales_plasc.py")
def test_wales_plasc():
    df = wa.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    lad = d[d["boundary_version"] == "UKLAD2023"]
    assert lad["region_id"].str.startswith("W06").all() and lad["region_id"].nunique() == 22
    assert set(d[d["boundary_version"] == "UKITL2021"]["region_id"]) == {"TLL"}
    assert d.groupby(["boundary_version", "region_id"])["share"].sum().sub(1).abs().max() < 1e-9
    wales = d[(d["region_id"] == "TLL")].set_index("category")["value"]
    assert len(wales) == 20 and wales["White British"] == 329790      # no confidential cell at the Wales level
    assert set(d["year"]) == {2026} and (d["value"] % 5 == 0).all()    # rounded to 5 by the Welsh Government
