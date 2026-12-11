r"""Total population of Poland and its gminas at 31 December (GUS BDL variable 60641) for the F2 field.

Phase 0c, F2 (QUESTIONS.md Q58.3): tooltip and panel show the total population of each region from the most
recent official population statistic, as a separate field never mixed with the shares of the map modes. Eurostat
`demo_r_pjanaggr3` gives Poland's NUTS regions at 1 January 2025; the 2477 gminas (LAU 2024) had no population.
The BDL regions (unit level 3, "REGION <name>") and subregions (level 4, "PODREGION <name>") are the NUTS 2 and
NUTS 3 regions: matched by name with the NUTS 2024 catalogue (case ignored), one to one; the subregions must add up
exactly to their region (by the matched NUTS code) and the regions to Poland.

Source: GUS Local Data Bank, variable 60641 (actual place of residence, 31 December, total), newest year and the year
before, downloaded and versioned by pipeline/download_gus_bdl_population.py (data/raw/polska/gus_bdl_population/).

Geography: BDL gmina-level unit ids (12 digits) carry the voivodeship in digits 3-4, the powiat in 8-9, the gmina
number in 10-11 and the gmina type in 12 (1 urban, 2 rural, 3 urban-rural; 4/5 = town and rural parts of an
urban-rural gmina and 8 = Warsaw districts are sub-units and are skipped). GISCO LAU 2024 codes PL_<13 digits> carry
the same voivodeship, powiat and gmina number in digits 5-6, 10-11 and 12-13 (as in transform_gus_poland.py).
Checks and exclusions:
  - the gminas (types 1-3) add up exactly to Poland;
  - a gmina that changed type (e.g. rural -> urban-rural with town rights) appears under two unit ids, one per
    year: they are joined into one series;
  - names must match the LAU name, except the listed renames (BDL's "M.st.Warszawa od 2002", "Wałbrzych od 2013";
    Bratian and Redzikowo, the 2025 names of the rural gminas Nowe Miasto Lubawskie and Słupsk, same codes);
  - territorial changes after LAU 2024: a BDL gmina with no LAU 2024 unit is new and is not drawn; a gmina whose
    population changed by more than CHANGE between the two years (i.e. lost territory to a new gmina) is skipped,
    since its LAU 2024 polygon no longer matches the figure (nothing is reallocated). Every new gmina must have such
    a changed gmina in its powiat, or the script stops.
Poland (NUTS 0) gets the published total, newer than Eurostat; Mazowieckie voivodeship (BDL level 2) goes on its
historic unit PL-HIST-14 (user decision 2026-12-10). NUTS 2 and NUTS 3 keep Eurostat (BDL publishes them
under its own unit ids; gminas are never summed here).

Writes:
  data/processed/population/polska_gus_bdl_60641.csv   region_id, level, boundary_version, year, population, source_id

Usage:
  .venv\Scripts\python.exe pipeline/population_gus_poland.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "polska/gus_bdl_population"
RAW = schema.RAW_DIR / "polska" / "gus_bdl_population"
VARIABLE = 60641
GMINA_TYPES = {"1", "2", "3"}
CHANGE = 0.10   # relative change in one year that marks a territorial change
RENAMES = {"146501": ("M.st.Warszawa od 2002", "Warszawa"), "026501": ("Wałbrzych od 2013", "Wałbrzych"),
           "281205": ("Bratian", "Nowe Miasto Lubawskie"), "221208": ("Redzikowo", "Słupsk")}
OUT = schema.PROCESSED_DIR / "population" / "polska_gus_bdl_60641.csv"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def values(unit: dict) -> dict[int, int]:
    return {int(v["year"]): int(v["val"]) for v in unit["values"] if v.get("val") is not None}


def read() -> tuple[int, int, list[dict]]:
    """(newest year, Poland's population that year, gmina-level units)."""
    meta = json.loads((RAW / f"{VARIABLE}.variable.json").read_text(encoding="utf-8"))
    year = max(meta["years"])
    (pl,) = json.loads((RAW / f"{VARIABLE}.level0.json").read_text(encoding="utf-8"))
    units = json.loads((RAW / f"{VARIABLE}.level6.json").read_text(encoding="utf-8"))
    return year, values(pl)[year], units


def nuts_rows(year: int, total: int, regions: list[dict], subregions: list[dict],
              nuts: pd.DataFrame) -> list[tuple]:
    """NUTS 2 and NUTS 3 rows from the BDL regions and subregions, matched by name."""
    out = []
    for level, units, prefix in (("NUTS2", regions, "REGION "), ("NUTS3", subregions, "PODREGION ")):
        cat = nuts[(nuts["level"] == level) & nuts["region_id"].str.startswith("PL")]
        by_name = {n.strip().casefold(): r for r, n in zip(cat["region_id"], cat["name"])}
        got = {}
        for u in units:
            if not u["name"].startswith(prefix):
                raise SystemExit(f"unexpected {level} unit name {u['name']!r}")
            rid = by_name.get(u["name"][len(prefix):].strip().casefold())
            if rid is None or rid in got:
                raise SystemExit(f"{u['name']!r} not matched to one {level} region")
            got[rid] = values(u)[year]
        if set(got) != set(cat["region_id"]):
            raise SystemExit(f"{level}: BDL units and NUTS 2024 differ: {set(got) ^ set(cat['region_id'])}")
        out.append(got)
    n2, n3 = out
    if sum(n2.values()) != total:
        raise SystemExit("regions do not add up to Poland")
    for r, v in n2.items():
        if sum(x for k, x in n3.items() if k[:4] == r) != v:
            raise SystemExit(f"{r}: subregions do not add up to the region")
    return ([(r, "NUTS2", "NUTS2024", v) for r, v in sorted(n2.items())]
            + [(r, "NUTS3", "NUTS2024", v) for r, v in sorted(n3.items())])


def mazowieckie_row(year: int, regions: list[dict]) -> list[tuple]:
    """Mazowieckie voivodeship as published (BDL unit level 2) for its historic unit PL-HIST-14 (PLHIST, the union of
    PL91 and PL92: config/historic_units/pl.yaml). Checked against the two regions it is made of (both published)."""
    voivs = json.loads((RAW / f"{VARIABLE}.level2.json").read_text(encoding="utf-8"))
    (maz,) = [u for u in voivs if u["name"].strip().casefold() == "mazowieckie"]
    value = values(maz)[year]
    parts = [values(u)[year] for u in regions if u["name"].strip().casefold() in
             ("region warszawski stołeczny", "region mazowiecki regionalny")]
    if len(parts) != 2 or sum(parts) != value:
        raise SystemExit(f"Mazowieckie {value} != its two regions {parts}")
    return [("PL-HIST-14", "NUTS2", "PLHIST", value)]


def lau_keys(lau: dict[str, str]) -> dict[str, tuple[str, str]]:
    out: dict[str, tuple[str, str]] = {}
    for rid, name in lau.items():
        d = rid[3:]
        if len(d) != 13 or not d.isdigit():
            raise SystemExit(f"unexpected Polish LAU code {rid}")
        key = d[4:6] + d[9:11] + d[11:13]
        if key in out:
            raise SystemExit(f"LAU key {key} not unique")
        out[key] = (rid, name)
    return out


def build(year: int, total: int, units: list[dict], lau: dict[str, str],
          extra: list[tuple] = ()) -> tuple[pd.DataFrame, list[str]]:
    """Returns (rows, notes on the skipped gminas). lau: {LAU 2024 region_id: name} of Poland."""
    by_key = lau_keys(lau)
    gminas: dict[str, tuple[str, dict[int, int]]] = {}
    for u in units:
        uid = u["id"]
        if len(uid) != 12 or uid[11] not in GMINA_TYPES:
            continue
        key = uid[2:4] + uid[7:9] + uid[9:11]
        vals = values(u)
        if key in gminas:   # same gmina under a new type (e.g. rural -> urban-rural with town rights): one series
            name, old = gminas[key]
            if set(old) & set(vals):
                raise SystemExit(f"two gminas with key {key} in the same year")
            gminas[key] = (u["name"] if max(vals, default=0) > max(old, default=0) else name, {**old, **vals})
            continue
        gminas[key] = (u["name"], vals)
    if sum(v[year] for _, v in gminas.values()) != total:
        raise SystemExit(f"gminas {sum(v[year] for _, v in gminas.values())} != Poland {total}")
    new = sorted(set(gminas) - set(by_key))
    if set(by_key) - set(gminas):
        raise SystemExit(f"LAU 2024 gminas missing from BDL: {sorted(set(by_key) - set(gminas))}")
    changed = sorted(k for k in by_key if year - 1 in gminas[k][1]
                     and abs(gminas[k][1][year] / gminas[k][1][year - 1] - 1) > CHANGE)
    orphans = [k for k in new if not any(c[:4] == k[:4] for c in changed)]
    if orphans:
        raise SystemExit(f"new gminas without a changed gmina in their powiat: {orphans}")
    bad = []
    for key, (rid, lau_name) in by_key.items():
        name = gminas[key][0]
        if name != lau_name and RENAMES.get(key) != (name, lau_name):
            bad.append((key, name, lau_name))
    if bad:
        raise SystemExit(f"names differ: {bad}")
    rows = [("PL", "NUTS0", "NUTS2024", total), *extra]
    rows += [(by_key[k][0], "LAU", "LAU2024", gminas[k][1][year]) for k in by_key if k not in changed]
    notes = [f"new gmina {k} {gminas[k][0]} ({gminas[k][1][year]}), not in LAU 2024" for k in new]
    notes += [f"skipped {by_key[k][0]} {gminas[k][0]}: {gminas[k][1][year - 1]} -> {gminas[k][1][year]}"
              for k in changed]
    df = pd.DataFrame([{"region_id": rid, "level": lvl, "boundary_version": bv, "year": year,
                        "population": int(v), "source_id": SOURCE_ID} for rid, lvl, bv, v in rows],
                      columns=POP_COLUMNS)
    return df.sort_values(["boundary_version", "region_id"]).reset_index(drop=True), notes


def main() -> int:
    year, total, units = read()
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau = cat[cat["region_id"].str.startswith("PL_")].set_index("region_id")["name"].to_dict()
    level = {lv: json.loads((RAW / f"{VARIABLE}.level{lv}.json").read_text(encoding="utf-8")) for lv in (3, 4)}
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    extra = nuts_rows(year, total, level[3], level[4], nuts) + mazowieckie_row(year, level[3])
    out, notes = build(year, total, units, lau, extra)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {year}; Poland {total}")
    print("\n".join(notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
