"""Language mode, Western Europe (QUESTIONS.md Q166): ISTAT survey 2024 (Italy) and the UN census table (Malta)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import transform_istat_lingue as it  # noqa: E402
import transform_undyb_language as un  # noqa: E402


@pytest.mark.skipif(not it.XLSX.is_file(), reason="ISTAT workbook missing")
def test_istat_regions_and_shares():
    df = it.build()
    for var in it.TABLES:
        sub = df[(df["variable"] == var) & (df["category"] != "no data")]
        assert sub["region_id"].nunique() == 22  # 21 NUTS 2 + Italy
        assert (sub.groupby("region_id")["share"].sum() - 1).abs().max() < 0.002
    bz = df[(df["region_id"] == "ITH1") & (df["variable"] == "mother_tongue")].set_index("category")
    assert bz.at["Altra lingua", "share"] == pytest.approx(0.699)
    assert bz.at["Altra lingua", "value"] == 351000
    rest = df[df["category"] == it.REMAINDER]
    assert rest["value"].isna().all() and (rest["share"] > 0).all()


@pytest.mark.skipif(not (un.RAW / "MT.html").is_file(), reason="UNdata page missing")
def test_undyb_malta_partition():
    df = un.build()
    mt = df[df["region_id"] == "MT"]
    assert set(mt["year"]) == {2021}
    assert mt["share"].sum() == pytest.approx(1.0)
    assert mt.set_index("category").at["Maltese", "value"] == 352346
    assert (df.loc[df["region_id"] != "MT", "category"] == "no data").all()
