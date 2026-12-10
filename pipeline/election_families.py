"""Party family of each party of the election mode (QUESTIONS.md Q164), for colouring only.

Order: an entry of config/election_families.yaml for (country, EU-NED abbreviation, optional years; `parlgov`,
`ches`, `class` or `family`); else the party's Party Facts id -> ParlGov party (Party Facts 2023 links, dataset
"parlgov") -> ParlGov `family_name`; else Party Facts id -> CHES 2024 party (dataset "ches") -> its CHES family,
mapped to ParlGov's (Q164.3 option C, for parties ParlGov does not classify yet); else "Unaligned". ParlGov's "no family" and "to be coded" are "Unaligned"; EU-NED's "OTHER" group is "Other".
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

import schema

CONFIG = schema.ROOT / "config" / "election_families.yaml"
REF = schema.RAW_DIR / "world" / "parlgov_partyfacts"
UNALIGNED, OTHER = "Unaligned", "Other"
NO_FAMILY = {"no family", "to be coded"}


@lru_cache(maxsize=1)
def parlgov_families() -> dict[int, str]:
    vp = pd.read_csv(REF / "view_party.tab", low_memory=False)
    return {int(p): str(f) for p, f in zip(vp["party_id"], vp["family_name"])}


@lru_cache(maxsize=1)
def partyfacts_to_parlgov() -> dict[int, int]:
    pf = pd.read_csv(REF / "external-parties.csv", low_memory=False, usecols=["dataset_key", "dataset_party_id",
                                                                              "partyfacts_id"])
    pf = pf[pf["dataset_key"] == "parlgov"].dropna(subset=["partyfacts_id"])
    pf["dataset_party_id"] = pd.to_numeric(pf["dataset_party_id"], errors="coerce")
    pf = pf.dropna(subset=["dataset_party_id"]).drop_duplicates("partyfacts_id")
    return {int(a): int(b) for a, b in zip(pf["partyfacts_id"], pf["dataset_party_id"])}


CHES = schema.RAW_DIR / "world" / "ches_2024" / "CHES_2024_final_v2.csv"
# CHES 2024 family codes (codebook p. 3) -> ParlGov family names. Regionalist parties are "Special issue" in
# ParlGov's scheme; confessional ones (SGP, ChristenUnie...) Christian democracy.
CHES_TO_PARLGOV = {1: "Right-wing", 2: "Conservative", 3: "Liberal", 4: "Christian democracy",
                   5: "Social democracy", 6: "Communist/Socialist", 7: "Green/Ecologist", 8: "Special issue",
                   9: UNALIGNED, 10: "Christian democracy", 11: "Agrarian"}


@lru_cache(maxsize=1)
def ches_families() -> dict[int, str]:
    """{CHES party_id: ParlGov family name}; empty when the CHES file was not downloaded."""
    if not CHES.is_file():
        return {}
    d = pd.read_csv(CHES, usecols=["party_id", "family"])
    return {int(p): CHES_TO_PARLGOV[int(f)] for p, f in zip(d["party_id"], d["family"]) if pd.notna(f)}


@lru_cache(maxsize=1)
def partyfacts_to_ches() -> dict[int, int]:
    pf = pd.read_csv(REF / "external-parties.csv", low_memory=False, usecols=["dataset_key", "dataset_party_id",
                                                                              "partyfacts_id"])
    pf = pf[pf["dataset_key"] == "ches"].dropna(subset=["partyfacts_id"])
    pf["dataset_party_id"] = pd.to_numeric(pf["dataset_party_id"], errors="coerce")
    pf = pf.dropna(subset=["dataset_party_id"]).drop_duplicates("partyfacts_id")
    return {int(a): int(b) for a, b in zip(pf["partyfacts_id"], pf["dataset_party_id"])}


def _from_ches(party_id: int) -> str:
    fam = ches_families().get(int(party_id))
    if fam is None:
        raise ValueError(f"CHES party {party_id} not in {CHES.name} (run pipeline/download_ches.py)")
    return fam


@lru_cache(maxsize=1)
def config() -> tuple[dict[tuple[str, str], list[dict]], frozenset[str]]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    entries: dict[tuple[str, str], list[dict]] = {}
    for e in cfg["parties"]:
        entries.setdefault((e["country"], e["abbr"]), []).append(e)
    return entries, frozenset(cfg["classes"])


def _from_parlgov(party_id: int) -> str:
    fam = parlgov_families().get(int(party_id))
    if fam is None:
        raise ValueError(f"ParlGov party {party_id} not in view_party.tab")
    return UNALIGNED if fam in NO_FAMILY else fam


def family(country: str, abbr: str, partyfacts_id: float | int | None, year: int | None = None) -> str:
    if abbr == "OTHER":
        return OTHER
    entries, classes = config()
    for e in entries.get((country, abbr), []):
        if "years" in e and year not in e["years"]:
            continue
        if "parlgov" in e:
            return _from_parlgov(e["parlgov"])
        if "ches" in e:
            return _from_ches(e["ches"])
        if "class" in e:
            if e["class"] not in classes:
                raise ValueError(f"unknown class {e['class']!r} in {CONFIG.name}")
            return e["class"]
        return str(e["family"])
    if partyfacts_id is not None and pd.notna(partyfacts_id):
        pg = partyfacts_to_parlgov().get(int(partyfacts_id))
        if pg is not None and _from_parlgov(pg) != UNALIGNED:
            return _from_parlgov(pg)
        ch = partyfacts_to_ches().get(int(partyfacts_id))
        if ch is not None and ch in ches_families():
            return ches_families()[ch]
        if pg is not None:
            return _from_parlgov(pg)
    return UNALIGNED
