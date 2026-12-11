r"""Italy: how the provinces and regions of an older ISTAT table relate to today's NUTS 2024 regions.

Shared by the ISTAT timeline transforms (transform_istat_rcs_timeline.py, transform_istat_census2001_timeline.py,
transform_istat_italy_seriestoriche_timeline.py) and by build_istat_historic_config.py, which writes
config/historic_units/it.yaml (user decision 2026-12-10, "either it covers the whole country or nothing", hybrid
option).

Inputs, all official downloads:
  * the municipalities of the older table, with their ISTAT codes as published (the first three digits are the code
    of the province they then belonged to) and their population in the same table;
  * ISTAT's list of administrative changes since 1991 (SITUAS report 129, `situas_variazioni_comuni.json`);
  * the Eurostat LAU 2024 - NUTS 2024 correspondence (data/boundaries/LAU2024.nuts2024.csv).

Each published municipality is followed forward through the changes (changes of province, renumbering, extinctions
into another municipality, new municipalities carved out of it) up to the LAU 2024 reference date, which gives the
LAU 2024 units its territory lies in today and so their NUTS 3 / NUTS 2 regions. A published province (or region,
the union of the provinces whose people mostly live in it today) is then:
  plain   every one of its municipalities lies in its NUTS 2024 region and no municipality of another unit does;
  note    the difference (people of the municipalities that left plus those that joined, counted in the same table)
          is under 1 % of the unit's people: drawn on today's region with a territory note
          (config/territory_notes/it.yaml), which the transforms check is there;
  union   its municipalities fill exactly several NUTS 2024 regions and nothing else (old Milano = Milano + Monza e
          della Brianza): a historic unit made of those regions;
  lau     anything else (a real redraw): a historic unit made of the LAU 2024 units its municipalities became.
Changes of a piece of territory between two existing municipalities (CE/AQ) do not move a municipality and are not
followed; the only one between two provinces since 1991 (Posada / Budoni, 2011) lies inside one historic unit.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

import schema

LAU_DATE = "2024-01-01"
NAME_CHANGE = "CD"
THRESHOLD = 0.01
HIST_VERSION = "ITHIST"
HIST_CONFIG = schema.ROOT / "config" / "historic_units" / "it.yaml"
NOTES_CONFIG = schema.ROOT / "config" / "territory_notes" / "it.yaml"


def load_changes(path: Path) -> pd.DataFrame:
    js = json.loads(path.read_text(encoding="utf-8"))
    df = pd.DataFrame(js["body"])
    df["date"] = df["DATA_INIZIO_AMMINISTRATIVA"].str[:10]
    df["type"] = df["DESC_COD_VARIAZIONE"].str.split("-").str[0]
    return df[df["type"] != NAME_CHANGE].copy()


def lau_table() -> pd.DataFrame:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("IT_")].copy()
    lau["muni"] = lau["lau_id"].str[3:]
    lau["prov"] = lau["muni"].str[:3]
    if lau.groupby("prov")["nuts3"].nunique().max() != 1 or lau.groupby("nuts3")["prov"].nunique().max() != 1:
        raise ValueError("ISTAT provinces are not one NUTS 3 unit each")
    return lau


def descendants(codes, start: str, ch: pd.DataFrame, lau_codes: set[str]) -> dict[str, frozenset[str]]:
    """{municipality code valid on `start`: LAU 2024 codes its territory lies in}, following ch chronologically
    over start <= date < LAU_DATE (LAU 2024 predates the changes of 1 January 2024). Changes of province,
    renumbering, extinction: the code is replaced; a new municipality carved out of it: added."""
    w = ch[(ch["date"] >= start) & (ch["date"] < LAU_DATE) & ch["type"].isin(["AP", "RN", "ES", "CECS"])]
    state = {c: {c} for c in codes}
    for _, g in w.sort_values("date").groupby("date", sort=True):
        repl: dict[str, set[str]] = {}
        add: dict[str, set[str]] = {}
        for t, a, b in zip(g["type"], g["PRO_COM_T"], g["PRO_COM_T_REL"]):
            (add if t == "CECS" else repl).setdefault(a, set()).add(b)
        for c, cur in state.items():
            nxt = set()
            for x in cur:
                nxt |= repl.get(x, {x})
                nxt |= add.get(x, set())
            state[c] = nxt
    bad = {c: s - lau_codes for c, s in state.items() if s - lau_codes}
    if bad:
        raise ValueError(f"municipalities not followed to LAU 2024: {dict(list(bad.items())[:10])}")
    return {c: frozenset(s) for c, s in state.items()}


@dataclass
class Unit:
    code: str                  # published code (province code, or the NUTS 2 code the region mostly lies in)
    level: str                 # NUTS3 | NUTS2
    kind: str                  # plain | note | union | lau
    target: str                # today's NUTS 2024 region it is drawn on (plain / note) or mostly lies in
    share: float               # people of the municipalities that left or joined / people of the unit
    munis: list[str]           # published municipality codes
    nuts: list[str] = field(default_factory=list)       # union: NUTS 2024 members
    lau: list[str] = field(default_factory=list)        # lau: LAU 2024 members (IT_xxxxxx)
    left: list[str] = field(default_factory=list)       # municipalities that left (published codes)
    joined: list[str] = field(default_factory=list)     # municipalities of other units that are in `target` today


def classify(munis: pd.DataFrame, desc: dict[str, frozenset[str]], lau: pd.DataFrame) -> dict[str, list[Unit]]:
    """munis: columns muni (published code), prov (published province code), pop.  -> {"NUTS3": [...], "NUTS2": [...]}"""
    lau_n3 = dict(zip(lau["muni"], lau["nuts3"]))
    prov_n3 = lau.drop_duplicates("prov").set_index("prov")["nuts3"].to_dict()
    m = munis.copy()
    m["n3"] = [frozenset(lau_n3[x] for x in desc[c]) for c in m["muni"]]
    m["n2"] = [frozenset(x[:4] for x in s) for s in m["n3"]]
    # a municipality is "in" a region when all of its territory is; split municipalities are in none
    m["one3"] = [next(iter(s)) if len(s) == 1 else None for s in m["n3"]]
    m["one2"] = [next(iter(s)) if len(s) == 1 else None for s in m["n2"]]
    pop_n3 = m.dropna(subset=["one3"]).groupby(["prov", "one3"])["pop"].sum()
    # target NUTS 3 of a province: its code today, else the NUTS 3 most of its people live in today
    target3 = {p: prov_n3.get(p) or pop_n3.loc[p].idxmax() for p in m["prov"].unique()}
    pop_n2 = m.dropna(subset=["one2"]).groupby(["prov", "one2"])["pop"].sum()
    prov_reg = {p: pop_n2.loc[p].idxmax() for p in m["prov"].unique()}
    m["reg"] = m["prov"].map(prov_reg)
    out = {}
    for level, key, col, target in (("NUTS3", "prov", "one3", target3),
                                    ("NUTS2", "reg", "one2", {r: r for r in prov_reg.values()})):
        units = []
        for u, g in m.groupby(key):
            t = target[u]
            left = g[g[col] != t]
            others = m[m[key] != u]
            joined = others[others[col] == t]
            share = (left["pop"].sum() + joined["pop"].sum()) / g["pop"].sum()
            members = sorted({x for s in g["n3" if level == "NUTS3" else "n2"] for x in s})
            unit = Unit(code=u, level=level, kind="plain", target=t, share=float(share), munis=sorted(g["muni"]),
                        left=sorted(left["muni"]), joined=sorted(joined["muni"]))
            if len(left) == 0 and len(joined) == 0:
                pass
            elif share < THRESHOLD:
                unit.kind = "note"
            elif (level == "NUTS3" and g[col].notna().all()
                  and not others[col].isin(members).any() and others["n3"].map(lambda s: not (s & set(members))).all()):
                unit.kind, unit.nuts = "union", members
            else:
                mine = {x for c in g["muni"] for x in desc[c]}
                theirs = {x for c in others["muni"] for x in desc[c]}
                if mine & theirs:
                    raise ValueError(f"{level} {u}: LAU 2024 units shared with other units: {sorted(mine & theirs)}")
                unit.kind, unit.lau = "lau", sorted(f"IT_{x}" for x in mine)
            units.append(unit)
        out[level] = units
    return out


def hist_id(unit: Unit) -> str:
    return f"IT-HIST-{unit.code}"   # province code (NUTS3) or the NUTS 2 code (regions)


def load_hist() -> dict[str, dict]:
    """{unit id: config entry (with resolved `members`)} from config/historic_units/it.yaml."""
    cfg = yaml.safe_load(HIST_CONFIG.read_text(encoding="utf-8"))
    out = {}
    for u in cfg["units"]:
        if "nuts2024" in u:
            members = sorted(u["nuts2024"])
        else:
            df = pd.read_csv(schema.ROOT / u["lau2024_csv"], dtype=str)
            members = sorted(df.loc[df["unit_id"] == u["id"], "lau_id"])
        out[u["id"]] = {**u, "members": members}
    return out


def region_for(unit: Unit, hist: dict[str, dict]) -> tuple[str, str]:
    """(region_id, boundary_version) the unit's figures are written on; historic units must match the config."""
    if unit.kind in ("plain", "note"):
        return unit.target, "NUTS2024"
    uid = hist_id(unit)
    want = unit.nuts if unit.kind == "union" else unit.lau
    if uid not in hist or hist[uid]["members"] != want or hist[uid]["level"] != unit.level:
        raise ValueError(f"{uid}: not in {HIST_CONFIG.name} with these members; run build_istat_historic_config.py")
    return uid, HIST_VERSION


def load_notes() -> list[dict]:
    if not NOTES_CONFIG.is_file():
        return []
    return yaml.safe_load(NOTES_CONFIG.read_text(encoding="utf-8")) or []


def check_notes(source_id: str, needed: dict[str, set[int]]) -> None:
    """Every (region, year) drawn with a small territorial difference has a note in config/territory_notes/it.yaml."""
    notes = [n for n in load_notes() if n["source"] == source_id]
    missing = {r: sorted(y for y in ys if not any(r in n["regions"] and n["from"] <= y <= n["to"] for n in notes))
               for r, ys in needed.items()}
    missing = {r: ys for r, ys in missing.items() if ys}
    if missing:
        raise ValueError(f"{source_id}: territory notes missing in {NOTES_CONFIG.name}: {missing}")


def describe(unit: Unit, names: dict[str, str]) -> str:
    """Readable summary of a unit's difference (for the console, to write the notes)."""
    f = lambda cs: ", ".join(f"{names.get(c, c)} ({c})" for c in cs)
    return (f"{unit.level} {unit.code} -> {unit.target} [{unit.kind}] share {unit.share:.4%}"
            + (f"; left: {f(unit.left)}" if unit.left else "") + (f"; joined: {f(unit.joined)}" if unit.joined else ""))
