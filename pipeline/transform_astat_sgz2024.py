"""South Tyrol language-group census 2024 and 2011 (ASTAT, astat info 56/2024) -> common format.

QUESTIONS.md Q149 = A (user, 2026-12-10): variable `language_group_declaration`, a variant of the language mode:
the declared language group (Italian, German, Ladin) of the residents holding Italian citizenship, not their mother
tongue or home language; foreign residents are not in it.

- 2024 (current view, source italia/astat_sgz2024):
  - NUTS 3 ITH10 and NUTS 2 ITH1 (the Province of Bolzano/Bozen, the same territory): Tab. 1, valid declarations by
    group, counts as published (450,373 in all); share = count / total.
  - the 116 municipalities (LAU 2024, IT_021ccc = ISTAT code of province 021 + the report's 3-digit code): Tab. 2,
    shares only (per cent / 100); their counts are not published (SHARE_ONLY_SOURCES).
- 2011 (timeline, source italia/astat_sgz2011_timeline): Tab. 2, 2011 columns, municipalities and the province
  ("Insgesamt"), shares only.
Every other region of the levels used: `no data` (validator coverage). Categories are the report's German labels
(the first column of the bilingual tables); English labels in the .labels_en.json sidecar.

Writes data/processed/europa_astat_sgz2024.csv, europa_astat_sgz2011_timeline.csv (+ .labels_en.json each).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "italia" / "astat_sgz2024"
TXT = RAW / "mit56_2024.p5-8.txt"
OUT = schema.PROCESSED_DIR / "europa_astat_sgz2024.csv"
OUT_2011 = schema.PROCESSED_DIR / "europa_astat_sgz2011_timeline.csv"
SOURCE_ID, SOURCE_2011 = "italia/astat_sgz2024", "italia/astat_sgz2011_timeline"
VARIABLE = "language_group_declaration"
GROUPS = ["Italienisch", "Deutsch", "Ladinisch"]
LABELS_EN = {"Italienisch": "Italian", "Deutsch": "German", "Ladinisch": "Ladin"}
PROVINCE = [("ITH10", "NUTS3", "NUTS2024"), ("ITH1", "NUTS2", "NUTS2024")]
NUM = r"(\d{1,3},\d\d)"
ROW = re.compile(r"^(\d{3}) (.+?) " + " ".join([NUM] * 6) + r" (.+)$", re.M)
TOTAL_SHARES = re.compile(r"^Insgesamt " + " ".join([NUM] * 6) + r" Totale$", re.M)
COUNTS = re.compile(r"^(Italienisch|Deutsch|Ladinisch|Insgesamt) ([\d.]+) ([\d.]+) ([\d.]+) \w+$", re.M)


def pct(s: str) -> float:
    return float(s.replace(",", ".")) / 100


def parse() -> tuple[dict[str, tuple[list[float], list[float]]], tuple[list[float], list[float]], dict[str, int]]:
    """({LAU id: (2011 shares, 2024 shares)}, province (2011, 2024) shares, Tab. 1 counts)."""
    text = TXT.read_text(encoding="utf-8")
    munis = {}
    for code, *_rest in ROW.findall(text):
        vals = [pct(v) for v in _rest[1:7]]
        munis[f"IT_021{code}"] = (vals[:3], vals[3:])
    tot = TOTAL_SHARES.findall(text)
    if len(tot) != 1:
        raise ValueError(f"{len(tot)} province share lines")
    prov = ([pct(v) for v in tot[0][:3]], [pct(v) for v in tot[0][3:]])
    counts = {}
    for name, _belong, _aggr, total in COUNTS.findall(text):
        counts.setdefault(name, int(total.replace(".", "")))   # first block = absolute values (Tab. 1)
    return munis, prov, counts


def check(munis, prov, counts) -> None:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    bz = set(lau.loc[lau["region_id"].str.startswith("IT_021"), "region_id"])
    if set(munis) != bz or len(bz) != 116:
        raise ValueError(f"municipalities: {len(munis)} parsed, {len(bz)} in LAU 2024, differ: {sorted(set(munis) ^ bz)[:5]}")
    for rid, years in munis.items():
        for shares in years:
            if abs(sum(shares) - 1) > 0.0002:
                raise ValueError(f"{rid}: shares add up to {sum(shares)}")
    if sum(counts[g] for g in GROUPS) != counts["Insgesamt"]:
        raise ValueError(f"Tab. 1 groups do not add up: {counts}")
    for g, s in zip(GROUPS, prov[1]):   # Tab. 1 counts agree with the published 2024 province shares
        if abs(counts[g] / counts["Insgesamt"] - s) > 0.00006:
            raise ValueError(f"{g}: {counts[g]} / {counts['Insgesamt']} != {s}")


def row(rid, level, bv, year, cat, value, share, sid) -> dict:
    return dict(region_id=rid, level=level, boundary_version=bv, year=year, layer="language", variable=VARIABLE,
                category=cat, value=value, share=share, source_id=sid)


def padding(done: set[str], year: int, sid: str) -> list[dict]:
    out = []
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    for rid, lvl in zip(nuts["region_id"], nuts["level"]):
        if lvl in ("NUTS2", "NUTS3") and rid not in done:
            out.append(row(rid, lvl, "NUTS2024", year, schema.NO_DATA_CATEGORY, None, None, sid))
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    out += [row(rid, "LAU", "LAU2024", year, schema.NO_DATA_CATEGORY, None, None, sid)
            for rid in lau["region_id"] if rid not in done]
    return out


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    munis, prov, counts = parse()
    check(munis, prov, counts)
    cur, old = [], []
    for rid, lvl, bv in PROVINCE:
        cur += [row(rid, lvl, bv, 2024, g, float(counts[g]), counts[g] / counts["Insgesamt"], SOURCE_ID)
                for g in GROUPS if counts[g]]
        old += [row(rid, lvl, bv, 2011, g, None, s, SOURCE_2011) for g, s in zip(GROUPS, prov[0]) if s]
    for rid, (s11, s24) in sorted(munis.items()):
        cur += [row(rid, "LAU", "LAU2024", 2024, g, None, s, SOURCE_ID) for g, s in zip(GROUPS, s24) if s]
        old += [row(rid, "LAU", "LAU2024", 2011, g, None, s, SOURCE_2011) for g, s in zip(GROUPS, s11) if s]
    done = set(munis) | {rid for rid, _, _ in PROVINCE}
    cur += padding(done, 2024, SOURCE_ID)
    old += padding(done, 2011, SOURCE_2011)
    return (schema.coerce(pd.DataFrame(cur, columns=schema.COLUMNS)),
            schema.coerce(pd.DataFrame(old, columns=schema.COLUMNS)))


def main() -> int:
    if not TXT.is_file():
        print(f"Missing {TXT}; run pipeline/download_astat_sgz2024.py first")
        return 1
    cur, old = build()
    labels = json.dumps({VARIABLE: LABELS_EN}, ensure_ascii=False, indent=1)
    for df, out in ((cur, OUT), (old, OUT_2011)):
        df.to_csv(out, index=False)
        out.with_name(out.stem + ".labels_en.json").write_text(labels, encoding="utf-8")
        print(out, len(df), "rows")
    print(cur[cur["region_id"].isin(["ITH10", "IT_021008"])][["region_id", "category", "value", "share"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
