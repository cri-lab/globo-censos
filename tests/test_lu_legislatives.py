"""Luxembourg Chamber of Deputies election 2023 (elections.public.lu; Q164)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_lu_legislatives as lu  # noqa: E402


@pytest.mark.skipif(not (lu.RAW / "leg2023.xml").is_file(), reason="run download_lu_legislatives.py")
def test_luxembourg_2023():
    df, labels, fams = lu.build()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "LAU": 100}   # every commune
    nat = d[d["region_id"] == "LU"].set_index("category")
    # Published national share of the CSV (unweighted): 29.21 %
    assert nat.loc["Chrëschtlech-Sozial Vollekspartei", "value"] == 1_099_427
    assert round(nat.loc["Chrëschtlech-Sozial Vollekspartei", "share"] * 100, 2) == 29.21
    assert "LU_0706" in set(d["region_id"])                                            # Redange/Attert
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9
    assert fams[lu.COUNTRY]["déi gréng"] == "Green/Ecologist"                          # linked to EU-NED
