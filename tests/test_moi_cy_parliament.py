"""Cypriot parliamentary election 2026 (Ministry of Interior; Q164)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_moi_cy_parliament as cy  # noqa: E402


@pytest.mark.skipif(not (cy.RAW / "areas.jsonl").is_file(), reason="run download_moi_cy_parliament.py")
def test_cyprus_2026():
    df, labels, fams = cy.build()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    nat = d[d["region_id"] == "CY"].set_index("category")["value"]
    # National result published by the Ministry (abroad included)
    assert nat["ΔΗΜΟΚΡΑΤΙΚΟΣ ΣΥΝΑΓΕΡΜΟΣ"] == 101_013 and nat["ΑΚΕΛ - ΑΡΙΣΤΕΡΑ - ΚΟΙΝΩΝΙΚΗ ΣΥΜΜΑΧΙΑ"] == 88_777
    lau = d[d["level"] == "LAU"]
    assert lau["region_id"].nunique() > 300 and "CY_6122" in set(lau["region_id"])   # Stroumpi, recoded
    # Stations abroad count only for the country
    assert lau.groupby("category")["value"].sum()["ΔΗΜΟΚΡΑΤΙΚΟΣ ΣΥΝΑΓΕΡΜΟΣ"] < nat["ΔΗΜΟΚΡΑΤΙΚΟΣ ΣΥΝΑΓΕΡΜΟΣ"]
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9
    assert not [v for v in labels.values() if re.search("[Ͱ-Ͽ]", v)]                  # English names only
    assert fams[cy.COUNTRY]["ΔΗΜΟΚΡΑΤΙΚΟΣ ΣΥΝΑΓΕΡΜΟΣ"] == "Conservative"              # linked to EU-NED
