"""The map is published in English: no category or region name it shows may be in a non-Latin script.

Categories keep the published name in the data (rule 3); the web shows `en` from config/categories.yaml when the
status is "ok". Regions show `name_en` when it is set, else `name` (data/boundaries/*.regions.csv).
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
NON_LATIN = re.compile(r"[Ͱ-ϿЀ-ԯ԰-֏Ⴀ-ჿ]")  # Greek, Cyrillic, Armenian, Georgian

# Regions that are not drawn (zero population, absent from Eurostat's LAU-NUTS table) and have no published Latin name.
NOT_DRAWN = {"CY_3231", "CY_3342"}


def test_categories_shown_in_latin_script():
    cfg = yaml.safe_load((ROOT / "config" / "categories.yaml").read_text(encoding="utf-8"))
    bad = []
    for source, variables in cfg.items():
        for variable, entries in (variables or {}).items():
            for e in entries or []:
                shown = e.get("en") if e.get("status") == "ok" and e.get("en") else e["original"]
                if NON_LATIN.search(str(shown)):
                    bad.append((source, variable, e["original"]))
    assert not bad, bad[:20]


def test_region_names_shown_in_latin_script():
    bad = []
    for path in sorted((ROOT / "data" / "boundaries").glob("*.regions.csv")):
        with path.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                shown = (r.get("name_en") or "").strip() or r.get("name") or ""
                if NON_LATIN.search(shown) and r["region_id"] not in NOT_DRAWN:
                    bad.append((path.name, r["region_id"], shown))
    assert not bad, bad[:20]
