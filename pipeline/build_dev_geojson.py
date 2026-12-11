r"""Build the development GeoJSON used by the web UI while PMTiles are unavailable.

Joins the geometry of an area's level with every mode of that level from data/processed/
and writes web/public/dev/<area>_<level>.geojson (git-ignored; regenerate with this script), then its vector tiles
and properties file (build_dev_tiles.py, needs Docker), which the web reads.

Areas (see web/src/areas.ts):
  us       counties / states (ACS, ASARB)
  canada   census divisions / provinces and territories / Canada (StatCan Census Profiles 2001-2021)
  uk       local authorities (LAD April 2023) / ITL1 regions / nations (ONS England & Wales, NRS, NISRA)
  europe   NUTS3 / NUTS2 / country (Eurostat Census 2021 hub + national censuses and
           registers) and municipalities (LAU 2024 plus the derived boundaries of merged
           municipalities and the Kosovo municipalities)

Every national source file covers the whole geometry and marks the regions outside its
country as `no data`. Several national sources are merged into one property per mode:
for each region the source with data wins; two sources with data for the same region and
mode is an error (nothing is ever mixed or estimated).

National variables that also exist in the Eurostat hub (country of birth, citizenship by
country) get their own mode key "<layer>__<variable>__national": they come from different
sources and years, so they are separate map modes (Paradox style), never merged with the
Eurostat ones.

The Eurostat hub tables use NUTS 2021 (their own classification, never recoded: R1) while the
national sources use NUTS 2024, so the European NUTS levels carry both geometries. Those
alternatives overlap: the collection gets `default_version` and `mode_versions`
({mode key: boundary_version}) and the web draws only the features of the current mode's
version (web/src/versions.ts). A mode with data in both versions of a level is an error.

The municipal level only keeps the municipalities that have data in some mode (Europe has
~98 000 LAU). Every level is simplified (~100 m) as a coverage, so neighbours keep sharing
their borders with no slivers (pipeline/simplify.py; R3), and rounded to 3 decimals (shared
vertices round identically, so no gaps open). This is for development only: the real tiles
come from build_tiles.py, simplified per zoom level by tippecanoe.

World background (target `world_admin0`, R4): the Natural Earth admin-0 countries that no data
layer draws, each with `coverage` = "not_covered" (outside the United States, Canada and Europe)
or "no_data" (covered, no data layer yet), following config/world_coverage.yaml.

Europe is the continent, not the EU (R5): of the NUTS countries only partly in Europe (Turkey) only
the regions listed in config/world_coverage.yaml `nuts_partial` are drawn (Eastern Thrace; Istanbul as
"no data"). The Vatican, San Marino, Andorra and Monaco are holes in the NUTS geometry (Gibraltar, Jersey and Guernsey are outside NUTS): the Vatican comes from the world
background (not covered); Andorra (parishes), San Marino, Monaco, Gibraltar and Jersey (one unit each) are drawn by the ADM1 level.

Usage:
  .venv\Scripts\python.exe pipeline/build_dev_geojson.py [us_county canada_census_division uk_ITL1 europe_LAU world_admin0 ...]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from build_tiles import mode_properties  # noqa: E402
import build_dev_tiles  # noqa: E402
from simplify import simplify_features  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
BOUNDARIES = ROOT / "data" / "boundaries"
OUT_DIR = ROOT / "web" / "public" / "dev"
# Total population of the regions (Phase 0c F2): separate tables, not in the common long format.
POPULATION_DIR = PROCESSED / "population"
# Population of the same reference date as a foreign-only table (user decision 2026-12-07): its uncovered people are
# shown as this population minus the people counted (web/src/population.ts populationFor).
POPULATION_MATCH_DIR = PROCESSED / "population_matched"

NON_EUROPE = ("eeuu_", "canada_", "uk_")
EUROSTAT_PREFIX = "europa_eurostat_cens_"   # the Eurostat census hub tables (NUTS 2021); other Eurostat tables are national-level sources
# Variables published both by the Eurostat hub and by national sources.
EUROSTAT_VARIABLES = {"country_of_birth", "citizenship_country"}
NATIONAL_SUFFIX = "__national"

# area -> level -> list of (geometry file, boundary_version or None = any).
# A level with several geometry files (municipalities) keeps, from each file, only the
# features whose boundary version has data.
AREAS: dict[str, dict] = {
    "us": {
        "files": lambda p: p.name.startswith("eeuu_"),
        # nation: the United States as one unit (50 states + DC) with the national figures the Census Bureau / ASARB
        # publish, never a sum of states (transform_boundaries_us.py, transform_acs.py).
        "levels": {"county": [("CB2024_county.geojson", None)], "state": [("CB2024_state.geojson", None)],
                   "nation": [("CB2024_nation.geojson", None)]},
    },
    "canada": {
        "files": lambda p: p.name.startswith("canada_"),
        "levels": {"census_division": [("CA2021_census_division.geojson", None)],
                   "province": [("CA2021_province.geojson", None)],
                   "country": [("CA2021_country.geojson", None)]},
    },
    "uk": {
        "files": lambda p: p.name.startswith("uk_"),
        "levels": {
            # + the 21 English two-tier counties (derived units over their districts, drawn only where they have
            # figures: DfE school census, QUESTIONS.md Q85)
            "local_authority": [("UKLAD2023.geojson", None), ("UKCTY2023.geojson", None)],
            "ITL1": [("UKITL2021.geojson", None)],
            # England, Wales, Scotland, Northern Ireland, each with its own source (QUESTIONS.md Q122, uk_nation.py)
            "nation": [("UKCTRY2023.geojson", None)],
        },
    },
    "europe": {
        "files": lambda p: not p.name.startswith(NON_EUROPE),
        "levels": {
            # The whole Faroe Islands (FOADM2026, union of the sýslur) carry the national register (Q69) and Moldova's
            # enumerated territory (MDADM2024) and Georgia's (GEADM2024) the 2024 census country of birth and
            # citizenship, and Armenia as one unit (AMADM2024) the ILCS 2024 country of birth (Q70); all are drawn with the countries in every mode (COMPLEMENTARY_VERSIONS).
            # Russia (RUADM2017: the drawn part as one unit with the whole Federation's census lines, user request
            # 2026-12-07), Belarus (BYADM2019) and Greenland (GLADM2026) as one unit, like those three, carry the national lines of
            # their censuses/register, so that every country outside NUTS is one unit at the Countries level.
            "NUTS0": [("NUTS2024.geojson", "NUTS2024"), ("NUTS2021.geojson", "NUTS2021"),
                      ("FOADM2026.geojson", "FOADM2026"), ("MDADM2024.geojson", "MDADM2024"),
                      ("GEADM2024.geojson", "GEADM2024"), ("AMADM2024.geojson", "AMADM2024"),
                      ("BYADM2019.geojson", "BYADM2019"), ("GLADM2026.geojson", "GLADM2026"),
                      ("RUADM2017.geojson", "RUADM2017"),
                      # Ukraine and Andorra as one unit each (user request 2026-12-10), their national lines only.
                      ("UAADM2017.geojson", "UAADM2017"), ("ADADM2007.geojson", "ADADM2007")],
            "NUTS2": [("NUTS2024.geojson", "NUTS2024"), ("NUTS2021.geojson", "NUTS2021")],
            # Germany: the Kreise the foreigners' register publishes only together (Q65 = B), derived unions drawn over
            # the Kreise only in the modes they have figures for (COMPLEMENTARY_VERSIONS).
            # Portugal: the 18 districts and 11 islands of INE's historical census series (1991 census, year 2000 of the
            # timeline), derived from the parishes and drawn over the NUTS 3 regions only where they have figures.
            # Estonia: the 15 counties (maakonnad, EHAK 2017) of Statistics Estonia's census and register tables, drawn
            # over Estonia's 5 NUTS 3 regions in the modes they have figures for.
            "NUTS3": [("NUTS2024.geojson", "NUTS2024"), ("NUTS2021.geojson", "NUTS2021"),
                      ("DEAZR2025.geojson", "DEAZR2025"), ("PTDIS2024.geojson", "PTDIS2024"),
                      ("EHAK2017.geojson", "EHAK2017")],
            "LAU": [
                ("LAU2024.geojson", "LAU2024"),
                ("LVMERGE2025.geojson", "LVMERGE2025"),
                ("FIMERGE2026.geojson", "FIMERGE2026"),
                ("CHMERGE2025.geojson", "CHMERGE2025"),
                ("ATMERGE2026.geojson", "ATMERGE2026"),
                ("XKMUN2017.geojson", "XKMUN2017"),
                # Cyprus districts of the 2021 census (CYSTAT), dissolved from the LAU 2024 communities.
                ("CYDIST2021.geojson", "CYDIST2021"),
                # Georgia self-governed cities and municipalities of the 2024 census (OCHA COD-AB admin 2, 2017 mergers
                # dissolved), drawn over the Georgia regions of the ADM1 level.
                ("GEMUN2019.geojson", "GEMUN2019"),
                # Portugal's concelhos (308 municipalities), dissolved from the LAU 2024 civil parishes (Q105.1): drawn
                # instead of their parishes only in the modes INE publishes by municipality (web/src/unified.ts,
                # `components`).
                ("PTCON2024.geojson", "PTCON2024"),
            ],
            # First-level regions of European countries outside NUTS (Belarus and Ukraine oblasts, Moldova raioane:
            # geoBoundaries; Georgia regions and Armenia marzes: official geometry via OCHA COD-AB; Greenland municipalities:
            # geoBoundaries; Andorra parishes: geoBoundaries; San Marino as one unit: geoBoundaries ADM0; Faroe Islands sýslur: OpenStreetMap; Monaco as one unit: geoBoundaries ADM0; Gibraltar as one unit: geoBoundaries ADM0; Jersey as one unit: Natural Earth; Bailiwick of Guernsey split into Guernsey, Alderney and Sark: geoBoundaries ADM0; Saint-Pierre-et-Miquelon (France, outside NUTS) as one unit: geoBoundaries ADM0; federal subjects of European Russia up to
            # the Urals: geoBoundaries ADM1, the rest of Russia stays "not covered" in the world background).
            "ADM1": [("BYOBL2005.geojson", "BYOBL2005"), ("UAOBL2017.geojson", "UAOBL2017"),
                     ("MDRAI2020.geojson", "MDRAI2020"), ("GEADM2019.geojson", "GEADM2019"),
                     ("AMADM2023.geojson", "AMADM2023"), ("GLMUN2018.geojson", "GLMUN2018"),
                     ("ADPAR2007.geojson", "ADPAR2007"), ("SMADM2017.geojson", "SMADM2017"),
                     ("FOSYS2026.geojson", "FOSYS2026"), ("MCADM2017.geojson", "MCADM2017"),
                     ("GIADM2021.geojson", "GIADM2021"),
                     ("JENE511.geojson", "JENE511"),
                     ("GGISL2021.geojson", "GGISL2021"), ("IMADM2021.geojson", "IMADM2021"),
                     ("PMADM2022.geojson", "PMADM2022"),
                     ("RUSUBJ2017.geojson", "RUSUBJ2017")],
        },
    },
}
# Historic units (pipeline/build_historic_units.py, user decision 2026-12-10): per country, the published units that
# no longer match a NUTS 2024 region (e.g. Mazowieckie, split into PL91/PL92), rebuilt from today's official polygons
# and drawn over the NUTS 2 / NUTS 3 regions they cover only while they have the newest figures (web/src/unified.ts).
HISTORIC_VERSIONS = sorted(p.stem for p in BOUNDARIES.glob("*HIST.geojson"))
for _level in ("NUTS2", "NUTS3"):
    AREAS["europe"]["levels"][_level] += [(f"{v}.geojson", v) for v in HISTORIC_VERSIONS]

# Data levels shown together with a geometry level (Kosovo and Georgia municipalities and Cyprus districts sit with the LAU; Belarus and Ukraine
# oblasts, Moldova raioane, Georgia regions, Armenia marzes, Greenland municipalities, Andorra parishes and the Guernsey islands form the ADM1 level, drawn under every Detail option because those countries
# have no other level).
LEVEL_ALIASES = {("europe", "LAU"): {"LAU", "municipality", "district"},
                 ("europe", "NUTS3"): {"NUTS3", "county"},   # Estonia's counties (EHAK2017)
                 ("europe", "ADM1"): {"ADM1", "oblast", "raion", "region", "marz", "kommune", "parish", "country", "island",
                                     "subject"}}
# Levels whose geometry files are alternative versions of the same regions (they overlap):
# every feature is kept and the web picks one version per mode. In the other multi-file
# levels the files are complementary and regions without data are dropped.
OVERLAPPING = {("europe", "NUTS0"), ("europe", "NUTS2"), ("europe", "NUTS3")}
# Files of an overlapping level that complete every version instead of being one (regions outside NUTS): their
# features carry no `boundary_version` property, so the web draws them in every mode, and their rows do not count
# for `mode_versions`.
COMPLEMENTARY_VERSIONS = {"FOADM2026", "MDADM2024", "GEADM2024", "AMADM2024", "BYADM2019", "GLADM2026", "RUADM2017",
                          "UAADM2017", "ADADM2007",
                          "DEAZR2025", "PTDIS2024", "EHAK2017", *HISTORIC_VERSIONS}
# Countries drawn by another area or level (GISCO NUTS 2021 still includes the United Kingdom; NUTS 2024 has
# Ukraine only as a NUTS 0 polygon without data, which would cover its oblasts of the ADM1 level).
EXCLUDED_COUNTRIES = {("europe", "NUTS2021"): {"UK"}, ("europe", "NUTS2024"): {"UA"}}
# Boundary versions whose explicit `no data` regions are drawn (first-level units of countries drawn only by the
# ADM1 level: Moldova's Left Bank of the Dniester and Bender, Georgia's Abkhazia and Tskhinvali region, not enumerated
# by their 2014 censuses; Cyprus's areas without 2021 census figures, drawn over the NUTS 3 region; Alderney and Sark,
# outside the Guernsey Electronic Census figures).
KEEP_NO_DATA_VERSIONS = {"BYOBL2005", "UAOBL2017", "MDRAI2020", "GEADM2019", "CYDIST2021", "GGISL2021"}
WORLD_COVERAGE = ROOT / "config" / "world_coverage.yaml"
# Countries without regions at a level, shown there with their next coarser level (geometry and data of that level,
# never split): Bosnia and Herzegovina has no NUTS 3, so its three entities (NUTS 2, BHAS 2013) also fill the NUTS 3
# level, under which the municipalities level draws too (U4).
# Entries are region-code prefixes: a 2-letter country code fills a country that has no regions at the level; a
# longer prefix (a NUTS 2 code) replaces that region's own finer units at the level, because its newest figures
# exist only for the whole of it: Spain's Balearic (ES53) and Canary Islands (ES70) are NUTS 3 islands, but the
# INE register (ECP 2026) is published by province and community, never by island (QUESTIONS.md Q58).
FILL_DOWN = {("europe", "NUTS3"): [("NUTS2", {"BA", "ES53", "ES70"})]}


# Official units finer than a NUTS level and drawn over it (complementary files): each NUTS region of that country
# lists the finer units lying inside it as `components`, so the web does not draw the NUTS region with "no data" over
# finer units that have figures (web/src/unified.ts). Membership is geometric (a unit's representative point inside the
# NUTS polygon); no figure is derived from it. Estonia: counties (EHAK 2017) inside the 5 NUTS 3 regions.
FINER_INSIDE = {"NUTS3": ("EHAK2017.geojson", "EE")}


def add_finer_components(feats: list[dict], finer_file: str, country: str) -> None:
    from shapely.geometry import shape
    finer = json.loads((BOUNDARIES / finer_file).read_text(encoding="utf-8"))["features"]
    points = [(str(f["properties"]["region_id"]), shape(f["geometry"]).representative_point()) for f in finer]
    for f in feats:
        if f["properties"].get("country") != country:
            continue
        poly = shape(f["geometry"])
        inside = [rid for rid, pt in points if poly.contains(pt)]
        if inside:
            f["properties"]["components"] = inside


def _has_prefix(region_id: str, prefixes: set[str]) -> bool:
    return any(str(region_id).startswith(p) for p in prefixes)


def replaced_prefixes(rules: list[tuple[str, set[str]]]) -> set[str]:
    """Region prefixes whose finer units are replaced by the coarser region (longer than a country code)."""
    return {p for _, prefixes in rules for p in prefixes if len(p) > 2}


def nuts_partial() -> dict[str, dict]:
    """Countries only partly in Europe (R5): {NUTS country: {"keep": [...], "force_no_data": [...]}}."""
    import yaml

    return yaml.safe_load(WORLD_COVERAGE.read_text(encoding="utf-8")).get("nuts_partial", {}) or {}


def apply_nuts_partial(feats: list[dict], data: pd.DataFrame, partial: dict[str, dict]) -> tuple[list[dict], pd.DataFrame]:
    """Drop the NUTS regions of partly covered countries outside `keep`, and the data of `force_no_data`
    regions (drawn as "no data": figures for a whole province are never shown on part of it)."""
    keep = {c: set(v.get("keep", [])) for c, v in partial.items()}
    out = []
    for f in feats:
        props = f["properties"]
        country = props.get("country") or str(props["region_id"])[:2]
        if country in keep and str(props["region_id"]) not in keep[country]:
            continue
        out.append(f)
    forced = {r for v in partial.values() for r in v.get("force_no_data", [])}
    if forced:
        data = data[~data["region_id"].astype(str).isin(forced)]
    return out, data


# Coverage simplification tolerance in degrees (~100 m); coarser for country-sized regions.
DEV_TOLERANCE = 0.001
DEV_TOLERANCE_BY_LEVEL = {"NUTS0": 0.003, "state": 0.002, "census_division": 0.003, "province": 0.002, "country": 0.003, "nation": 0.002}
# Islets smaller than this (square degrees, ~0.03 km2 at 60 N) are not drawn in development.
DEV_MIN_PART_AREA = 1e-5


def _round(coords, nd=3):
    if isinstance(coords[0], (int, float)):
        return [round(c, nd) for c in coords]
    return [_round(c, nd) for c in coords]


def hide_sources(df: pd.DataFrame, hidden: set[str], shown: dict[str, set[str]] | None = None) -> pd.DataFrame:
    """Rows of hidden sources become one `no data` row per (region, mode): the regions stay drawn, without figures.
    `shown`: variables of a hidden source that stay drawn (config/hidden_sources.yaml `shown_variables`)."""
    mask = df["source_id"].astype(str).isin(hidden)
    for sid, variables in (shown or {}).items():
        mask &= ~((df["source_id"].astype(str) == sid) & df["variable"].astype(str).isin(variables))
    if not mask.any():
        return df
    keys = ["region_id", "level", "boundary_version", "year", "layer", "variable", "source_id"]
    gone = df.loc[mask, keys].drop_duplicates(["region_id", "boundary_version", "layer", "variable", "source_id"])
    gone = gone.assign(category=schema.NO_DATA_CATEGORY, value=None, share=None)[schema.COLUMNS]
    return schema.coerce(pd.concat([df[~mask], gone], ignore_index=True))


# Memory (2026-12-03: europe_LAU reached ~16 GB): the ~28 million European rows are held with their text columns as
# pandas categoricals (one small integer code per cell instead of one Python string object), each processed file is
# read only at the level being built, and the breakdowns are built and written one mode at a time.
CATEGORICAL = ["region_id", "level", "boundary_version", "layer", "variable", "category", "source_id"]
# Rows given to build_tiles.mode_properties at once (whole regions only): bounds its per-row Python objects.
PAYLOAD_BATCH_ROWS = 500_000


def _read_level(path: Path, levels: set[str]) -> pd.DataFrame:
    """Rows of one processed file at the given levels. Parquet rows are filtered while reading, so a large
    timeline file never sits in memory whole."""
    if path.suffix == ".parquet":
        return schema.coerce(pd.read_parquet(path, columns=schema.COLUMNS, filters=[("level", "in", sorted(levels))]))
    df = schema.read_table(path)
    return df[df["level"].isin(levels)].copy()


def _concat(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Concatenate frames keeping the CATEGORICAL columns categorical: every frame gets the same (sorted) categories,
    so pandas neither falls back to Python objects nor changes any value."""
    frames = [f for f in frames if len(f)]
    if not frames:
        return pd.DataFrame(columns=schema.COLUMNS)
    for col in CATEGORICAL:
        for i, f in enumerate(frames):
            if not isinstance(f[col].dtype, pd.CategoricalDtype):
                frames[i] = f = f.assign(**{col: f[col].astype("category")})
        cats = sorted(set().union(*(f[col].cat.categories for f in frames)))
        for i, f in enumerate(frames):
            frames[i] = f.assign(**{col: f[col].cat.set_categories(cats)})
    return pd.concat(frames, ignore_index=True)


