"""Saeima election 2026 (Central Election Commission of Latvia, CVK) -> common long format, election mode (Q164).

Valid ballots per candidate list (names as the CVK publishes them) of the whole of Latvia (NUTS 0 "LV": the sum of
the 42 municipalities and state cities and of the stations abroad) and of every municipality (GISCO LAU 2024 by
name; Madona municipality, which includes the former Varakļāni municipality since 2025, goes to the derived boundary
LVMERGE2025 `LV_0038001` = LAU 2024 LV_0038000 + LV_0055000). Share = ballots / valid ballots for lists of the area.
Statistical regions (NUTS 3) stay with EU-NED (2022): this source adds the newer country figure and the
municipalities. The national sum is checked against the CVK's own total on the national page.

Output: data/processed/latvija_cvk_saeima.csv (+ .labels_en.json, .families.json)

Usage:  .venv\\Scripts\\python.exe pipeline/transform_cvk_lv_saeima.py
"""
from __future__ import annotations

import html
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import official_elections as oe  # noqa: E402
import schema  # noqa: E402

RAW = schema.RAW_DIR / "latvija" / "cvk_saeima"
SOURCE_ID = "latvija/cvk_saeima"
OUT = schema.PROCESSED_DIR / "latvija_cvk_saeima.csv"
COUNTRY, YEAR = "LV", 2026
ABROAD = "riga_arvalstis"
MERGED = {"madonas-novads": ("LVMERGE2025", "LV_0038001")}   # see the docstring
# English names of the lists EU-NED does not have (new in 2026) or names differently; the others take EU-NED's English name through the
# links in config/election_families.yaml.
ENGLISH = {
    '"APVIENOTAIS SARAKSTS - Latvijas Zaļā partija, Latvijas Reģionu Apvienība, Liepājas partija"':
        "United List (Latvian Green Party, Latvian Regional Alliance, Liepāja Party)",
    '"Latvijas attīstībai"': "For Latvia's Development",
    "JKP Jaunā konservatīvā partija": "JKP New Conservative Party",
    '"Mēs mainām noteikumus"': "We Change the Rules",
    'Politisko partiju apvienība "Saskaņas Centrs"': "Harmony Centre",
    '"Gobzema saraksts"': "Gobzems' List",
    '"Austošā Saule Latvijai"': "Rising Sun for Latvia",
}
ROW = re.compile(r'<tr>\s*<td data-order="(\d+)">\d+</td>\s*<td data-order="([^"]*)">.*?</td>\s*'
                 r'<td data-order="(\d+)">', re.S)


def slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def area_table(path: Path) -> list[tuple[int, str, int]]:
    """(list number, list name, valid ballots) of the first table (the whole area)."""
    text = path.read_text(encoding="utf-8")
    start = text.index('id="result-candidate-table"')
    table = text[start:text.index("</table>", start)]
    rows = [(int(n), html.unescape(name), int(v)) for n, name, v in ROW.findall(table)]
    if not rows:
        raise ValueError(f"{path.name}: no list rows")
    return rows


def national_total() -> int:
    text = (RAW / "index.html").read_text(encoding="utf-8")
    start = text.index('id="result-candidate-table"')
    table = text[start:text.index("</table>", start)]
    return sum(int(v) for _, _, v in ROW.findall(table))


def build() -> tuple[pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    cat = cat[cat["country"] == COUNTRY]
    by_slug = {slug(n): r for n, r in zip(cat["name"], cat["region_id"])}
    recs, seen = [], set()
    for path in sorted(RAW.glob("*_*.html")):
        area = path.stem
        muni = area.split("_", 1)[1]
        if area == ABROAD:
            bv, rid = None, None
        elif muni in MERGED:
            bv, rid = MERGED[muni]
        elif muni in by_slug:
            bv, rid = "LAU2024", by_slug[muni]
        else:
            raise ValueError(f"{area}: no LAU 2024 municipality of that name")
        if rid is not None:
            seen.add(rid)
        recs += [(bv, rid, name, float(v)) for _, name, v in area_table(path) if v]
    missing = set(cat["region_id"]) - seen - {"LV_0038000", "LV_0055000"}
    if missing or len(seen) != 42:
        raise ValueError(f"municipalities without results: {sorted(missing)}")
    v = pd.DataFrame(recs, columns=["bv", "region_id", "category", "value"])
    if int(v["value"].sum()) != national_total():
        raise ValueError(f"sum of the areas {v['value'].sum():.0f} != national total {national_total()}")

    def shares(df: pd.DataFrame, level: str) -> pd.DataFrame:
        g = df.groupby(["region_id", "category"], as_index=False)["value"].sum()
        g["share"] = g["value"] / g.groupby("region_id")["value"].transform("sum")
        return g.assign(level=level, year=YEAR)[["region_id", "level", "year", "category", "value", "share"]]

    nat = shares(v.assign(region_id=COUNTRY), "NUTS0")
    lau = shares(v[v["bv"] == "LAU2024"], "LAU")
    merged = shares(v[v["bv"] == "LVMERGE2025"], "LAU").assign(boundary_version="LVMERGE2025")
    data = pd.concat([oe.with_gaps(nat), oe.with_gaps(lau, bv="LAU2024"), merged], ignore_index=True)
    fams, labels = {COUNTRY: {}}, {}
    for p in sorted(c for c in data["category"].unique() if c != schema.NO_DATA_CATEGORY):
        fams[COUNTRY][p], labels[p] = oe.family_and_label(COUNTRY, p)
        if p in ENGLISH:
            labels[p] = ENGLISH[p]
    return data, labels, fams


def main() -> int:
    data, labels, fams = build()
    oe.write(data, OUT, SOURCE_ID, labels, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
