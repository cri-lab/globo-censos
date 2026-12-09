"""Build self-hosted MapLibre glyph PBFs (SDF) for the Inter typeface.

Why this script exists
----------------------
The web UI uses Inter (Google Fonts). MapLibre GL cannot draw map labels with
web fonts: symbol layers need signed-distance-field (SDF) glyphs served as
protobuf files at ``<glyphs-url>/{fontstack}/{range}.pbf``. Public glyph
servers (e.g. OpenFreeMap) only offer Noto Sans and a few other families, not
Inter, so the map labels used a different font from the rest of the page.

This script generates the glyph PBFs for Inter itself, so ``web/public/fonts``
can be served by Vite and referenced from the map style as
``/fonts/{fontstack}/{range}.pbf``.

What it does
------------
1. Downloads (or reuses) Inter's official variable fonts (SIL OFL 1.1) from the
   google/fonts GitHub repository into ``data/raw/fonts/inter/`` together with
   the licence text, and writes a ``SOURCE.md`` there.
2. For each font stack (a named instance of the variable font) renders every
   code point of the Basic Multilingual Plane with FreeType at 24 px (unhinted
   outline), computes an SDF from the exact distance to the flattened outline
   (as node-fontnik does) and writes the 256 range files
   ``web/public/fonts/<stack>/<start>-<end>.pbf`` (0-255 ... 65280-65535).
   Ranges without glyphs still get a valid (empty) PBF so MapLibre never hits
   a 404.

Format and conventions follow node-fontnik / MapLibre (and mapbox tiny-sdf):

* protobuf ``glyphs { repeated fontstack stacks = 1; }``,
  ``fontstack { name = 1; range = 2; repeated glyph glyphs = 3; }``,
  ``glyph { id = 1; bitmap = 2; width = 3; height = 4; left = 5; top = 6;
  advance = 7; }`` (``left``/``top`` are sint32, zig-zag encoded);
* font size 24 px, 3 px buffer around each bitmap, SDF radius 8 px and cutoff
  0.25: ``value = 255 - 255 * (signed_distance / radius + cutoff)`` with the
  distance positive outside the glyph;
* ``width``/``height`` are the unbuffered bitmap size, the bitmap has
  ``(width + 6) * (height + 6)`` bytes; blank glyphs (space) have no bitmap,
  zero size and their advance;
* ``top`` is measured from the font's ascender line (bitmap top minus the
  ascender, rounded), which matches the glyphs served by OpenFreeMap; this was
  checked against https://tiles.openfreemap.org/fonts/Noto%20Sans%20Regular/0-255.pbf
  by rendering Noto Sans with this same code.

Usage::

    .venv\\Scripts\\python.exe pipeline/build_map_glyphs.py
"""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
from pathlib import Path

import freetype
import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "data" / "raw" / "fonts" / "inter"
OUT_DIR = ROOT / "web" / "public" / "fonts"

REPO_RAW = "https://raw.githubusercontent.com/google/fonts/main/ofl/inter/"
FONT_FILES = {
    "upright": "Inter[opsz,wght].ttf",
    "italic": "Inter-Italic[opsz,wght].ttf",
}
LICENCE_FILE = "OFL.txt"

# Font stack name -> (font file key, weight). Names have no spaces so they can
# be used verbatim in URLs and in the map style's text-font.
STACKS = {
    "Inter-Medium": ("upright", 500),
    "Inter-SemiBold": ("upright", 600),
    "Inter-Bold": ("upright", 700),
    "Inter-MediumItalic": ("italic", 500),
}
OPTICAL_SIZE = 14  # Inter's text optical size (axis default)

FONT_SIZE = 24
BUFFER = 3
RADIUS = 8
CUTOFF = 0.25


# --------------------------------------------------------------------------
# Download
# --------------------------------------------------------------------------

def url_for(name: str) -> str:
    return REPO_RAW + requests.utils.quote(name)


def download(url: str, dest: Path, force: bool = False) -> bool:
    """Download ``url`` to ``dest`` unless it already exists. Returns True if fetched."""
    if dest.exists() and dest.stat().st_size > 0 and not force:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    resp = requests.get(url, timeout=120)
    resp.raise_for_status()
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(resp.content)
    tmp.replace(dest)
    return True


