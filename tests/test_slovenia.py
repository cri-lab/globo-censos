"""Tests for the Slovenian Census 2002 transform (SURS regional tables -> NUTS2024 NUTS3)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_surs_slovenia as si  # noqa: E402

needs_raw = pytest.mark.skipif(not (si.RAW / "0558601S.json").exists(), reason="raw SURS files missing")


def test_cell_reads_value_and_status():
    d = {"id": ["A", "B"], "size": [2, 2],
         "dimension": {"A": {"category": {"index": {"x": 0, "y": 1}}},
                       "B": {"category": {"index": {"p": 0, "q": 1}}}},
         "value": [1, 2, None, 4], "status": {"2": "z"}}
    assert si.cell(d, {"A": "y", "B": "q"}) == (4, None)
    assert si.cell(d, {"A": "y", "B": "p"}) == (None, "z")
    assert si.cell(d, {"A": "x"}) == (1, None)  # missing dimension -> first category


@needs_raw
def test_region_map_exact_regions():
    mapping, exact, historic = si.region_map()
    assert len(mapping) == 12 and len(set(mapping.values())) == 12
    exact_ids = {mapping[c] for c in exact}
    # Regions changed in 2015 (Litija, Šmartno pri Litiji -> Zasavska; Radeče -> Posavska) are not exact.
    assert not exact_ids & {"SI034", "SI035", "SI036", "SI041"}
    assert len(exact_ids) == 8
    # the other four go on their historic units (statistical regions before 2015)
    assert {mapping[c] for c in historic} == {"SI034", "SI035", "SI036", "SI041"}
    assert set(historic.values()) == {"SI-HIST-SI014", "SI-HIST-SI015", "SI-HIST-SI016", "SI-HIST-SI021"}


@needs_raw
def test_transform_partitions_and_modes():
    df, labels, report = si.transform()
    data = df[(df["category"] != schema.NO_DATA_CATEGORY) & (df["level"] != "LAU")]
    sums = data.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    # Religion and languages only in exact regions or historic units; ethnicity may use every 2002 region.
    exact = set(report["exact_regions"]) | {"SI", "SI-HIST-SI014", "SI-HIST-SI015", "SI-HIST-SI016", "SI-HIST-SI021"}
    for var in ("religion", "mother_tongue", "language_at_home"):
        assert set(data.loc[data["variable"] == var, "region_id"]) <= exact
    assert "SI041" in set(data.loc[data["variable"] == "ethnicity", "region_id"])
    assert labels["religion"]["Katoliška"] == "Catholic"
    assert "Didi not want to reply" not in labels["religion"].values()


@needs_raw
def test_muni_map_unchanged_municipalities():
    mapping, unchanged, names = si.muni_map()
    assert len(mapping) == 192 and len(set(mapping.values())) == 192
    by_name = {n: c for c, n in names.items()}
    changed = {names[c] for c in mapping if c not in unchanged}
    # Later splits (Ankaran <- Koper, Mirna <- Trebnje) never get data.
    assert {"Koper/Capodistria", "Trebnje"} <= changed
    # 2006 boundary changes (hand list, used only as a check). Ribnica na Pohorju and Šentjur pri Celju are
    # in the 2006 list but keep the same 2002 population in SURS's 2007 recalculation, so the rule keeps them.
    changed_2006 = {"Bled", "Divača", "Gorišnica", "Gornja Radgona", "Hajdina", "Hrpelje - Kozina", "Kranj",
                    "Krško", "Lenart", "Litija", "Mozirje", "Nova Gorica", "Novo mesto", "Ormož", "Prebold",
                    "Slovenska Bistrica", "Trbovlje", "Trebnje", "Videm", "Vrhnika", "Šenčur", "Škofja Loka",
                    "Železniki"}
    assert changed == changed_2006 | {"Koper/Capodistria"}
    assert by_name["Ljubljana"] in unchanged and mapping[by_name["Ljubljana"]] == "061"
    assert mapping[by_name["Šentjur pri Celju"]] == "120"


@needs_raw
def test_transform_lau_rows():
    df, labels, report = si.transform()
    lau = df[(df["level"] == "LAU") & df["region_id"].str.startswith("SI_")]
    data = lau[lau["category"] != schema.NO_DATA_CATEGORY]
    for var in ("ethnicity", "religion", "mother_tongue"):
        assert data.loc[data["variable"] == var, "region_id"].nunique() == 168
    assert "language_at_home" not in set(df.loc[df["level"] == "LAU", "variable"])
    sums = data.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    for rid in ("SI_050", "SI_213", "SI_130", "SI_212"):  # Koper, Ankaran, Trebnje, Mirna
        assert set(lau.loc[lau["region_id"] == rid, "category"]) == {schema.NO_DATA_CATEGORY}
    # Ljubljana (2002 code 079 in the municipal tables) against the raw table.
    raw = si.load("05W1006S")
    lj = data[(data["region_id"] == "SI_061") & (data["variable"] == "religion")].set_index("category")["value"]
    assert lj["Katoliška"] == si.cell(raw, {"OBČINA": "079", "VEROIZPOVED": "03"})[0]
    assert lj.sum() == si.cell(raw, {"OBČINA": "079", "VEROIZPOVED": "01"})[0]
    assert labels["religion"]["druge veroizpovedi"] == "Other religion"