def _prefix_mask(s: pd.Series, prefixes: set[str]) -> np.ndarray:
    """Rows whose region code starts with one of `prefixes` (evaluated once per distinct code)."""
    codes, uniques = pd.factorize(s.astype(str) if not isinstance(s.dtype, pd.CategoricalDtype) else s)
    lut = np.array([_has_prefix(u, prefixes) for u in uniques] + [False], dtype=bool)
    return lut[codes]  # code -1 (missing) -> the trailing False


def load_level_data(area: str, level: str) -> pd.DataFrame:
    """All rows of an area's sources at a level, with national/Eurostat keys separated."""
    levels = LEVEL_ALIASES.get((area, level), {level})
    hidden, shown = schema.hidden_sources(), schema.shown_variables()
    frames = []
    for path in sorted(PROCESSED.glob("*")):
        if path.suffix not in (".csv", ".parquet") or not AREAS[area]["files"](path):
            continue
        df = _read_level(path, levels)
        if df.empty:
            continue
        df = hide_sources(df, hidden, shown)
        if area == "europe" and not path.name.startswith(EUROSTAT_PREFIX):
            clash = df["variable"].isin(EUROSTAT_VARIABLES)
            df.loc[clash, "variable"] = df.loc[clash, "variable"] + NATIONAL_SUFFIX
        frames.append(df.astype({c: "category" for c in CATEGORICAL}))
        del df
    return _concat(frames)


