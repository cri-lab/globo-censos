"""Colour of each party of the election mode: the colour it is known by (user request 2026-12-10).

Order of precedence for a party (country code as in the region codes, category as published):
  1. config/party_colours.yaml `parties` (country -> {party name or EU-NED abbreviation: colour});
  2. Wikidata's colour (P465) of the party (data/raw/world/wikidata_party_colours, CC0), found by its names: the
     category as published (ballot letter "A. " and an appended " (ABBR)" removed), then the native name, English
     name and abbreviation of the same party in EU-NED (pipeline/official_elections.py), compared with
     official_elections.norm() against Wikidata's labels, aliases and short names. A name that points to parties
     with different colours keeps the parties not dissolved (P576); if still several colours it is skipped (ambiguous) and the next name is tried;
  3. none: build_palette.py keeps the shade of the party's ParlGov family.
"""
from __future__ import annotations

import re
from functools import lru_cache

import pandas as pd
import yaml

import official_elections as oe
import schema

RAW = schema.RAW_DIR / "world" / "wikidata_party_colours"
# Region-code prefixes whose ISO code differs (Wikidata files are named by ISO 3166 alpha-2)
ISO = {"EL": "GR", "UK": "GB"}
# EU-NED country codes of those prefixes
EUNED_CODE = {"EL": "GR"}
HEX = re.compile(r"^[0-9A-Fa-f]{6}$")


def _config_path():
    from pathlib import Path
    return Path(__file__).resolve().parents[1] / "config" / "party_colours.yaml"


@lru_cache(maxsize=1)
def _overrides() -> dict[str, dict[str, str]]:
    path = _config_path()
    if not path.is_file():
        return {}
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {str(c): {oe.norm(k): str(v).lower() for k, v in (parties or {}).items()}
            for c, parties in (cfg.get("parties") or {}).items()}


@lru_cache(maxsize=None)
def _index(iso: str) -> tuple[dict[str, set[str]], dict[str, set[str]], dict[str, str], set[str]]:
    """(short name -> parties, label/alias -> parties, party -> colour, dissolved parties) of one country."""
    path = RAW / f"{iso}.csv"
    short, label, colour, gone = {}, {}, {}, set()
    if not path.is_file():
        return short, label, colour, gone
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    for r in df.itertuples():
        if not HEX.fullmatch(r.color):
            continue
        colour.setdefault(r.party, "#" + r.color.lower())
        if r.dissolved:
            gone.add(r.party)
        if r.short:
            short.setdefault(oe.norm(r.short), set()).add(r.party)
        for name in [r.en, *r.labels.split("|")]:
            # "Miðflokkurinn (Ísland)": also without the disambiguation in brackets
            for n in {name, _bare(name)}:
                if n:
                    label.setdefault(oe.norm(n), set()).add(r.party)
    return short, label, colour, gone


def _bare(name: str) -> str:
    """Name without a trailing bracket ("Nea Dimokratia (ND)") or ballot letter ("A. Socialdemokratiet")."""
    name = re.sub(r"\s*\([^)]*\)$", "", str(name)).strip()
    return re.sub(r"^[A-ZÆØÅ]\.\s+", "", name)


def _names(country: str, category: str) -> list[tuple[str, bool]]:
    """(name, is an abbreviation) to look up, most specific first."""
    base = _bare(category)
    out = [(category, False), (base, False)]
    code = EUNED_CODE.get(country, country)
    p = oe.euned_party(code, category)
    if p is None and base != category:
        p = oe.euned_party(code, base)
    abbrs = {p["party_abbreviation"]} if p is not None else set()
    # Older spellings: EU-NED's name of the party in any election ("Nea Dimokratia" 2000-2019, "(ND)" since)
    by_name, names_of = _euned_names()
    abbrs |= by_name.get((code, oe.norm(category)), set()) | by_name.get((code, oe.norm(base)), set())
    for abbr in sorted(abbrs - {"OTHER"}):
        for n in sorted(names_of.get((code, abbr), set())):
            out += [(n, False), (_bare(n), False)]
        out.append((abbr, True))
    out.append((base, True))
    return out


@lru_cache(maxsize=1)
def _euned_names() -> tuple[dict[tuple[str, str], set[str]], dict[tuple[str, str], set[str]]]:
    """({(country, normalised native or English name): abbreviations}, {(country, abbreviation): names}) over every
    election in EU-NED."""
    e = pd.read_csv(oe.EUNED, low_memory=False, usecols=["country_code", "party_abbreviation", "party_english",
                                                          "party_native"]).drop_duplicates()
    by_name: dict[tuple[str, str], set[str]] = {}
    names_of: dict[tuple[str, str], set[str]] = {}
    for r in e.itertuples():
        for n in (r.party_native, r.party_english):
            if isinstance(n, str) and n != "Other":
                by_name.setdefault((r.country_code, oe.norm(n)), set()).add(r.party_abbreviation)
                by_name.setdefault((r.country_code, oe.norm(_bare(n))), set()).add(r.party_abbreviation)
                names_of.setdefault((r.country_code, r.party_abbreviation), set()).add(n)
    return by_name, names_of


def colour(country: str, category: str) -> tuple[str, str] | None:
    """(colour "#rrggbb", how it was found) of a party, or None."""
    over = _overrides().get(country, {})
    short, label, col, gone = _index(ISO.get(country, country))
    for name, _ in _names(country, category):
        value = over.get(oe.norm(name))
        if value is None:
            continue
        if value.startswith("q"):   # a Wikidata item (keys were lower-cased)
            item = f"http://www.wikidata.org/entity/Q{value[1:]}"
            if item not in col:
                raise ValueError(f"config/party_colours.yaml: {country} {name!r}: {value.upper()} has no colour")
            return col[item], f"config {value.upper()}"
        return value, "config"
    for name, is_abbr in _names(country, category):
        key = oe.norm(name)
        if not key:
            continue
        for table in ((short, label) if is_abbr else (label,)):
            parties = table.get(key, set())
            # Same name for an old and a new party (Forza Italia 1994-2009 and 2013-): the one not dissolved
            if len({col[p] for p in parties}) > 1 and parties - gone:
                parties = parties - gone
            colours = {col[p] for p in parties}
            if len(colours) == 1:
                return colours.pop(), f"wikidata {sorted(parties)[0].rsplit('/', 1)[-1]} ({name})"
    return None
