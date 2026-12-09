"""Tests for pipeline/build_dev_geojson.py (merging national sources per mode)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import build_dev_geojson as bd  # noqa: E402


def _rows(source, region, cats):
    return [
        {"region_id": region, "level": "NUTS3", "boundary_version": "NUTS2024", "year": 2021,
         "layer": "culture", "variable": "ethnicity", "category": c, "value": v, "share": s,
         "source_id": source}
        for c, v, s in cats
    ]


def test_source_with_data_wins_over_no_data():
    df = pd.DataFrame(
        _rows("a/x", "HR031", [("Hrvati", 90, 0.9), ("Srbi", 10, 0.1)])
        + _rows("b/y", "HR031", [("no data", 0, 1.0)])
        + _rows("a/x", "SI031", [("no data", 0, 1.0)])
        + _rows("b/y", "SI031", [("no data", 0, 1.0)])
    )
    out = bd.merge_sources(df)
    hr = out[out["region_id"] == "HR031"]
    assert set(hr["source_id"]) == {"a/x"} and len(hr) == 2
    si = out[out["region_id"] == "SI031"]
    assert list(si["category"]) == ["no data"]


def test_two_sources_with_data_is_an_error():
    df = pd.DataFrame(_rows("a/x", "HR031", [("A", 1, 1.0)]) + _rows("b/y", "HR031", [("B", 1, 1.0)]))
    with pytest.raises(ValueError):
        bd.merge_sources(df)


def test_two_years_of_a_mode_stay_apart():
    old = pd.DataFrame(_rows("a/x", "HR031", [("A", 1, 1.0)])).assign(year=2011)
    new = pd.DataFrame(_rows("b/y", "HR031", [("B", 1, 1.0)]))
    out = bd.merge_sources(pd.concat([old, new]))
    assert sorted(out["year"]) == [2011, 2021]


def test_every_area_level_has_geometry_files():
    for area, cfg in bd.AREAS.items():
        for level, geoms in cfg["levels"].items():
            for file, _ in geoms:
                assert (bd.BOUNDARIES / file).exists() or file.startswith("LAU2024"), (area, level, file)


def test_mode_versions_one_version_per_mode():
    a = pd.DataFrame(_rows("x/a", "AT111", [("A", 1, 1.0)]))
    b = pd.DataFrame(_rows("x/b", "AT111", [("A", 1, 1.0)])).assign(
        boundary_version="NUTS2021", variable="country_of_birth")
    nd = pd.DataFrame(_rows("x/c", "PT191", [("no data", None, None)])).assign(boundary_version="NUTS2021")
    assert bd.mode_versions(pd.concat([a, b, nd])) == {
        "culture__ethnicity": "NUTS2024", "culture__country_of_birth": "NUTS2021"}
    clash = b.assign(variable="ethnicity")
    with pytest.raises(ValueError):
        bd.mode_versions(pd.concat([a, clash]))


def test_encode_mode_stores_names_and_sources_once():
    a = json.dumps({"year": 2021, "source_id": "s1", "cats": [["X", 0.75, 3.0], ["Y", 0.25, 1]]})
    b = json.dumps({"year": 2021, "source_id": "s1", "cats": [["Y", 1.0, 5]]})
    c = json.dumps({"year": 2011, "source_id": "s2", "nodata": True})
    enc = bd.encode_mode([a, None, b, c])
    assert enc["v"] == 2
    assert enc["names"] == ["X", "Y"]
    assert enc["sources"] == ["s1", "s2"]
    # Shares equal to count / row total are left out (re-derived by the web); integral counts lose their ".0".
    assert enc["rows"] == [[2021, 0, [0, 3, 1, 1]], None, [2021, 0, [1, 5]], [2011, 1]]


def js_decode(enc: dict) -> list:
    """What web/src/devdata.ts decodeMode gives back (Math.round = floor(x + 0.5))."""
    out = []
    for row in enc["rows"]:
        if row is None:
            out.append(None)
        elif len(row) == 2:
            out.append({"year": row[0], "source_id": enc["sources"][row[1]], "nodata": True})
        elif len(row) == 4:
            f = row[2]
            out.append({"year": row[0], "source_id": enc["sources"][row[1]],
                        "cats": [[enc["names"][f[i]], f[i + 1] / 1e6, f[i + 2]] for i in range(0, len(f), 3)]})
        else:
            f = row[2]
            total = 0.0
            for i in range(1, len(f), 2):
                total += f[i]
            out.append({"year": row[0], "source_id": enc["sources"][row[1]],
                        "cats": [[enc["names"][f[i]], bd.math.floor(f[i + 1] / total * 1e6 + 0.5) / 1e6, f[i + 1]]
                                 for i in range(0, len(f), 2)]})
    return out


def test_encode_mode_round_trip_keeps_every_share_to_six_decimals():
    # Published shares that are not count / total (e.g. noise-protected totals) travel explicitly.
    published = {"year": 2025, "source_id": "s", "cats": [["A", 0.6, 59], ["B", 0.4, 40]]}
    derived = {"year": 2024, "source_id": "s", "cats": [["A", 2 / 3, 2], ["B", 1 / 3, 1]]}
    missing = {"year": 2024, "source_id": "s", "cats": [["A", 0.5, None], ["B", 0.5, 4]]}
    enc = bd.encode_mode([json.dumps(p) for p in (published, derived, missing)])
    assert [len(r) for r in enc["rows"]] == [4, 3, 4]
    back = js_decode(enc)
    for p, b in zip((published, derived, missing), back):
        assert [c[0] for c in b["cats"]] == [c[0] for c in p["cats"]]
        assert [c[2] for c in b["cats"]] == [c[2] for c in p["cats"]]
        assert [c[1] for c in b["cats"]] == [round(c[1], 6) for c in p["cats"]]


def test_write_mode_files_moves_breakdowns_out_of_features(tmp_path):
    feats = [{"properties": {"region_id": "A", "culture__x": json.dumps({"year": 1, "source_id": "s", "cats": []})}},
             {"properties": {"region_id": "B"}}]
    (tmp_path / "stale.json").write_text("{}", encoding="utf-8")
    keys = bd.write_mode_files(feats, tmp_path)
    assert keys == ["culture__x"]
    assert all("culture__x" not in f["properties"] for f in feats)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["culture__x.json"]
    rows = json.loads((tmp_path / "culture__x.json").read_text(encoding="utf-8"))["rows"]
    assert rows == [[1, 0, [], 1], None]


def test_older_years_go_to_a_history_file(tmp_path):
    payload = {"year": 2021, "source_id": "s", "cats": [["A", 1.0, 5.0]],
               "history": [{"year": 2011, "source_id": "t", "cats": [["B", 1.0, 3.0]]}]}
    feats = [{"properties": {"region_id": "A"}}, {"properties": {"region_id": "B", "culture__x": json.dumps(payload)}}]
    bd.write_mode_files(feats, tmp_path)
    assert bd.history_keys(tmp_path) == ["culture__x"]
    main = json.loads((tmp_path / "culture__x.json").read_text(encoding="utf-8"))
    hist = json.loads((tmp_path / "culture__x.history.json").read_text(encoding="utf-8"))
    assert main["rows"][1][0] == 2021 and "history" not in json.dumps(main)
    assert hist["features"] == [1] and hist["rows"][0][0] == 2011 and hist["sources"] == ["t"]


def test_bosnia_entities_fill_the_nuts3_level():
    extra, rules = bd.fill_down("europe", "NUTS3")
    assert rules == [("NUTS2", {"BA", "ES53", "ES70"})]
    assert set(extra["region_id"].astype(str)) <= {"BA01", "BA02", "BA03", "ES53", "ES70"}
    assert {"BA01", "BA02", "BA03"} <= set(extra["region_id"].astype(str))
    # Spain's island communities replace their island NUTS 3 units (register published by province only)
    assert bd.replaced_prefixes(rules) == {"ES53", "ES70"}
    assert bd.fill_down("europe", "NUTS2")[0].empty


def test_estonia_nuts3_regions_list_their_counties():
    """Each Estonian NUTS 3 region lists the EHAK 2017 counties inside it, every county exactly once."""
    nuts = json.loads((bd.BOUNDARIES / "NUTS2024.geojson").read_text(encoding="utf-8"))["features"]
    feats = [f for f in nuts if f["properties"].get("level") == "NUTS3" and f["properties"].get("country") == "EE"]
    bd.add_finer_components(feats, "EHAK2017.geojson", "EE")
    comps = [c for f in feats for c in f["properties"].get("components", [])]
    counties = pd.read_csv(bd.BOUNDARIES / "EHAK2017.regions.csv", dtype=str)["region_id"]
    assert sorted(comps) == sorted(counties)
    assert {f["properties"]["region_id"]: f["properties"]["components"] for f in feats}["EE001"] == ["EE_0037"]
