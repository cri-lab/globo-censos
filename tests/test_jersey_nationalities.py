"""Jersey, Statistics Jersey adult population by nationality (transform_statsjersey_nationalities.py)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import transform_statsjersey_nationalities as t  # noqa: E402


def frame():
    return t.build()


def test_years_and_partition():
    df = frame()
    assert sorted(df["year"].unique()) == list(range(2016, 2026))
    for _, g in df.groupby("year"):
        assert abs(g["share"].sum() - 1) < 1e-9
        assert (g["value"] >= 0).all()
        assert g["category"].is_unique


def test_2025_figures_as_published():
    # Table 6, end of 2025: Jersey or British 68,440; European 15,237; Non-European 5,593.
    g = frame().query("year == 2025").set_index("category")["value"]
    assert g[t.NATIVE] == 68440
    assert g.sum() == 68440 + 15237 + 5593
    assert g["Portuguese or Madeiran"] == 8035 and g["Filipino"] == 1036
    eu_listed = ["Portuguese or Madeiran", "Polish", "Irish", "Romanian", "French", "Italian", "Latvian",
                 "Spanish", "German", "Hungarian"]
    assert g[eu_listed].sum() + g[t.RESIDUAL_EU] == 15237


def test_suppressed_cell_goes_to_residual():
    # Nigerian, end of 2016: count below 10, blank in the workbook.
    g = frame().query("year == 2016")
    assert "Nigerian" not in set(g["category"])
    assert len(g) == 22


def test_no_group_totals_as_categories():
    cats = set(frame()["category"])
    assert not cats & {"European", "Non-European"}
    assert {t.RESIDUAL_EU, t.RESIDUAL_NON_EU} <= cats
