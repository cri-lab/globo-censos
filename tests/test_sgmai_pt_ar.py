"""Portuguese Assembly of the Republic election 2025 (Ministry of Internal Administration, SGMAI; Q164)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_sgmai_pt_ar as pt  # noqa: E402

AD = "AD - COLIGAÇÃO PSD/CDS"


@pytest.mark.skipif(not (pt.RAW / "results.jsonl").is_file(), reason="run download_sgmai_pt_ar.py")
def test_portugal_2025():
    df, labels, fams = pt.build()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "LAU": 3092}   # every parish
    nat = d[d["region_id"] == "PT"].set_index("category")["value"]
    lau = d[d["level"] == "LAU"].groupby("category")["value"].sum()
    assert lau[AD] < nat[AD]                       # votes abroad count only for the country
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9
    assert fams[pt.COUNTRY][AD] != "Unaligned" and fams[pt.COUNTRY]["CHEGA"] != "Unaligned"   # linked to EU-NED
    assert labels["Partido Socialista"] == "Socialist Party"
