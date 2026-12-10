"""Helpers for official national election results (QUESTIONS.md Q164), beside EU-NED.

Party names stay as each electoral authority publishes them. For colour and the English name, a party is linked to
the same party in EU-NED (same country, its abbreviation, native or English name, compared without case, spaces or
punctuation; or an explicit link in config/election_families.yaml `links`), and takes the family EU-NED's party gets
(pipeline/election_families.py). Parties EU-NED does not list separately (its "OTHER" group) are "Unaligned" unless
config/election_families.yaml says otherwise.
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

import election_families
import schema

EUNED = schema.RAW_DIR / "europa" / "euned_national" / "eu_ned_national_nuts2024.tab"
LAYER, VARIABLE = "politics", "national_election"


# Letters without a Unicode decomposition, written without them in EU-NED ("Hoyre", "Rodt")
FOLD = str.maketrans({"ø": "o", "æ": "ae", "œ": "oe", "ß": "ss", "đ": "d", "ł": "l", "ı": "i", "þ": "th", "ð": "d"})


def norm(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name).casefold().translate(FOLD))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if not unicodedata.combining(c)))


@lru_cache(maxsize=1)
def _euned() -> pd.DataFrame:
    e = pd.read_csv(EUNED, low_memory=False, usecols=["country_code", "year", "party_abbreviation", "party_english",
                                                       "party_native", "partyfacts_id"])
    e["y"] = e["year"].astype(str).str[:4].astype(int)
    # Newest row of each party, preferring rows with a Party Facts id (EU-NED leaves it empty in some years)
    e["linked"] = e["partyfacts_id"].notna()
    return (e.sort_values(["linked", "y"], ascending=False)
            .drop_duplicates(["country_code", "party_abbreviation"]))


@lru_cache(maxsize=1)
def _links() -> dict[str, dict[str, str]]:
    cfg = yaml.safe_load(election_families.CONFIG.read_text(encoding="utf-8"))
    return cfg.get("links") or {}


def euned_party(country: str, name: str) -> pd.Series | None:
    """The EU-NED party (newest row) an official party name stands for, or None."""
    e = _euned()
    e = e[e["country_code"] == country]
    target = _links().get(country, {}).get(name)
    key = norm(target if target else name)
    for col in ("party_abbreviation", "party_native", "party_english"):
        hit = e[e[col].map(lambda v: isinstance(v, str) and norm(v) == key)]
        if len(hit):
            return hit.iloc[0]
    return None


def family_and_label(country: str, name: str) -> tuple[str, str]:
    """(ParlGov family, English name) of an official party name."""
    p = euned_party(country, name)
    if p is None or p["party_abbreviation"] == "OTHER":
        return election_families.family(country, name, None), name
    fam = election_families.family(country, p["party_abbreviation"], p["partyfacts_id"], int(p["y"]))
    eng = p["party_english"] if isinstance(p["party_english"], str) and p["party_english"] != "Other" else name
    return fam, eng


def national_catalog(bv: str = "NUTS2024") -> dict[str, set[str]]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{bv}.regions.csv", dtype=str, keep_default_na=False)
    return {lv: set(g["region_id"]) for lv, g in cat.groupby("level")}


def with_gaps(data: pd.DataFrame, bv: str = "NUTS2024") -> pd.DataFrame:
    """`no data` for every other region of each level used (one year per region: the file's newest year)."""
    cat = national_catalog(bv)
    year = int(data["year"].max())
    gaps = []
    for level in sorted(data["level"].unique()):
        have = set(data.loc[data["level"] == level, "region_id"])
        gaps += [[rid, level, year] for rid in sorted(cat[level] - have)]
    gap = pd.DataFrame(gaps, columns=["region_id", "level", "year"]).assign(
        category=schema.NO_DATA_CATEGORY, value=float("nan"), share=float("nan"))
    return pd.concat([data, gap], ignore_index=True).assign(boundary_version=bv)


def with_gaps_per_year(data: pd.DataFrame, bv: str = "NUTS2024") -> pd.DataFrame:
    """Timeline files: `no data` for every other region of each level used, in every year (each year covers the
    whole geometry)."""
    cat = national_catalog(bv)
    gaps = []
    for (level, year), g in data.groupby(["level", "year"]):
        gaps += [[rid, level, year] for rid in sorted(cat[level] - set(g["region_id"]))]
    gap = pd.DataFrame(gaps, columns=["region_id", "level", "year"]).assign(
        category=schema.NO_DATA_CATEGORY, value=float("nan"), share=float("nan"))
    return pd.concat([data, gap], ignore_index=True).assign(boundary_version=bv)


def write(df: pd.DataFrame, out: Path, source_id: str, labels: dict[str, str], fams: dict[str, dict[str, str]],
          bv: str = "NUTS2024") -> None:
    if "boundary_version" not in df:
        df = df.assign(boundary_version=bv)
    df = df.assign(layer=LAYER, variable=VARIABLE, source_id=source_id)
    df = schema.coerce(df[schema.COLUMNS].sort_values(["region_id", "year", "category"]))
    df.to_csv(out, index=False)
    cats = sorted(c for c in df["category"].unique() if c != schema.NO_DATA_CATEGORY)
    out.with_name(out.stem + ".labels_en.json").write_text(
        json.dumps({VARIABLE: {c: labels.get(c, c) for c in cats}}, ensure_ascii=False, indent=1), encoding="utf-8")
    out.with_name(out.stem + ".families.json").write_text(
        json.dumps({k: dict(sorted(v.items())) for k, v in sorted(fams.items())}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print(f"{out.name}: {len(df)} rows, years {df['year'].min()}-{df['year'].max()}")
