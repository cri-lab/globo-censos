"""Every region drawn with a source that counts only part of the people (config/natives.yaml `foreign_only`) must
carry the region's total population, or the web falls back to shares among those counted (user correction
2026-11-30: Kassel, the Saarland and Canada's census divisions showed shares among foreigners / immigrants).

Checks the built dev files (web/public/dev, from build_dev_geojson.py); skipped when they are not built."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / "web" / "public" / "dev"


def foreign_only_sources() -> set[str]:
    nat = yaml.safe_load((ROOT / "config" / "natives.yaml").read_text(encoding="utf-8"))
    nat = nat.get("sources", nat)
    return {sid for sid, v in nat.items()
            if isinstance(v, dict) and any(isinstance(s, dict) and s.get("foreign_only") for s in v.values())}


@pytest.mark.skipif(not DEV.is_dir(), reason="dev files not built")
def test_foreign_only_regions_have_a_population():
    fo = foreign_only_sources()
    assert fo
    missing: dict[tuple[str, str], list[str]] = {}
    for gj in sorted(DEV.glob("*.geojson")):
        folder = DEV / gj.stem
        if not folder.is_dir():
            continue
        props = [f["properties"] for f in json.loads(gj.read_text(encoding="utf-8"))["features"]]
        for mf in folder.glob("*.json"):
            if mf.name.endswith(".history.json"):   # older years (timeline Q84): not one row per feature
                continue
            m = json.loads(mf.read_text(encoding="utf-8"))
            v2 = m.get("v") == 2
            for i, row in enumerate(m["rows"]):
                if not row or m["sources"][row[1]] not in fo:
                    continue
                nodata = len(row) == 2 if v2 else bool(row[2])
                # the current population, or a same-date one (historic units carry only older years, Q168)
                if not nodata and "population" not in props[i] and not props[i].get("population_match"):
                    missing.setdefault((gj.stem, mf.stem), []).append(str(props[i].get("name") or props[i].get("region_id")))
    assert not missing, {k: v[:5] for k, v in missing.items()}
