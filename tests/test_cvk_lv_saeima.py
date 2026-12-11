"""Latvian Saeima election 2026 (Central Election Commission, CVK; Q164)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_cvk_lv_saeima as lv  # noqa: E402

AS = '"APVIENOTAIS SARAKSTS - Latvijas Zaļā partija, Latvijas Reģionu Apvienība, Liepājas partija"'


@pytest.mark.skipif(not (lv.RAW / "index.html").is_file(), reason="run download_cvk_lv_saeima.py")
def test_latvia_2026():
    df, labels, fams = lv.build()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "LAU": 42}   # every municipality
    nat = d[d["region_id"] == "LV"].set_index("category")["value"]
    # National result published by the CVK (abroad included)
    assert nat[AS] == 283_892 and nat["LATVIJA PIRMAJĀ VIETĀ"] == 105_198
    # Madona with the former Varakļāni municipality, on the merged boundary; the two LAU 2024 units have no data
    madona = df[df["region_id"] == "LV_0038001"]
    assert set(madona["boundary_version"]) == {"LVMERGE2025"} and madona["value"].sum() > 0
    gone = df[df["region_id"].isin(["LV_0038000", "LV_0055000"])]
    assert set(gone["category"]) == {schema.NO_DATA_CATEGORY}
    # Stations abroad count only for the country
    lau = d[d["level"] == "LAU"].groupby("category")["value"].sum()
    assert lau[AS] < nat[AS]
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9
    assert fams[lv.COUNTRY]["Jaunā VIENOTĪBA"] != "Unaligned"                         # linked to EU-NED
