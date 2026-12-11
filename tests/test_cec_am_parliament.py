"""Armenia National Assembly election 2026 (Central Electoral Commission; Q164)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_cec_am_parliament as am  # noqa: E402

CC = "«ՔԱՂԱՔԱՑԻԱԿԱՆ ՊԱՅՄԱՆԱԳԻՐ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ"


@pytest.mark.skipif(not (am.RAW / "resultsByMarzes.pdf").is_file(), reason="run download_cec_am_parliament.py")
def test_armenia_2026():
    df, labels, fams = am.build()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "marz": 11}
    nat = d[d["region_id"] == "AM"].set_index("category")
    assert nat.loc[CC, "value"] == 726_819                         # CEC table by marz, total row
    yerevan = d[d["region_id"] == "AM01"].set_index("category")
    assert yerevan.loc[CC, "value"] == 203_411
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9
    assert labels[CC] == "Civil Contract"
