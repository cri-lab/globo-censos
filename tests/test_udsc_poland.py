"""Poland, UdSC valid residence permits by citizenship (pipeline/transform_udsc_poland.py), on the processed file."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import schema  # noqa: E402

OUT = schema.PROCESSED_DIR / "polska_udsc_statuses.csv"
pytestmark = pytest.mark.skipif(not OUT.exists(), reason="run pipeline/transform_udsc_poland.py first")


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return schema.coerce(schema.read_table(OUT))


def test_regions(df):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert set(d["variable"]) == {"residence_permit_citizenship_country"}
    regions = set(d["region_id"])
    assert "PL" in regions and len(regions) == 17
    # Mazowieckie is two NUTS 2 regions: never split, so no data there
    assert not {"PL91", "PL92"} & regions
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    assert {"PL91", "PL92"} <= set(nd["region_id"])


def test_national_total_includes_every_authority(df):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    national = d[d["region_id"] == "PL"]["value"].sum()
    regional = d[d["level"] == "NUTS2"]["value"].sum()
    assert national > regional   # + Mazowieckie and the Head of the Office


def test_ukraine_largest(df):
    d = df[(df["region_id"] == "PL") & (df["category"] != schema.NO_DATA_CATEGORY)].set_index("category")["share"]
    assert d.idxmax() == "Ukraina" and abs(d.sum() - 1) < 1e-9