def merge_sources(df: pd.DataFrame) -> pd.DataFrame:
    """One source per (boundary, region, layer, variable, year): drop `no data` rows when another
    source has data for that region, mode and year; fail if two sources have data. Different years of a
    mode stay apart (the newest is drawn, the older ones feed the timeline: build_tiles.mode_properties)."""
    if df.empty:
        return df
    keys = ["boundary_version", "region_id", "layer", "variable", "year"]
    nodata = (df["category"] == schema.NO_DATA_CATEGORY).fillna(False).to_numpy(dtype=bool)
    per_source = (pd.Series(nodata, index=df.index, name="_nodata")
                  .groupby([df[k] for k in keys + ["source_id"]], observed=True).all().reset_index())
    with_data = per_source[~per_source["_nodata"]]
    dup = with_data.groupby(keys, observed=True)["source_id"].nunique()
    dup = dup[dup > 1]
    if not dup.empty:
        raise ValueError(f"several sources with data for the same region and mode: {dup.head(10).to_dict()}")
    del per_source, with_data, dup
    # Whether some source has data for the row's (region, mode, year), without copying or merging the frame: a source
    # has data when not all its rows are `no data`; rows with a missing key never match (as in a merge on the keys).
    source_group = df.groupby(keys + ["source_id"], observed=True, sort=False, dropna=False).ngroup().to_numpy()
    source_has = np.bincount(source_group, weights=~nodata)[source_group] > 0
    del source_group
    key_group = df.groupby(keys, observed=True, sort=False, dropna=False).ngroup().to_numpy()
    has = np.bincount(key_group, weights=source_has)[key_group] > 0
    del key_group, source_has
    has &= ~df[keys].isna().any(axis=1).to_numpy()
    df = df[~(has & nodata)]
    # Several sources all without data: keep a single `no data` marker.
    return df.drop_duplicates(subset=keys + ["category"], keep="first")


