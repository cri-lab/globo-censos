r"""EU-NED v2.0 national parliamentary elections -> election mode (layer `politics`, variable `national_election`).

User decisions 2026-12-10 (QUESTIONS.md Q164): national parliamentary elections, EU-NED first, parties coloured by
family (the colouring is display only: config/election_families.yaml; the data keep the parties as published).

One breakdown per region and election: the votes of each party as published by EU-NED (party name as published in
Latin characters, `party_native`; EU-NED's English name, `party_english`, in the .labels_en.json sidecar; "OTHER" is
EU-NED's own group of parties below 1 %). Shares are of the valid votes of the region. Where the valid votes exceed
the sum of the party votes (Spain: blank votes are valid votes; Italy 2018/2022: candidate votes not attributable
below the constituency), the difference is its own row, `UNATTRIBUTED_CATEGORY`. Where the party votes exceed the
valid votes (rounding of EU-NED's population-weighted apportionments, under 1 %), shares are of the party votes.

Criteria (QUESTIONS.md Q164, revisable):
- Regions as published, at the NUTS 2024 level EU-NED gives (NUTS 3 in most countries; Ireland NUTS 2; Slovenia
  NUTS 1). Nothing is split or summed.
- Attica EL30 (before 2023) and the Balearic Islands ES53, which EU-NED publishes at NUTS 2 while the rest of their
  country is at NUTS 3, go on derived units drawn at the NUTS 3 level over the whole NUTS 2 region (the exact union
  of its NUTS 3 regions): EL-ELHIST-EL30 (ELELHIST) and ES-ELHIST-ES53 (ESELHIST), config/historic_units/
  el_elections.yaml and es_elections.yaml, pipeline/build_historic_units.py (user decision 2026-12-10: a country is
  covered whole at one level or not at all). The web hides Attica's unit once EL301-EL307 have newer figures (2023).
- Not mapped: votes cast abroad (no region); Obwalden CH064 in 1999 and Nidwalden CH065 in 2007 and the overseas
  departments FRY1-FRY5 in 1993/1997 (no rows in EU-NED v2.0: grey); the United Kingdom (EU-NED codes NUTS 2016 = ITL 2 regions, and the map
  has no ITL 2 geometry yet); the two Canary Islands provinces ES701/ES702 (no NUTS 2024 unit); Turkey outside
  Eastern Thrace (TR211-TR213; Istanbul is published only as a whole province: grey, as for every mode).
- EU-NED's "OTHER" group listed twice in one region and election: its rows are added up (one category).
- Two elections in one calendar year (Bulgaria 2021 and 2024, Greece 2023): the later one is the year's figure (the
  result in force at the end of the year); the earlier one is left out.
- Years: from each country's last election up to 2000 (the timeline starts in 2000, Q125) to the newest.

Family of each party (display only, config/election_families.yaml via election_families.py): .families.json sidecars.

Outputs: data/processed/europa_euned_national.csv (each region's newest election) and
europa_euned_national_timeline.csv (the older elections, every year covering the whole geometry), plus
.labels_en.json sidecars.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_euned_national.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import election_families  # noqa: E402

RAW = schema.RAW_DIR / "europa" / "euned_national" / "eu_ned_national_nuts2024.tab"
SOURCE_ID = "europa/euned_national"
TIMELINE_SOURCE_ID = "europa/euned_national_timeline"
LAYER, VARIABLE = "politics", "national_election"
BV = "NUTS2024"
FIRST_YEAR = 2000
UNATTRIBUTED_CATEGORY = "Valid votes not attributed to a party"
LEVELS = {1: "NUTS1", 2: "NUTS2", 3: "NUTS3"}
EXCLUDED_COUNTRIES = {"GB"}                       # NUTS 2016 / ITL 2 codes: no geometry yet (Q164)
TURKEY_KEEP = {"TR211", "TR212", "TR213"}         # Eastern Thrace (config/world_coverage.yaml)
# EU-NED NUTS 2 regions published inside a NUTS 3 country -> derived unit drawn at NUTS 3 (config/historic_units/).
DERIVED = {"EL30": ("EL-ELHIST-EL30", "ELELHIST"), "ES53": ("ES-ELHIST-ES53", "ESELHIST")}
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "march", "april", "may", "june", "july", "aug", "sept", "oct", "nov", "dec"], 1)}


def catalog() -> dict[str, set[str]]:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{BV}.regions.csv", dtype=str, keep_default_na=False)
    return {lv: set(g["region_id"]) for lv, g in cat.groupby("level")}


def full_catalog() -> dict[tuple[str, str], set[str]]:
    """{(boundary_version, level): region ids} of NUTS 2024 and the derived election units."""
    out = {(BV, lv): ids for lv, ids in catalog().items()}
    for version in sorted({v for _, v in DERIVED.values()}):
        cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{version}.regions.csv", dtype=str, keep_default_na=False)
        for lv, g in cat.groupby("level"):
            out[(version, lv)] = set(g["region_id"])
    return out


def election_order(label: str) -> tuple[int, int]:
    """("2024 (Oct.)") -> (2024, 10); a year without a month sorts as one election."""
    m = re.match(r"(\d{4})(?:\s*\((\w+)\.?\))?", str(label))
    month = MONTHS.get((m.group(2) or "").lower().rstrip("."), 0)
    return int(m.group(1)), month


def party_names(e: pd.DataFrame) -> pd.DataFrame:
    """Category = native name as published (else the English name, else the abbreviation); duplicates in one
    region and election get the abbreviation appended."""
    name = e["party_native"].fillna(e["party_english"]).fillna(e["party_abbreviation"]).astype(str).str.strip()
    name = name.where(e["party_abbreviation"] != "OTHER", "OTHER")
    e = e.assign(category=name)
    # EU-NED sometimes lists its "OTHER" group twice in one region and election (Greece 2007-2019, Spain 2000...;
    # one row is usually 0): one category of the source, so its rows are added up.
    other = e["category"] == "OTHER"
    if other.any():
        keys = ["country_code", "nuts2024", "election"]
        summed = e[other].groupby(keys, as_index=False).agg(
            {**{c: "first" for c in e.columns if c not in keys + ["partyvote"]}, "partyvote": "sum"})
        e = pd.concat([e[~other], summed[e.columns]], ignore_index=True)
    dup = e.duplicated(["nuts2024", "election", "category"], keep=False)
    e.loc[dup, "category"] = e.loc[dup, "category"] + " (" + e.loc[dup, "party_abbreviation"].astype(str) + ")"
    if e.duplicated(["nuts2024", "election", "category"]).any():
        raise ValueError("party names still duplicated after adding the abbreviation")
    english = e["party_english"].where(e["party_english"].notna(), e["category"]).astype(str).str.strip()
    return e.assign(english=english)


def load() -> pd.DataFrame:
    e = pd.read_csv(RAW, low_memory=False, keep_default_na=True)
    e = e.rename(columns={"year": "election"})
    e = e[e["partyvote"].notna()]   # a party with no figure in a region did not stand there (Austria 1999, NEIN)
    e = e[~e["country_code"].isin(EXCLUDED_COUNTRIES)]
    e = e[(e["country_code"] != "TR") | e["nuts2024"].isin(TURKEY_KEEP)]
    e["level"] = e["nutslevel"].map(LEVELS)
    cat = catalog()
    known = e.apply(lambda r: r["nuts2024"] in cat.get(r["level"], set()), axis=1)
    dropped = e.loc[~known, ["country_code", "nuts2024", "regionname"]].drop_duplicates()
    unexpected = dropped[~dropped["nuts2024"].str.endswith("ZZZ") & ~dropped["nuts2024"].isin(["ES701", "ES702"])]
    if not unexpected.empty:
        raise ValueError(f"unexpected EU-NED regions outside NUTS 2024:\n{unexpected}")
    e = e[known].copy()
    e["boundary_version"] = BV
    derived = (e["level"] == "NUTS2") & e["nuts2024"].isin(DERIVED)
    e.loc[derived, "boundary_version"] = e.loc[derived, "nuts2024"].map(lambda c: DERIVED[c][1])
    e.loc[derived, "nuts2024"] = e.loc[derived, "nuts2024"].map(lambda c: DERIVED[c][0])
    e.loc[derived, "level"] = "NUTS3"
    order = e["election"].map(election_order)
    e["year"] = order.str[0]
    e["month"] = order.str[1]
    # Two elections in one calendar year: keep the later one.
    last = e.groupby(["country_code", "year"])["month"].transform("max")
    e = e[e["month"] == last]
    first = e[e["year"] <= FIRST_YEAR].groupby("country_code")["year"].max()
    start = e["country_code"].map(first).fillna(FIRST_YEAR)
    return party_names(e[e["year"] >= start])


def breakdown(e: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (rid, bv, level, year), g in e.groupby(["nuts2024", "boundary_version", "level", "year"]):
        valid = float(g["validvote"].iloc[0])
        votes = g["partyvote"].astype(float)
        rest = valid - votes.sum()
        base = max(valid, votes.sum())
        for cat, v in zip(g["category"], votes):
            rows.append([rid, bv, level, year, cat, v, v / base])
        if rest >= 1:
            rows.append([rid, bv, level, year, UNATTRIBUTED_CATEGORY, rest, rest / base])
    return pd.DataFrame(rows, columns=["region_id", "boundary_version", "level", "year", "category", "value", "share"])


def with_gaps(data: pd.DataFrame, years_of: dict[tuple[str, str], int] | None, years: list[int]) -> pd.DataFrame:
    """Add `no data` for the rest of every (boundary version, level) used: per year (timeline) or once (current
    file)."""
    cat = full_catalog()
    gaps = []
    for bv, level in sorted(data[["boundary_version", "level"]].drop_duplicates().itertuples(index=False)):
        sel = (data["boundary_version"] == bv) & (data["level"] == level)
        if years_of is None:
            for year in years:
                have = set(data.loc[sel & (data["year"] == year), "region_id"])
                gaps += [[rid, bv, level, year] for rid in sorted(cat[(bv, level)] - have)]
        else:
            have = set(data.loc[sel, "region_id"])
            gaps += [[rid, bv, level, max(years)] for rid in sorted(cat[(bv, level)] - have)]
    gap = pd.DataFrame(gaps, columns=["region_id", "boundary_version", "level", "year"]).assign(
        category=schema.NO_DATA_CATEGORY, value=None, share=None)
    return pd.concat([data, gap], ignore_index=True)


def families(e: pd.DataFrame) -> dict[str, dict[str, str]]:
    """{country (first two letters of the region code): {category: party family}} for colouring
    (config/election_families.yaml); one family per party name in a country (the same name can be another party
    elsewhere: "Socialistische Partij" in Belgium and the Netherlands)."""
    found: dict[tuple[str, str], set[str]] = {}
    for r in e.drop_duplicates(["nuts2024", "party_abbreviation", "category", "year"]).itertuples():
        fam = election_families.family(r.country_code, r.party_abbreviation, r.partyfacts_id, int(r.year))
        found.setdefault((r.nuts2024[:2], r.category), set()).add(fam)
    out: dict[str, dict[str, str]] = {}
    for (country, cat), fams in found.items():
        # A party linked to ParlGov in some elections and not in others (EU-NED leaves partyfacts_id empty in some
        # years) keeps its linked family; two different families for one party name is an error.
        real = fams - {election_families.UNALIGNED}
        if len(real) > 1:
            raise ValueError(f"{cat!r}: several families {sorted(real)}")
        out.setdefault(country, {UNATTRIBUTED_CATEGORY: election_families.OTHER})[cat] = (
            real.pop() if real else election_families.UNALIGNED)
    return out


def write(df: pd.DataFrame, labels: dict[str, str], out: Path, source_id: str,
          fams: dict[str, dict[str, str]] | None = None) -> None:
    df = df.assign(layer=LAYER, variable=VARIABLE, source_id=source_id)
    df = schema.coerce(df[schema.COLUMNS].sort_values(["region_id", "year", "category"]))
    df.to_csv(out, index=False)
    cats = sorted(c for c in df["category"].unique() if c != schema.NO_DATA_CATEGORY)
    out.with_name(out.stem + ".labels_en.json").write_text(
        json.dumps({VARIABLE: {c: labels.get(c, c) for c in cats}}, ensure_ascii=False, indent=1), encoding="utf-8")
    if fams is not None:
        out.with_name(out.stem + ".families.json").write_text(
            json.dumps({k: dict(sorted(v.items())) for k, v in sorted(fams.items())}, ensure_ascii=False, indent=1),
            encoding="utf-8")
    print(f"{out.name}: {len(df)} rows, years {df['year'].min()}-{df['year'].max()}")


def build() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str], dict[str, dict[str, str]]]:
    e = load()
    # English name: the most frequent one EU-NED gives the party, never its "Other" (Denmark 2022 labels two parties so)
    eng = e[(e["english"] != "Other") | (e["category"] == "OTHER")]
    labels = (eng.groupby(["category", "english"]).size().reset_index(name="n")
              .sort_values(["category", "n", "english"], ascending=[True, False, True])
              .drop_duplicates("category").set_index("category")["english"].to_dict())
    labels.update({c: c for c in set(e["category"]) - set(labels)})
    labels[UNATTRIBUTED_CATEGORY] = UNATTRIBUTED_CATEGORY
    data = breakdown(e)
    newest = data.groupby("region_id")["year"].transform("max")
    current = data[data["year"] == newest]
    older = data[data["year"] < newest]
    current = with_gaps(current, {}, [int(current["year"].max())])
    timeline = with_gaps(older, None, sorted(int(y) for y in older["year"].unique()))
    return current, timeline, labels, families(e)


def main() -> int:
    current, timeline, labels, fams = build()
    write(current, labels, schema.PROCESSED_DIR / "europa_euned_national.csv", SOURCE_ID, fams)
    write(timeline, labels, schema.PROCESSED_DIR / "europa_euned_national_timeline.csv", TIMELINE_SOURCE_ID, fams)
    return 0


if __name__ == "__main__":
    sys.exit(main())
