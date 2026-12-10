"""Badge points of the data-age marks (pipeline/build_age_units.py)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_age_units as b  # noqa: E402


def square(x: float, y: float, size: float) -> list[list[float]]:
    return [[x, y], [x + size, y], [x + size, y + size], [x, y + size], [x, y]]


def test_badge_goes_inside_the_largest_polygon_not_on_an_island():
    mainland_and_island = {"type": "MultiPolygon", "coordinates": [[square(0, 0, 10)], [square(20, 20, 1)]]}
    x, y = b.badge_point([mainland_and_island])
    assert 4 <= x <= 6 and 4 <= y <= 6


def test_badge_of_several_members_uses_the_largest_one():
    x, y = b.badge_point([{"type": "Polygon", "coordinates": [square(0, 0, 1)]},
                          {"type": "Polygon", "coordinates": [square(10, 10, 4)]}])
    assert 11 <= x <= 13 and 11 <= y <= 13