def fetch_inter(force: bool = False) -> None:
    fetched = False
    for name in list(FONT_FILES.values()) + [LICENCE_FILE]:
        fetched |= download(url_for(name), FONT_DIR / name, force)
    source_md = FONT_DIR / "SOURCE.md"
    if fetched or not source_md.exists():
        today = dt.date.today().isoformat()
        lines = [
            "# Inter typeface (variable fonts)",
            "",
            "Used to generate the self-hosted MapLibre glyph PBFs in `web/public/fonts/`",
            "(script: `pipeline/build_map_glyphs.py`), so map labels use the same font as the UI.",
            "",
            f"- Downloaded: {today}",
            "- Source: google/fonts GitHub repository, folder `ofl/inter/`",
        ]
        for name in list(FONT_FILES.values()) + [LICENCE_FILE]:
            lines.append(f"  - {url_for(name)}")
        lines += [
            "- Licence: SIL Open Font License 1.1 (OFL-1.1), full text in `OFL.txt`.",
            "- Author: The Inter Project Authors (Rasmus Andersson), https://github.com/rsms/inter",
            "- Not census data: no reference year applies.",
            "",
        ]
        source_md.write_text("\n".join(lines), encoding="utf-8")


# --------------------------------------------------------------------------
# Protobuf encoding (hand-written; only what the glyph schema needs)
# --------------------------------------------------------------------------

def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _zigzag(n: int) -> int:
    return (n << 1) ^ (n >> 31) if n >= 0 else ((-n) << 1) - 1


def _field_varint(field: int, value: int) -> bytes:
    return _varint(field << 3) + _varint(value)


def _field_bytes(field: int, data: bytes) -> bytes:
    return _varint((field << 3) | 2) + _varint(len(data)) + data


def encode_glyph(g: dict) -> bytes:
    msg = _field_varint(1, g["id"])
    if g["bitmap"]:
        msg += _field_bytes(2, g["bitmap"])
    msg += _field_varint(3, g["width"])
    msg += _field_varint(4, g["height"])
    msg += _field_varint(5, _zigzag(g["left"]))
    msg += _field_varint(6, _zigzag(g["top"]))
    msg += _field_varint(7, g["advance"])
    return msg


def encode_range(stack_name: str, start: int, end: int, glyphs: list[dict]) -> bytes:
    fs = _field_bytes(1, stack_name.encode("utf-8"))
    fs += _field_bytes(2, f"{start}-{end}".encode("ascii"))
    for g in glyphs:
        fs += _field_bytes(3, encode_glyph(g))
    return _field_bytes(1, fs)


# --------------------------------------------------------------------------
# Outline -> SDF (same approach as node-fontnik: exact distance to the
# flattened outline, sign from the non-zero winding rule)
# --------------------------------------------------------------------------

CURVE_STEPS = 8  # line segments per Bezier curve (glyphs are ~24 px tall)


def outline_rings(outline: freetype.Outline) -> list[np.ndarray]:
    """Flatten a FreeType outline (26.6 units) into closed rings in pixels."""
    rings: list[list[tuple[float, float]]] = []
    t = np.linspace(0, 1, CURVE_STEPS + 1)[1:]

    def move_to(a, ctx):
        rings.append([(a.x / 64, a.y / 64)])

    def line_to(a, ctx):
        rings[-1].append((a.x / 64, a.y / 64))

    def conic_to(c, a, ctx):
        x0, y0 = rings[-1][-1]
        cx, cy, ax, ay = c.x / 64, c.y / 64, a.x / 64, a.y / 64
        u = 1 - t
        xs = u * u * x0 + 2 * u * t * cx + t * t * ax
        ys = u * u * y0 + 2 * u * t * cy + t * t * ay
        rings[-1].extend(zip(xs.tolist(), ys.tolist()))

    def cubic_to(c1, c2, a, ctx):
        x0, y0 = rings[-1][-1]
        p = [(c1.x / 64, c1.y / 64), (c2.x / 64, c2.y / 64), (a.x / 64, a.y / 64)]
        u = 1 - t
        xs = u**3 * x0 + 3 * u * u * t * p[0][0] + 3 * u * t * t * p[1][0] + t**3 * p[2][0]
        ys = u**3 * y0 + 3 * u * u * t * p[0][1] + 3 * u * t * t * p[1][1] + t**3 * p[2][1]
        rings[-1].extend(zip(xs.tolist(), ys.tolist()))

    outline.decompose(None, move_to=move_to, line_to=line_to,
                      conic_to=conic_to, cubic_to=cubic_to)
    out = []
    for r in rings:
        if len(r) >= 2:
            if r[0] != r[-1]:
                r.append(r[0])
            out.append(np.asarray(r, dtype=np.float64))
    return out


