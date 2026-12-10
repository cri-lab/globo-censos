"""Language mode, Western Europe (QUESTIONS.md Q166): ISTAT survey 2024 (Italy) and the UN census table (Malta);
Latvia: CSP Adult Education Survey 2022 (Q150)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

import transform_istat_lingue as it  # noqa: E402
import transform_undyb_language as un  # noqa: E402
import transform_csp_latvia_pia77 as lv  # noqa: E402
import transform_astat_sgz2024 as bz  # noqa: E402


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


@pytest.mark.skipif(not (lv.RAW / "PIA77.en.json").is_file(), reason="CSP PIA77 extract missing")
def test_latvia_pia77_at_home():
    df, labels = lv.transform()
    data = df[df["category"] != "no data"]
    assert set(data["region_id"]) == {"LV", "LV00", "LV005", "LV009"}
    assert set(data["variable"]) == {"language_at_home"}
    assert "..Latgalian" not in set(data["category"])  # sub-item of Latvian, never counted twice
    assert data["value"].isna().all()
    assert (data.groupby("region_id")["share"].sum() - 1).abs().max() <= 0.003
    lat = data[data["region_id"] == "LV"].set_index("category")["share"]
    assert lat["Latvian"] == pytest.approx(0.632) and lat["Russian"] == pytest.approx(0.346)


@pytest.mark.skipif(not bz.TXT.is_file(), reason="ASTAT report text missing")
def test_south_tyrol_language_groups():
    cur, old = bz.build()
    for df, year in ((cur, 2024), (old, 2011)):
        data = df[df["category"] != "no data"]
        assert set(data["year"]) == {year}
        assert data[data["level"] == "LAU"]["region_id"].nunique() == 116
        assert (data.groupby("region_id")["share"].sum() - 1).abs().max() < 0.0003
    prov = cur[cur["region_id"] == "ITH10"].set_index("category")
    assert prov["value"].sum() == 450373 and prov.at["Deutsch", "value"] == 309000
    bolzano = cur[cur["region_id"] == "IT_021008"].set_index("category")["share"]
    assert bolzano["Italienisch"] == pytest.approx(0.7471)
    assert cur.loc[cur["level"] == "LAU", "value"].isna().all()
