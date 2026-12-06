"""Portugal's concelhos dissolved from the LAU 2024 civil parishes (PTCON2024, QUESTIONS.md Q105.1)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402

GEO = schema.BOUNDARIES_DIR / "PTCON2024.geojson"


@pytest.mark.skipif(not GEO.is_file(), reason="run pipeline/transform_boundaries_portugal_concelhos.py")
def test_every_parish_in_exactly_one_concelho():
    feats = json.loads(GEO.read_text(encoding="utf-8"))["features"]
    assert len(feats) == 308
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str)
    parishes = set(lau.loc[lau["region_id"].str.startswith("PT_"), "region_id"])
    comps = [c for f in feats for c in f["properties"]["components"]]
    assert len(comps) == len(set(comps)) and set(comps) == parishes
    for f in feats:
        p = f["properties"]
        assert p["derived"] and p["boundary_version"] == "PTCON2024" and p["level"] == "municipality"
        assert all(c[:7] == p["region_id"] for c in p["components"])   # PT_<DICO> + 2 parish digits


def test_population_of_every_concelho():
    pop = pd.read_csv(schema.PROCESSED_DIR / "population" / "portugal_ine_0008273.csv", dtype={"region_id": str})
    assert len(pop) == 308 and set(pop["boundary_version"]) == {"PTCON2024"} and pop["population"].gt(0).all()
