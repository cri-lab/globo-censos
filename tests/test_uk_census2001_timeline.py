"""Tests for the UK 2001 Census timeline transforms (England and Wales via Nomis, Scotland NRS, Northern Ireland NISRA)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_ons_census2001_timeline as ew  # noqa: E402
import transform_nrs_scotland_census2001_timeline as sc  # noqa: E402
import transform_nisra_ni_census2001_timeline as ni  # noqa: E402

needs_ew = pytest.mark.skipif(not ew.have_raw() or not (schema.BOUNDARIES_DIR / "UKLAD2023.regions.csv").exists(),
                              reason="2001 Nomis files or UK boundaries missing")

EW_2001 = 52_041_916  # England and Wales, 2001 Census, all usual residents (KS001)
SCOTLAND_2001 = 5_062_011
NI_2001 = 1_685_267
needs_sc = pytest.mark.skipif(not sc.have_raw(), reason="2001 NRS files missing")
needs_ni = pytest.mark.skipif(not ni.have_raw(), reason="2001 NISRA files missing")


def test_recode_kind():
    assert ew.recode_kind("E07000001", "E07000001", 1) == "same"
    assert ew.recode_kind("E08000020", "E08000037", 1) == "boundary"
    assert ew.recode_kind("E07000002", "E06000055", 1) == "status"
    assert ew.recode_kind("E07000019", "E06000052", 6) == "merge"


@needs_ew
def test_england_and_wales_total():
    assert sum(ew.ks001(ew.RAW / "KS001_TYPE486.csv").values()) == EW_2001
    for table, (_, _, dim) in ew.TABLES.items():
        reg = ew.read_table(table, "TYPE480", dim)
        assert sum(v[0] for v in reg.values()) == EW_2001, table


@needs_ew
def test_transform_coverage(tmp_path):
    df, labels = ew.transform()
    lad = df[df["level"] == ew.LAD_LEVEL]
    for variable, g in lad.groupby("variable"):
        with_data = set(g.loc[g["category"] != schema.NO_DATA_CATEGORY, "region_id"])
        assert len(with_data) == 312, variable
        # boundary changes since 2001 -> 'no data'; status change (Bedford) and mergers (Cornwall, North Yorkshire) kept
        assert not with_data & {"E08000037", "E06000057", "E07000240", "E07000241", "E07000242", "E07000243"}
        assert {"E06000055", "E06000053", "E06000052", "E06000065", "E06000058", "E06000066"} <= with_data
        assert not any(r.startswith(("S", "N")) for r in with_data)
    shares = df.dropna(subset=["share"]).groupby(["region_id", "variable"])["share"].sum()
    assert ((shares - 1).abs() < 1e-9).all()
    assert set(labels) == {"ethnicity", "religion", "country_of_birth"}


@needs_sc
def test_scotland():
    df, _ = sc.transform()
    itl = df[(df["region_id"] == sc.SCOTLAND_ITL1) & (df["category"] != schema.NO_DATA_CATEGORY)]
    for variable, g in itl.groupby("variable"):
        assert g["value"].sum() == SCOTLAND_2001, variable
    lad = df[(df["level"] == sc.LAD_LEVEL) & (df["category"] != schema.NO_DATA_CATEGORY)]
    kept = set(lad["region_id"])
    assert len(kept) == 18 and all(int(c[3:]) <= 32 for c in kept)
    assert "S12000049" not in kept and "S12000033" not in kept   # Glasgow City, Aberdeen City: later codes


@needs_ni
def test_northern_ireland():
    df, _ = ni.transform()
    itl = df[(df["region_id"] == ni.NI_ITL1) & (df["category"] != schema.NO_DATA_CATEGORY)]
    for variable, g in itl.groupby("variable"):
        assert g["value"].sum() == NI_2001, variable
    lad = df[(df["level"] == ni.LAD_LEVEL) & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert set(lad["region_id"]) == {f"N090000{i:02d}" for i in range(1, 12)}


import transform_nisra_ni_census1991_timeline as ni91  # noqa: E402


@pytest.mark.skipif(not (ni91.RAW / ni91.RELIGION).is_file(), reason="run download_nisra_ni_census1991_timeline.py")
def test_nisra_census1991_northern_ireland():
    df, labels = ni91.transform()
    d = df[df["category"] != "no data"]
    assert set(d["region_id"]) == {"TLN", "N92000002"} and set(d["year"]) == {1991}
    for var, n in (("religion", 7), ("country_of_birth", 6)):
        g = d[(d["variable"] == var) & (d["region_id"] == "N92000002")]
        assert len(g) == n and g["value"].sum() == 1577836          # residents, census day 21 April 1991
        assert abs(g["share"].sum() - 1) < 1e-9
    rel = d[(d["variable"] == "religion") & (d["region_id"] == "TLN")].set_index("category")["value"]
    assert rel["Roman Catholic"] == 605639 and rel["Not Stated"] == 114827
    assert set(labels) == {"religion", "country_of_birth"}
