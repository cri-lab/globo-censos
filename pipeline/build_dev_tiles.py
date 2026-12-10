r"""Development GeoJSON -> vector tiles (PMTiles) + region properties, for a fast map (R6 performance).

Reads   web/public/dev/<file>.geojson   (pipeline/build_dev_geojson.py)
Writes  web/public/dev/<file>.search.json  place-search index (build_search_index.py)
        web/public/dev/age_units.json     country outlines and badge points of the data-age marks, rebuilt when a
                                          country-level file is (build_age_units.py)
        web/public/dev/<file>.pmtiles     geometry only; feature id = index of the feature in the GeoJSON
        web/public/dev/<file>.props.json  everything else, without geometry: version info, mode list and the
                                          properties of every feature (columnar), same index as the tile ids

The web draws the geometry from the tiles (only the tiles in view are fetched, already simplified per zoom by
tippecanoe) and paints each feature through MapLibre feature-state, so a mode switch never re-sends or re-tiles
geometry. The breakdowns stay in web/public/dev/<file>/<mode>.json as before.

Tiles: tippecanoe in the local Docker image (CLAUDE.md). --detect-shared-borders simplifies every border shared by
two regions once, so no gaps open between neighbours; no feature is dropped to fit a tile size (a choropleth needs
every region), only sub-pixel polygons are merged by tippecanoe's tiny-polygon reduction at low zoom.

Usage:
  .venv\Scripts\python.exe pipeline/build_dev_tiles.py [file stem ...]   (default: every level GeoJSON)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_age_units  # noqa: E402
import build_search_index  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "web" / "public" / "dev"
SKIP = {"world_admin0", "world_lakes", "world_borders", "us_states"}
MAX_ZOOM = 10
TIPPECANOE_OPTIONS = ["-Z0", f"-z{MAX_ZOOM}", "--force", "--detect-shared-borders", "--no-tile-size-limit",
                      "--no-feature-limit", "--simplification=2", "--low-detail=10", "-l", "regions"]


def columnar(props: list[dict]) -> dict:
    """{"columns": [...], "rows": [[...], ...]}: one list per feature, None where a property is absent."""
    cols: list[str] = []
    for p in props:
        for k in p:
            if k not in cols:
                cols.append(k)
    return {"columns": cols, "rows": [[p.get(c) for c in cols] for p in props]}


# Below this share of filled cells a column is stored sparse; a string column with at most this share of distinct
# values is stored as a dictionary.
SPARSE_SHARE = 0.1
DICT_SHARE = 0.5
DICT_MAX_INTS = 100


def encode_column(cells: list) -> dict:
    """One property column in its most compact form (decoded by web/src/devdata.ts, decodeColumn):
      {"k": "const", "value": x}                      every cell the same
      {"k": "sparse", "idx": [...], "of": column}     few cells filled (the others absent)
      {"k": "tuple", "fields": [column, ...]}         fixed-length lists (e.g. population [value, year, source]),
                                                      one column per position; absent cells absent in every field
      {"k": "dict", "values": [...], "codes": [...]}  repeated strings or a few distinct integers (code null = absent)
      {"k": "plain", "values": [...]}
    """
    n = len(cells)
    filled = [i for i, c in enumerate(cells) if c is not None]
    if n and len(filled) == n and all(json.dumps(c) == json.dumps(cells[0]) for c in cells):
        return {"k": "const", "value": cells[0]}
    if n >= 20 and len(filled) < SPARSE_SHARE * n:
        return {"k": "sparse", "idx": filled, "of": encode_column([cells[i] for i in filled])}
    values = [cells[i] for i in filled]
    if values and all(isinstance(v, list) for v in values) and len({len(v) for v in values}) == 1 and values[0]:
        width = len(values[0])
        return {"k": "tuple", "fields": [encode_column([None if c is None else c[j] for c in cells])
                                         for j in range(width)]}
    strings = values and all(isinstance(v, str) for v in values) and len(set(values)) <= DICT_SHARE * len(values)
    # Integers with few distinct values (reference years) as well.
    ints = (values and all(type(v) is int for v in values)
            and len(set(values)) <= min(DICT_MAX_INTS, DICT_SHARE * len(values)))
    if strings or ints:
        index: dict = {}
        codes = [None if c is None else index.setdefault(c, len(index)) for c in cells]
        return {"k": "dict", "values": list(index), "codes": codes}
    return {"k": "plain", "values": cells}


def encode_props(props: list[dict]) -> dict:
    """Region properties, format v2 (2026-11-28): {"v": 2, "columns": {name: encoded column}} (see encode_column);
    the property order of the first appearance is kept. A tuple field with nothing absent never makes a cell absent."""
    table = columnar(props)
    return {"v": 2, "columns": {c: encode_column([row[i] for row in table["rows"]])
                                for i, c in enumerate(table["columns"])}}


def write_props(gj: dict, out: Path) -> None:
    meta = {k: v for k, v in gj.items() if k not in ("type", "features")}
    meta["count"] = len(gj["features"])
    meta["properties"] = encode_props([f.get("properties") or {} for f in gj["features"]])
    out.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def run_tippecanoe(gj: dict, out: Path) -> None:
    """GeoJSON in through stdin, PMTiles out through stdout: the container works on its own disk (a bind mount
    of a Windows folder makes tippecanoe's many small writes very slow)."""
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        raise RuntimeError("Docker is not running (docker info fails); start Docker Desktop")
    feats = [{"type": "Feature", "id": i, "geometry": f["geometry"], "properties": {}}
             for i, f in enumerate(gj["features"])]
    data = json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")).encode()
    script = ("cat > /tmp/in.geojson && tippecanoe -q -o /tmp/out.pmtiles " + " ".join(TIPPECANOE_OPTIONS)
              + " /tmp/in.geojson && cat /tmp/out.pmtiles")
    r = subprocess.run(["docker", "run", "--rm", "-i", "tippecanoe", "sh", "-c", script], input=data,
                       capture_output=True)
    if r.returncode != 0 or not r.stdout.startswith(b"PMTiles"):
        raise RuntimeError(f"tippecanoe failed: {r.stderr.decode(errors='replace')[-2000:]}")
    out.write_bytes(r.stdout)


def build(stem: str) -> None:
    gj = json.loads((DEV / f"{stem}.geojson").read_text(encoding="utf-8"))
    write_props(gj, DEV / f"{stem}.props.json")
    build_search_index.write(stem, gj)   # place-search index, same feature indices
    run_tippecanoe(gj, DEV / f"{stem}.pmtiles")
    print(f"{stem}: {len(gj['features'])} features, tiles {(DEV / f'{stem}.pmtiles').stat().st_size / 1e6:.1f} MB, "
          f"props {(DEV / f'{stem}.props.json').stat().st_size / 1e6:.1f} MB")


def main(argv: list[str]) -> int:
    stems = argv or sorted(p.stem for p in DEV.glob("*.geojson") if p.stem not in SKIP)
    for stem in stems:
        build(stem)
    if set(stems) & build_age_units.SOURCES:
        build_age_units.main()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
