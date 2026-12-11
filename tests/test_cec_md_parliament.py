"""Moldova parliamentary election 2025 (Central Electoral Commission; Q164)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_cec_md_parliament as md  # noqa: E402

PAS = "Partidul Politic „Partidul Acțiune și Solidaritate”"


@pytest.mark.skipif(not (md.RAW / "GetElectionResults.json").is_file(), reason="run download_cec_md_parliament.py")
def test_moldova_2025():
    df, labels, fams = md.build()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "raion": 35}
    nat = d[d["region_id"] == "MD"].set_index("category")
    # CEC final result: PAS 792,557 votes, 50.20 % (abroad and Left Bank included)
    assert nat.loc[PAS, "value"] == 792_557
    assert round(nat.loc[PAS, "share"] * 100, 2) == 50.20
    gaps = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert set(gaps["region_id"]) == {"MD-BD", "MD-SN"}           # Left Bank and Bender: national figure only
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9
    assert labels[PAS] == "Party of Action and Solidarity"
    assert fams[md.COUNTRY]["OLESEA STAMATE"] == "Independents"
