"""Universal category names (pipeline/build_category_groups.py, config/category_groups.yaml)."""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
from build_category_groups import GROUPS_CONFIG, Canon, fold  # noqa: E402
from country_names import load_country_names  # noqa: E402


def canon() -> Canon:
    return Canon(yaml.safe_load(GROUPS_CONFIG.read_text(encoding="utf-8")), load_country_names())


def test_country_spellings_and_wrappers_take_one_name():
    c = canon()
    assert c.country("Born in Mexico") == "Mexico"
    assert c.country("Citizens of the Czech Republic") == "Czechia"
    assert c.country("Korea, Republic of") == "South Korea"
    assert c.country("Russian Federation (the)") == "Russia"
    assert c.country("UK (1)") == "United Kingdom"


def test_demonyms_only_for_nationality():
    c = canon()
    assert c.country("Mexican", demonyms=True) == "Mexico"
    assert c.country("Mexican") is None
    assert c.country("German citizens") is None


def test_ambiguous_names_stay_as_published():
    c = canon()
    assert c.country("Congo") is None  # the Democratic Republic for Statistics Norway
    assert c.country("Congo-Brazzaville") == "Republic of the Congo"


def test_folding_key_joins_plurals_and_case_but_not_language_families():
    c = canon()
    assert c.key("Russians") == c.key("Russian")
    assert c.key("BUDDHISM") == c.key("Buddhism")
    assert c.key("Roma people") == c.key("Roma")
    assert c.key("Tibetan languages") != c.key("Tibetan")
    assert fold("Côte d’Ivoire") == fold("Cote d Ivoire")
