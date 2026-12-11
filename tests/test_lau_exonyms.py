"""Tests for the English exonyms of LAU municipalities (pipeline/lau_exonyms.py)."""
from __future__ import annotations

import sys
from pathlib import Path

from shapely.geometry import Point, box, mapping

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import lau_exonyms as lx  # noqa: E402


def feature(rid: str, name: str, cc: str = "XX") -> dict:
    return {"type": "Feature", "geometry": mapping(box(0, 0, 1, 1)),
            "properties": {"region_id": rid, "name": name, "country": cc}}


def item(en: str, natives: set[str], pop: float, x: float = 0.5, y: float = 0.5) -> dict:
    return {"point": Point(x, y), "pop": pop, "en": en, "natives": {lx.fold(n) for n in natives}}


def run(monkeypatch, name: str, items: list[dict]) -> str | None:
    monkeypatch.setattr(lx, "read_items", lambda countries: {"XX": items})
    return lx.exonyms([feature("XX_1", name)]).get("XX_1")


def test_name_keys_cover_generic_parts():
    assert "koln" in lx.name_keys("Köln, Stadt")
    assert "bucuresti" in lx.name_keys("Municipiul Bucureşti")
    assert {"bruxelles", "brussel"} <= lx.name_keys("Bruxelles / Brussel")


def test_exonym_of_a_big_city(monkeypatch):
    assert run(monkeypatch, "Köln, Stadt", [item("Cologne", {"Köln"}, 1_000_000)]) == "Cologne"
    assert run(monkeypatch, "Roma", [item("Rome", {"Roma"}, 2_700_000)]) == "Rome"


def test_unlike_label_of_a_small_place_is_not_used(monkeypatch):
    assert run(monkeypatch, "Jerez de los Caballeros", [item("Sierra Suroeste", {"Jerez de los Caballeros"}, 30_000)]) is None


def test_area_labels_and_points_outside_are_ignored(monkeypatch):
    assert run(monkeypatch, "Бургас", [item("Burgas Province", {"Бургас"}, 400_000)]) is None
    assert run(monkeypatch, "Roma", [item("Rome", {"Roma"}, 2_700_000, x=5, y=5)]) is None


def test_qualifiers_kept_and_suffixes_dropped(monkeypatch):
    assert run(monkeypatch, "Halle (Westf.), Stadt", [item("Halle", {"Halle (Westf.)"}, 22_000)]) == "Halle (Westf.)"
    assert run(monkeypatch, "Milano", [item("Milan", {"Milano"}, 1_300_000)]) == "Milan"
    assert run(monkeypatch, "Herlev", [item("Herlev Municipality", {"Herlev"}, 29_000)]) is None


def test_most_populous_item_wins(monkeypatch):
    items = [item("Oviedo", {"Oviedo"}, 224_000), item("Uviéu", {"Oviedo"}, 205_000)]
    assert run(monkeypatch, "Oviedo", items) is None  # the city's own label is the official name


def test_bilingual_names_keep_both_unless_distinct(monkeypatch):
    assert run(monkeypatch, "Donostia / San Sebastián", [item("San Sebastián", {"Donostia"}, 188_000)]) is None
    assert run(monkeypatch, "Bruxelles / Brussel", [item("Brussels", {"Bruxelles"}, 190_000)]) == "Brussels"
