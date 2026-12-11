"""Andorra population by parish, nationality and place of birth (Departament d'Estadística) and the parish geometry
(geoBoundaries AND ADM1)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_andorra_parishes as tb  # noqa: E402
import transform_estadistica_andorra as ta  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "andorra_estadistica_register.csv"
CATALOG = schema.BOUNDARIES_DIR / "ADPAR2007.regions.csv"


def _dataset(labels: list[str], values: list[float]) -> dict:
    codes = [f"S{i:02d}" for i in range(len(labels))]
    return {"label": "POBLACIÓ PER NACIONALITAT I PARRÒQUIA",
            "id": ["SCODIEXTENDED", "DOBJECTID", "TIME_PERIOD"], "size": [len(codes), 1, 2],
            "dimension": {"SCODIEXTENDED": {"category": {"index": codes, "label": dict(zip(codes, labels))}},
                          "DOBJECTID": {"category": {"index": ["x"], "label": {"x": "x"}}},
                          "TIME_PERIOD": {"category": {"index": ["2024", "2025"], "label": {}}}},
            "value": values}


def test_series_and_value():
    ds = _dataset(["POBLACIÓ PER NACIONALITAT I PARRÒQUIA. ANDORRANS. CANILLO",
                   "POBLACIÓ PER NACIONALITAT I PARRÒQUIA. ALTRES NACIONALITATS. SANT JULIÀ DE LÒRIA"],
                  [1, 2, 3, 4])
    assert ta.series(ds) == [("S00", ["ANDORRANS", "CANILLO"]), ("S01", ["ALTRES NACIONALITATS", "SANT JULIÀ DE LÒRIA"])]
    assert ta.value(ds, "S00", "2025") == 2 and ta.value(ds, "S01", "2024") == 3


def test_fold_and_case():
    assert tb.fold("SANT JULIÀ DE LÒRIA") == tb.fold("Sant Julia de Loria")
    assert ta.sentence_case("OTHER NATIONALITIES") == "Other nationalities"
    assert len(tb.PARISH_NAMES) == 7


@pytest.mark.skipif(not PROCESSED.is_file(), reason="run pipeline/transform_estadistica_andorra.py")
def test_processed():
    df = schema.coerce(schema.read_table(PROCESSED))
    cat = pd.read_csv(CATALOG, dtype=str)
    # the seven parishes plus Andorra as one country unit (NUTS 0 "AD")
    assert set(df["region_id"]) == set(cat["region_id"]) | {"AD"}
    assert set(zip(df["layer"], df["variable"])) == {("culture", "citizenship_country"), ("culture", "country_of_birth")}
    assert {"ANDORRANS", "ANDORRA"} <= set(df["category"]) and "TOTAL" not in set(df["category"])
    shares = df.groupby(["region_id", "variable"])["share"].sum()
    assert ((shares - 1).abs() < 1e-9).all()
    # both tables describe the same parish populations
    pops = df.groupby(["region_id", "variable"])["value"].sum().unstack()
    assert (pops["citizenship_country"] == pops["country_of_birth"]).all()