def regions_with_data(df: pd.DataFrame) -> set[tuple[str, str]]:
    """Regions kept in a multi-file level: those with data in some mode, plus every region of the
    KEEP_NO_DATA_VERSIONS (whose country the world background no longer draws, so an explicit
    `no data` region such as Transnistria must stay as a grey hatched feature)."""
    real = df.loc[(df["category"] != schema.NO_DATA_CATEGORY)
                  | df["boundary_version"].isin(KEEP_NO_DATA_VERSIONS),
                  ["boundary_version", "region_id"]].drop_duplicates()
    return set(zip(real["boundary_version"].astype(str), real["region_id"].astype(str)))


def mode_versions(df: pd.DataFrame) -> dict[str, str]:
    """{mode key: boundary_version with data}; error if a mode has data in two versions."""
    real = df[df["category"] != schema.NO_DATA_CATEGORY]
    out: dict[str, str] = {}
    for (layer, var), g in real.groupby(["layer", "variable"], observed=True):
        versions = sorted(set(g["boundary_version"].astype(str)))
        if len(versions) > 1:
            raise ValueError(f"mode {layer}__{var} has data in several boundary versions: {versions}")
        out[f"{layer}__{var}"] = versions[0]
    return out


def fill_down(area: str, level: str) -> tuple[pd.DataFrame, list[tuple[str, set[str]]]]:
    """Data rows of the coarser levels shown at this level (FILL_DOWN), and the (level, countries) pairs."""
    rules = FILL_DOWN.get((area, level), [])
    frames = []
    for src_level, prefixes in rules:
        df = load_level_data(area, src_level)
        frames.append(df[_prefix_mask(df["region_id"], prefixes)])
    return _concat(frames), rules