def sdf_from_rings(rings: list[np.ndarray], x0: float, y_top: float,
                   width: int, height: int) -> bytes:
    """SDF bitmap (rows top-down) of ``(width+2B) x (height+2B)`` pixels.

    ``x0`` / ``y_top`` are the left / top edges of the unbuffered box in pixels
    (y up). Each pixel is sampled at its centre.
    """
    bw, bh = width + 2 * BUFFER, height + 2 * BUFFER
    px = x0 - BUFFER + np.arange(bw) + 0.5
    py = y_top + BUFFER - np.arange(bh) - 0.5
    X, Y = np.meshgrid(px, py)
    P = np.stack([X.ravel(), Y.ravel()], axis=1)  # (N, 2)

    a = np.concatenate([r[:-1] for r in rings])
    b = np.concatenate([r[1:] for r in rings])
    ab = b - a
    len2 = np.maximum((ab ** 2).sum(1), 1e-12)
    ap = P[:, None, :] - a[None, :, :]  # (N, S, 2)
    tt = np.clip((ap * ab[None]).sum(2) / len2[None], 0, 1)
    proj = a[None] + tt[..., None] * ab[None]
    dist = np.sqrt(((P[:, None, :] - proj) ** 2).sum(2).min(1))

    # Non-zero winding number of each sample point.
    ay, by_ = a[None, :, 1], b[None, :, 1]
    cross = ab[None, :, 0] * (P[:, None, 1] - ay) - ab[None, :, 1] * (P[:, None, 0] - a[None, :, 0])
    up = (ay <= P[:, None, 1]) & (by_ > P[:, None, 1]) & (cross > 0)
    down = (ay > P[:, None, 1]) & (by_ <= P[:, None, 1]) & (cross < 0)
    winding = up.sum(1) - down.sum(1)
    dist = np.where(winding != 0, -dist, dist)

    val = np.round(255 - 255 * (dist / RADIUS + CUTOFF))
    return np.clip(val, 0, 255).astype(np.uint8).tobytes()


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------

def open_face(path: Path, weight: int, var_coords: dict[str, float] | None = None) -> freetype.Face:
    face = freetype.Face(str(path))
    if face.has_multiple_masters:
        info = face.get_variation_info()
        wanted = {"wght": weight, "opsz": OPTICAL_SIZE}
        if var_coords:
            wanted.update(var_coords)
        coords = []
        for axis in info.axes:
            v = wanted.get(axis.tag, axis.default)
            coords.append(min(max(v, axis.minimum), axis.maximum))
        face.set_var_design_coords(coords)
    face.set_char_size(0, FONT_SIZE * 64, 72, 72)
    return face


def render_glyph(face: freetype.Face, codepoint: int, ascender: int) -> dict | None:
    """Glyph record in node-fontnik conventions, or None if the font lacks it.

    Metrics (checked against OpenFreeMap's fontnik-built Noto Sans glyphs):
    box edges are the outline bounding box rounded to whole pixels, ``top`` is
    relative to the ascender, ``advance`` is truncated to whole pixels.
    """
    gindex = face.get_char_index(codepoint)
    if gindex == 0:
        return None
    face.load_glyph(gindex, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP)
    slot = face.glyph
    advance = int(slot.metrics.horiAdvance) // 64
    rings = outline_rings(slot.outline)
    if not rings:
        return {"id": codepoint, "bitmap": b"", "width": 0, "height": 0,
                "left": 0, "top": -ascender, "advance": advance}
    pts = np.concatenate(rings)
    left = int(round(pts[:, 0].min()))
    right = int(round(pts[:, 0].max()))
    bottom = int(round(pts[:, 1].min()))
    top = int(round(pts[:, 1].max()))
    width, height = right - left, top - bottom
    if width <= 0 or height <= 0:
        return {"id": codepoint, "bitmap": b"", "width": 0, "height": 0,
                "left": 0, "top": -ascender, "advance": advance}
    return {
        "id": codepoint,
        "bitmap": sdf_from_rings(rings, left, top, width, height),
        "width": width,
        "height": height,
        "left": left,
        "top": top - ascender,
        "advance": advance,
    }


def face_ascender(face: freetype.Face) -> int:
    return int(round(face.size.ascender / 64))


def build_range(face: freetype.Face, stack: str, start: int) -> bytes:
    end = start + 255
    asc = face_ascender(face)
    glyphs = [g for cp in range(start, end + 1) if (g := render_glyph(face, cp, asc))]
    return encode_range(stack, start, end, glyphs)


def build_stack(font_path: Path, stack: str, weight: int, out_dir: Path) -> tuple[int, int]:
    face = open_face(font_path, weight)
    target = out_dir / stack
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    n_glyphs = 0
    total = 0
    for start in range(0, 65536, 256):
        data = build_range(face, stack, start)
        (target / f"{start}-{start + 255}.pbf").write_bytes(data)
        total += len(data)
        n_glyphs += sum(1 for cp in range(start, start + 256) if face.get_char_index(cp))
    return n_glyphs, total


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--force-download", action="store_true", help="re-download the fonts")
    args = ap.parse_args()

    fetch_inter(args.force_download)
    for stack, (key, weight) in STACKS.items():
        n, size = build_stack(FONT_DIR / FONT_FILES[key], stack, weight, OUT_DIR)
        print(f"{stack}: {n} glyphs, {size / 1024:.0f} KiB in 256 ranges")


if __name__ == "__main__":
    main()
