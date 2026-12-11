"""Country of birth: Russia, 2020 census (Rosstat Volume 6 Table 1).

Montenegro: the MONSTAT 2023 census publishes no table of the whole population by place/country of birth (only
immigrants by country of birth, national level), so there is nothing to test for it yet.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_rosstat_vpn2020_birthplace as rb  # noqa: E402
from transform_boundaries_russia_subjects import SUBJECTS  # noqa: E402

pytestmark = pytest.mark.skipif(not rb.XLSX.is_file(), reason="Rosstat Volume 6 workbook not downloaded")


def test_national_column_matches_published_totals():
    ws = rb.load()
    _, rows = rb.structure(ws)
    total, items = rb.column_partition(ws, 2, rows, "RU")  # column B «Всего»
    got = dict(items)
    # Published figures for the whole Russian Federation (Volume 6 Table 1, column «Всего»).
    assert total == 147_182_123
    assert got[rb.RUSSIA] == 116_570_773
    assert got[rb.NOT_STATED] == 23_715_403
    assert total - got[rb.RUSSIA] - got[rb.NOT_STATED] == 6_895_947  # «Зарубежные страны»
    assert got["Украина"] == 1_686_769 and got["Казахстан"] == 1_547_167


def test_subjects_partition_their_total():
    df, labels = rb.transform()
    # the European federal subjects plus Russia as one country unit ("RU")
    assert set(df["region_id"]) == set(SUBJECTS) | {"RU"}
    assert set(df["variable"]) == {"country_of_birth"} and set(df["year"]) == {2021}
    sums = df.groupby("region_id")["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    totals = df.groupby("region_id")["value"].sum()
    assert int(totals["RU-MOW"]) == 13_010_112  # Moscow, published «Все население»
    assert int(totals["RU-NEN"]) == 41_434      # Nenets AO
    assert set(df["category"]) <= set(labels["country_of_birth"])
    assert schema.NO_DATA_CATEGORY not in set(df["category"])