def build_level(area: str, level: str) -> Path:
    data = load_level_data(area, level)
    extra, fill_rules = fill_down(area, level)
    replaced = replaced_prefixes(fill_rules)
    if replaced:
        data = data[~_prefix_mask(data["region_id"], replaced)]
    if not extra.empty:
        data = _concat([data, extra])
    del extra
    geoms = AREAS[area]["levels"][level]
    multi = len(geoms) > 1
    overlapping = (area, level) in OVERLAPPING
    keep = None
    if multi and not overlapping:
        # Drop the (many) regions without data in any mode before merging: they are not drawn.
        keep = regions_with_data(data)
        pairs = pd.MultiIndex.from_arrays([data["boundary_version"], data["region_id"]])
        data = data[pairs.isin(keep)]
        del pairs
    data = merge_sources(data)
    versions = (mode_versions(data[~data["boundary_version"].isin(COMPLEMENTARY_VERSIONS)])
                if overlapping else None)
    parts = []  # (features of one geometry file, its data rows)
    for file, version in geoms:
        geometry = json.loads((BOUNDARIES / file).read_text(encoding="utf-8"))
        levels = LEVEL_ALIASES.get((area, level), {level})
        feats = [
            f for f in geometry["features"]
            if (f["properties"].get("level", level) in levels
                and not _has_prefix(f["properties"].get("region_id", ""), replaced))
            or any(f["properties"].get("level") == src and _has_prefix(f["properties"].get("region_id", ""), cc)
                   for src, cc in fill_rules)
        ]
        del geometry  # the features not drawn are freed before the next file is read
        if version is not None and version.startswith("NUTS") and level in FINER_INSIDE:
            add_finer_components(feats, *FINER_INSIDE[level])
        part = data
        if version is not None:
            part = data[data["boundary_version"] == version]
            if keep is not None:
                feats = [f for f in feats if (version, str(f["properties"]["region_id"])) in keep]
            excluded = EXCLUDED_COUNTRIES.get((area, version), set())
            feats = [f for f in feats if f["properties"].get("country") not in excluded]
            if version.startswith("NUTS"):
                feats, part = apply_nuts_partial(feats, part, nuts_partial())
            if overlapping:
                for f in feats:
                    if version in COMPLEMENTARY_VERSIONS:
                        # The population lookup needs the version, which the overlapping level drops here.
                        attach_population([f], cached_population())
                        attach_population_match([f])
                        f["properties"].pop("boundary_version", None)
                    else:
                        f["properties"]["boundary_version"] = version
        parts.append((feats, part))
    del data
    # One coverage per simplification: each version of an overlapping level on its own; the
    # complementary files of a level (LAU + merged municipalities + Kosovo) together, so their
    # common borders are simplified once.
    tolerance = DEV_TOLERANCE_BY_LEVEL.get(level, DEV_TOLERANCE)
    groups = [feats for feats, _ in parts] if overlapping else [[f for feats, _ in parts for f in feats]]
    for group in groups:
        simplify_features(group, tolerance, DEV_MIN_PART_AREA)
    del groups
    # The features as build_tiles.build_geojson makes them (copied properties), each file's data rows kept beside
    # its span of features; the breakdowns are added and written mode by mode (write_level_modes).
    features = []
    spans = []
    for feats, part in parts:
        start = len(features)
        for f in feats:
            f["geometry"]["coordinates"] = _round(f["geometry"]["coordinates"])
            features.append({"type": "Feature", "geometry": f["geometry"], "properties": dict(f.get("properties") or {})})
        spans.append((start, len(features), part))
    del parts, feats, part
    attach_population(features)
    attach_population_match(features)
    out = OUT_DIR / f"{area}_{level}.geojson"
    out.parent.mkdir(parents=True, exist_ok=True)
    modes = write_level_modes(features, spans, OUT_DIR / f"{area}_{level}")
    del spans
    gj = {"type": "FeatureCollection", "features": features}
    if overlapping:
        gj["default_version"] = geoms[0][1]
        gj["mode_versions"] = versions
    gj["modes"] = modes
    gj["history"] = history_keys(OUT_DIR / f"{area}_{level}")
    out.write_text(json.dumps(gj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{out} ({len(features)} features, {out.stat().st_size / 1e6:.1f} MB + {len(gj['modes'])} mode files)")
    return out


# Population files of the European collection (Eurostat), replaced region by region by a national file with the
# same boundary version (e.g. Destatis on 31 Dec 2025, the date of Germany's register of foreigners, user request
# 2026-11-26): the national statistic is the newer one.
POPULATION_FALLBACK_PREFIX = "europa_"


def load_population(folder: Path = POPULATION_DIR) -> dict[tuple[str, str], list]:
    """(boundary_version, region_id) -> [population, year, source_id] from data/processed/population/*.csv (F2).

    National files win over the Eurostat ones (POPULATION_FALLBACK_PREFIX); two files of the same kind giving the
    same region is an error."""
    out: dict[tuple[str, str], list] = {}
    national: set[tuple[str, str]] = set()
    if not folder.is_dir():
        return out
    files = sorted(folder.glob("*.csv"), key=lambda f: (not f.name.startswith(POPULATION_FALLBACK_PREFIX), f.name))
    for f in files:
        fallback = f.name.startswith(POPULATION_FALLBACK_PREFIX)
        df = pd.read_csv(f, dtype={"region_id": str, "boundary_version": str, "source_id": str})
        for r in df.itertuples():
            key = (r.boundary_version, r.region_id)
            if key in out and (fallback or key in national):
                raise SystemExit(f"{f.name}: population of {key} given twice")
            if not fallback:
                national.add(key)
            out[key] = [int(r.population), int(r.year), r.source_id]
    return add_derived_sums(add_same_boundary(out))


# Derived units drawn because a source publishes several official regions only together (DEAZR2025: German Kreise
# the register of foreigners groups, Q65 = B): boundary version -> (geometry file, version of its `components`).
# Their population is the sum of the official populations of exactly those components (user correction
# 2026-11-30: Kassel and the Saarland showed shares among foreigners because they had no population).
DERIVED_POPULATION = {"DEAZR2025": ("DEAZR2025.geojson", "NUTS2024"),
                      "UKCTY2023": ("UKCTY2023.geojson", "UKLAD2023")}   # English two-tier counties (Q85)
SUMMED = "sum"  # 4th element: the web says the total is the sum of the component regions


def add_derived_sums(population: dict[tuple[str, str], list], folder: Path = BOUNDARIES) -> dict:
    """Population of each derived unit = sum of its components' populations, only when every component has one from
    the same source and year (never mixed, never estimated); a population given for the unit itself wins."""
    for version, (file, comp_version) in DERIVED_POPULATION.items():
        path = folder / file
        if not path.is_file():
            continue
        for f in json.loads(path.read_text(encoding="utf-8"))["features"]:
            p = f["properties"]
            key, comps = (version, str(p["region_id"])), p.get("components")
            if key in population or not isinstance(comps, list) or not comps:
                continue
            parts = [population.get((comp_version, str(c))) for c in comps]
            if any(x is None for x in parts) or len({(x[1], x[2]) for x in parts}) != 1:
                continue
            population[key] = [sum(x[0] for x in parts), parts[0][1], parts[0][2], SUMMED]
    return population


_POPULATION: dict | None = None


def cached_population() -> dict[tuple[str, str], list]:
    global _POPULATION
    if _POPULATION is None:
        _POPULATION = load_population()
    return _POPULATION


SAME_BOUNDARY = BOUNDARIES / "NUTS2021_same_as_NUTS2024.csv"


def add_same_boundary(population: dict[tuple[str, str], list], path: Path = SAME_BOUNDARY) -> dict:
    """QUESTIONS.md Q59 = A: a NUTS 2024 population also on the NUTS 2021 region with the same code when Eurostat's list
    of changes says it is the same territory (pipeline/nuts_same_boundary.py). The copy carries a 4th element
    "NUTS2024" so the web says where the figure comes from; a population given for NUTS 2021 itself wins."""
    if not path.is_file():
        return population
    same = pd.read_csv(path, dtype=str)
    for rid in same["region_id"]:
        src = population.get(("NUTS2024", rid))
        if src is not None and ("NUTS2021", rid) not in population:
            population[("NUTS2021", rid)] = [*src[:3], "NUTS2024"]
    return population


def attach_population(features: list[dict], population: dict[tuple[str, str], list] | None = None) -> int:
    """Add `population` = [total, year, source_id] to the features whose boundary version and code match (F2, Q58.3).

    Only an exact (boundary_version, region_id) match: a total published for another classification is never
    carried over, even under the same code. Returns the number of features that got a population."""
    population = cached_population() if population is None else population
    n = 0
    for f in features:
        p = f["properties"]
        pop = population.get((str(p.get("boundary_version")), str(p.get("region_id"))))
        if pop is not None:
            p["population"] = pop
            n += 1
    return n


_MATCH: dict | None = None


def load_population_match(folder: Path | None = None) -> dict[tuple[str, str], list]:
    """(boundary_version, region_id) -> [[population, year, source_id, for_source], ...] from
    data/processed/population_matched/*.csv (one entry per foreign-only table and year: the newest year and the
    older years of the timeline); the same table and year twice for a region is an error."""
    global _MATCH
    if folder is None and _MATCH is not None:
        return _MATCH
    out: dict[tuple[str, str], list] = {}
    d = folder or POPULATION_MATCH_DIR
    for f in sorted(d.glob("*.csv")) if d.is_dir() else []:
        df = pd.read_csv(f, dtype={"region_id": str, "boundary_version": str, "source_id": str, "for_source": str})
        for r in df.itertuples():
            key = (r.boundary_version, r.region_id)
            entries = out.setdefault(key, [])
            if any(e[1] == int(r.year) and e[3] == r.for_source for e in entries):
                raise SystemExit(f"{f.name}: same-date population of {key} {r.for_source} {r.year} given twice")
            entries.append([int(r.population), int(r.year), r.source_id, r.for_source])
    if folder is None:
        _MATCH = out
    return out


def attach_population_match(features: list[dict], match: dict[tuple[str, str], list] | None = None) -> int:
    """Add `population_match` = [[total, year, source_id, for_source], ...] where the boundary version and code
    match."""
    match = load_population_match() if match is None else match
    n = 0
    for f in features:
        p = f["properties"]
        m = match.get((str(p.get("boundary_version")), str(p.get("region_id"))))
        if m is not None:
            p["population_match"] = m
            n += 1
    return n


def is_mode_key(key: str) -> bool:
    return "__" in key


SHARE_SCALE = 1_000_000  # shares travel as integer millionths (6 decimals)


def _js_round(x: float) -> int:
    """JavaScript's Math.round (floor(x + 0.5)): the web must re-derive exactly the same millionths."""
    return math.floor(x + 0.5)


def _count(v):
    """Integral counts without the '.0' (JSON size); other values as they are."""
    return int(v) if isinstance(v, float) and v.is_integer() else v


def encode_mode(payloads: list[str | None]) -> dict:
    """Compact form of one mode's breakdowns, aligned with the features (R6; format v2, 2026-11-28).

    Category names and source ids are stored once in `names` / `sources`. Each row is:
      null                                    no breakdown for this feature
      [year, source]                          "no data"
      [year, source, [name, count, ...]]      shares = count / sum of the row's counts, in millionths
      [year, source, [name, millionths, count, ...], 1]   shares as published (when they are not that)
    The web app (devdata.ts, decodeMode) turns it back into the payloads build_tiles.mode_properties makes, with the
    shares rounded to 6 decimals for transport (as in format v1): a row only drops its shares when re-deriving them
    from its counts gives exactly the same millionths, so no figure changes.
    """
    names: dict[str, int] = {}
    sources: dict[str, int] = {}
    rows: list = []
    for raw in payloads:
        if raw is None:
            rows.append(None)
            continue
        p = json.loads(raw)
        src = sources.setdefault(p["source_id"], len(sources))
        if p.get("nodata"):
            rows.append([p["year"], src])
            continue
        cats = p.get("cats", [])
        idx = [names.setdefault(cat, len(names)) for cat, _, _ in cats]
        # round(share, 6) first: exactly the 6-decimal shares of format v1 (round(share * 1e6) can differ on halves).
        millionths = [round(round(share, 6) * SHARE_SCALE) for _, share, _ in cats]
        values = [v for _, _, v in cats]
        total = 0.0
        derivable = bool(cats) and all(isinstance(v, (int, float)) for v in values)
        if derivable:
            for v in values:
                total += v
            derivable = total > 0 and all(_js_round(v / total * SHARE_SCALE) == m for v, m in zip(values, millionths))
        if derivable:
            rows.append([p["year"], src, [x for i, v in zip(idx, values) for x in (i, _count(v))]])
        else:
            rows.append([p["year"], src, [x for i, m, v in zip(idx, millionths, values) for x in (i, m, _count(v))], 1])
    return {"v": 2, "names": list(names), "sources": list(sources), "rows": rows}


HISTORY_SUFFIX = ".history"


def write_mode_files(features: list[dict], folder: Path) -> list[str]:
    """Move every mode breakdown out of the features into `<folder>/<mode>.json` (loaded on demand).

    Older years (the payloads' "history", timeline Q84) go to `<folder>/<mode>.history.json`, fetched only when
    the timeline is opened: the same encoding over the flat list of older payloads, with `features` = the feature
    index of each row. Returns the mode keys; `history_keys(folder)` lists the ones with older years.
    """
    keys = sorted({k for f in features for k in f["properties"] if is_mode_key(k)})
    _clear_mode_files(folder)
    for key in keys:
        _write_mode(folder, key, [f["properties"].pop(key, None) for f in features])
    return keys


def _clear_mode_files(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.json"):
        old.unlink()


def _dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _write_mode(folder: Path, key: str, payloads: list[str | None]) -> None:
    """Write one mode's file (and its older-years file) from its payloads, aligned with the features."""
    older: list[str] = []
    index: list[int] = []
    for i, raw in enumerate(payloads):
        if raw is None:
            continue
        p = json.loads(raw)
        history = p.pop("history", None)
        if not history:
            continue
        payloads[i] = _dumps(p)
        for h in history:
            older.append(_dumps(h))
            index.append(i)
    (folder / f"{key}.json").write_text(_dumps(encode_mode(payloads)), encoding="utf-8")
    del payloads
    if older:
        enc = encode_mode(older)
        del older
        enc["features"] = index
        (folder / f"{key}{HISTORY_SUFFIX}.json").write_text(_dumps(enc), encoding="utf-8")


def _region_batches(df: pd.DataFrame, max_rows: int = PAYLOAD_BATCH_ROWS):
    """Split rows into batches of whole regions (row order kept within each region)."""
    if len(df) <= max_rows:
        yield df
        return
    n = -(-len(df) // max_rows)
    codes = pd.factorize(df["region_id"])[0] % n
    for b in range(n):
        yield df[codes == b]


def write_level_modes(features: list[dict], spans: list[tuple[int, int, pd.DataFrame]], folder: Path) -> list[str]:
    """Same files as build_tiles.build_geojson followed by write_mode_files, built one mode at a time.

    `spans` = (first feature, end, data rows) per geometry file: those features get their breakdowns from those
    rows only (build_geojson per file). Only one mode's breakdowns are in memory at once, and
    build_tiles.mode_properties gets at most PAYLOAD_BATCH_ROWS rows (whole regions) per call."""
    groups = []  # per span: (start, end, its rows of drawn regions, {mode key: row positions})
    for start, end, part in spans:
        rids = {str(features[i]["properties"].get("region_id")) for i in range(start, end)}
        part = part[part["region_id"].isin(rids)]
        index = part.groupby(["layer", "variable"], observed=True, sort=False).indices
        groups.append((start, end, part, {f"{layer}__{var}": pos for (layer, var), pos in index.items()}))
    del spans
    # Geometry properties named like a mode would also be moved out (as write_mode_files does).
    keys = sorted({k for _, _, _, idx in groups for k in idx} | {k for f in features for k in f["properties"]
                                                                  if is_mode_key(k)})
    _clear_mode_files(folder)
    for key in keys:
        payloads: list[str | None] = [f["properties"].pop(key, None) for f in features]
        for start, end, part, idx in groups:
            if key not in idx:
                continue
            by_region: dict[str, str] = {}
            for batch in _region_batches(part.iloc[idx[key]]):
                for rid, modes in mode_properties(batch).items():
                    if key in modes:
                        by_region[rid] = _dumps(modes[key])
            for i in range(start, end):
                raw = by_region.get(str(features[i]["properties"].get("region_id")))
                if raw is not None:
                    payloads[i] = raw
            del by_region
        _write_mode(folder, key, payloads)
    return keys


def history_keys(folder: Path) -> list[str]:
    """Mode keys with an older-years file in `folder` (written by write_mode_files)."""
    return sorted(p.name[: -len(HISTORY_SUFFIX + ".json")] for p in folder.glob(f"*{HISTORY_SUFFIX}.json"))


NATURAL_EARTH_ZIP = ROOT / "data" / "raw" / "world" / "natural_earth_admin0" / "ne_10m_admin_0_countries.zip"
# The background is coarser (~1 km) and drops islets below ~1 km2: it only frames the covered area.
WORLD_TOLERANCE = 0.01
WORLD_MIN_PART_AREA = 1e-4


def drawn_iso2(cfg: dict) -> set[str]:
    """ISO alpha-2 codes of the countries drawn by a data layer (NUTS countries + drawn_iso2)."""
    codes = set(cfg.get("drawn_iso2", []))
    rename = cfg.get("nuts_to_iso2", {})
    for version in ("NUTS2024", "NUTS2021"):
        cat = pd.read_csv(BOUNDARIES / f"{version}.regions.csv", dtype=str)
        for rid in cat.loc[cat["level"] == "NUTS0", "region_id"]:
            codes.add(rename.get(rid, rid))
    return codes


def coverage_class(adm0: str, iso2: str, continent: str, cfg: dict, drawn: set[str]) -> str:
    """"drawn", "no_data" or "not_covered" for one Natural Earth country (see world_coverage.yaml)."""
    if adm0 in cfg.get("excluded", []) or adm0 in cfg.get("partial", []):
        return "not_covered"
    covered = continent == "Europe" or adm0 in cfg.get("extra_covered", [])
    if not covered:
        return "not_covered"
    return "drawn" if iso2 in drawn else "no_data"


def build_world() -> Path:
    import geopandas as gpd
    import yaml

    cfg = yaml.safe_load(WORLD_COVERAGE.read_text(encoding="utf-8"))
    drawn = drawn_iso2(cfg)
    ne = gpd.read_file(NATURAL_EARTH_ZIP)
    features = []
    for row in ne.itertuples():
        cls = coverage_class(row.ADM0_A3, row.ISO_A2_EH, row.CONTINENT, cfg, drawn)
        if cls == "drawn":
            continue
        features.append({
            "type": "Feature",
            "geometry": row.geometry.__geo_interface__,
            "properties": {"adm0": row.ADM0_A3, "name": row.NAME_EN, "coverage": cls},
        })
    simplify_features(features, WORLD_TOLERANCE, WORLD_MIN_PART_AREA)
    for f in features:
        f["geometry"]["coordinates"] = _round(f["geometry"]["coordinates"])
    gj = {"type": "FeatureCollection", "features": features}
    out = OUT_DIR / "world_admin0.geojson"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(gj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    n_nodata = sum(f["properties"]["coverage"] == "no_data" for f in features)
    print(f"{out} ({len(features)} countries, {n_nodata} covered without data, {out.stat().st_size / 1e6:.1f} MB)")
    return out


LAKES_DIR = ROOT / "data" / "raw" / "world" / "natural_earth_lakes"
LAKES_FILES = ["ne_10m_lakes.zip", "ne_10m_lakes_europe.zip", "ne_10m_lakes_north_america.zip"]
# Finer than the world background: lake shores sit next to the detailed region borders.
LAKES_TOLERANCE = 0.002
LAKES_MIN_PART_AREA = 1e-5


# Smallest enclosed water body taken from the gaps between countries, in square degrees (the Caspian is about 40).
INLAND_SEA_MIN_AREA = 0.5


def inland_seas() -> list[dict]:
    """Water enclosed by land that no lake file holds (the Caspian Sea): the holes of the union of every Natural Earth
    country. Without them the web only had the elevation tiles there, which disagree from tile to tile and drew the
    sea in blocks (user report 2026-12-10). Geometry only, no figures."""
    import geopandas as gpd
    from shapely.geometry import Polygon

    land = gpd.read_file(NATURAL_EARTH_ZIP).geometry.make_valid().union_all()
    parts = getattr(land, "geoms", [land])
    seas = []
    for part in parts:
        for ring in getattr(part, "interiors", []):
            hole = Polygon(ring)
            if hole.area >= INLAND_SEA_MIN_AREA:
                seas.append({"type": "Feature", "geometry": hole.__geo_interface__, "properties": {"name": ""}})
    return seas


def build_lakes() -> Path:
    """Natural Earth lakes (target `world_lakes`), drawn as water above the regions: statistical units include
    inland water (pipeline/download_natural_earth_lakes.py). Geometry only, no figures."""
    import geopandas as gpd

    features = []
    for name in LAKES_FILES:
        for row in gpd.read_file(LAKES_DIR / name).itertuples():
            if row.geometry is None or row.geometry.is_empty:
                continue
            features.append({
                "type": "Feature",
                "geometry": row.geometry.__geo_interface__,
                "properties": {"name": getattr(row, "name", None) or ""},
            })
    features += inland_seas()
    simplify_features(features, LAKES_TOLERANCE, LAKES_MIN_PART_AREA)
    features = [f for f in features if f["geometry"] and f["geometry"].get("coordinates")]
    for f in features:
        f["geometry"]["coordinates"] = _round(f["geometry"]["coordinates"])
    out = OUT_DIR / "world_lakes.geojson"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False,
                              separators=(",", ":")), encoding="utf-8")
    print(f"{out} ({len(features)} lakes, {out.stat().st_size / 1e6:.1f} MB)")
    return out


# Country borders drawn above every level (target `world_borders`, user request 2026-11-29: "the borders of the
# countries must be discernible even when we are in a map mode that isn't the one from country"): each covered
# country's outline, dissolved from the coarsest level of its area (same official geometries as the regions).
# The United Kingdom is split into its four nations (each has its own colour in the nation palette).
BORDER_SOURCES = [
    # (dev GeoJSON, function feature properties -> border unit or None to skip)
    ("europe_NUTS0", lambda p: p.get("country") if p.get("boundary_version") == "NUTS2024" else None),
    ("europe_ADM1", lambda p: p.get("country")),
    ("uk_ITL1", lambda p: {"TLL": "UK-WLS", "TLM": "UK-SCT", "TLN": "UK-NIR"}.get(p["region_id"], "UK-ENG")),
    ("us_state", lambda p: "US"),
    ("canada_province", lambda p: "CA"),
]
BORDERS_TOLERANCE = 0.002


BORDER_SNAP = 0.02   # degrees (~2 km): neighbours from different sources (NUTS / national / Natural Earth) never align exactly


def build_borders() -> Path:
    """Land borders only: each unit's outline where it touches another unit or a world-background country (coasts are
    already visible against the water and made the file ~10 MB)."""
    import geopandas as gpd
    from shapely.geometry import box, mapping
    from shapely.ops import unary_union
    from shapely.strtree import STRtree

    units: dict[str, object] = {}
    for name, unit_of in BORDER_SOURCES:
        gdf = gpd.read_file(OUT_DIR / f"{name}.geojson")
        props = gdf.drop(columns="geometry").to_dict("records")
        gdf["unit"] = [unit_of(pr) for pr in props]
        gdf = gdf[gdf["unit"].notna()]
        gdf["geometry"] = gdf.geometry.buffer(0)
        for unit, geom in gdf.dissolve(by="unit").geometry.items():
            units[unit] = geom
    # Countries of the world background (not covered / covered without data) count as neighbours too
    world = gpd.read_file(OUT_DIR / "world_admin0.geojson")
    others = [g.buffer(0) for g in world.geometry if g is not None]
    names = list(units)
    geoms = [units[n] for n in names] + others
    # Neighbours are only a mask: simplified (~1 km) and buffered coarsely, which keeps the job to seconds.
    masks = [g.simplify(0.01) for g in geoms]
    tree = STRtree(masks)
    features = []
    for i, unit in enumerate(names):
        geom = units[unit]
        minx, miny, maxx, maxy = geom.bounds
        near = [j for j in tree.query(box(minx - BORDER_SNAP, miny - BORDER_SNAP, maxx + BORDER_SNAP, maxy + BORDER_SNAP))
                if j != i and masks[j].distance(masks[i]) <= BORDER_SNAP]
        if not near:
            continue
        neighbours = unary_union([masks[j].buffer(BORDER_SNAP, resolution=2) for j in near])
        line = geom.boundary.intersection(neighbours)
        if line.is_empty:
            continue
        line = line.simplify(BORDERS_TOLERANCE, preserve_topology=False)
        features.append({"type": "Feature", "geometry": json.loads(json.dumps(mapping(line))), "properties": {"unit": unit}})
    for f in features:
        f["geometry"]["coordinates"] = _round(f["geometry"]["coordinates"]) if "coordinates" in f["geometry"] else None
    features = [f for f in features if f["geometry"].get("coordinates")]
    out = OUT_DIR / "world_borders.geojson"
    out.write_text(json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":")), encoding="utf-8")
    print(f"{out} ({len(features)} countries, {out.stat().st_size / 1e6:.1f} MB)")
    return out


def main(argv: list[str]) -> int:
    targets = argv or [f"{a}_{lvl}" for a, cfg in AREAS.items() for lvl in cfg["levels"]] + ["world_admin0", "world_lakes", "world_borders"]
    for target in targets:
        if target == "world_admin0":
            build_world()
            continue
        if target == "world_lakes":
            build_lakes()
            continue
        if target == "world_borders":
            build_borders()
            continue
        area, level = target.split("_", 1)
        build_level(area, level)
        # The web draws the level from vector tiles + a properties file (R6 performance, build_dev_tiles.py).
        build_dev_tiles.build(target)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
