r"""Germany: follow the municipalities of an older date to the LAU 2024 municipalities (31 Dec 2023).

Used by pipeline/build_germany_historic_units.py (user decision 2026-12-10, hybrid rule) to rebuild the territory of
the Kreise of an older date from today's municipalities and to measure how many people a boundary change moved.

Inputs (official, downloaded):
  - the Gemeindeverzeichnis of 31 Dec <year> (data/raw/deutschland/destatis_gv_population_match/3112<year>_Auszug_GV.xlsx,
    and .../destatis_gv_population/31122023_Auszug_GV.xlsx): the municipalities of that date with their population;
  - the yearly territorial change files 2001-2023 (data/raw/deutschland/destatis_gebietsaenderungen/, download script
    download_destatis_gebietsaenderungen.py): one row per municipality affected, with the type of change
    (1 dissolution, 2 partial transfer, 3 key change, 4 renaming), the population moved and the effective dates.

Method: every municipality of the start date carries its population, labelled with its Kreis (the first 5 digits of
its key). The changes after the start date are applied in order of their legal effective date: a dissolved or
re-keyed municipality listed once hands all its labelled population to the receiving one; a municipality listed with
several pieces in one change (a partial transfer, where the part it keeps is listed as old -> old, or a dissolution
into several municipalities) hands each receiver the share published for its piece (its "Einwohner" over the sum of
the pieces; pieces without any inhabitants: by area), label by label. The result is, for every municipality of 31 Dec 2023, the people of the start date
it holds from each old Kreis: exact for whole municipalities, and the published figures of the moved pieces for the
partial transfers (pieces without inhabitants move no people; their area is not used).
"""
from __future__ import annotations

import datetime as dt
import functools
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

GV_DIRS = [schema.RAW_DIR / "deutschland" / "destatis_gv_population_match",
           schema.RAW_DIR / "deutschland" / "destatis_gv_population"]
CHANGES = schema.RAW_DIR / "deutschland" / "destatis_gebietsaenderungen"


def gv_municipalities(year: int) -> dict[str, int]:
    """{8-digit key: population} of the Gemeindeverzeichnis of 31 Dec <year> (record type 60; areas outside any
    Kreis, without inhabitants, left out)."""
    path = next((d / f"3112{year}_Auszug_GV.xlsx" for d in GV_DIRS if (d / f"3112{year}_Auszug_GV.xlsx").is_file()),
                None)
    if path is None:
        raise FileNotFoundError(f"Gemeindeverzeichnis 31.12.{year}")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.worksheets[1]
    out = {}
    for r in ws.iter_rows(values_only=True):
        if str(r[0]) != "60":
            continue
        ags = f"{r[2]}{r[3]}{r[4]}{r[6]}"
        pop = int(float(r[9] or 0))
        if str(r[4]).strip("0") == "" and str(r[5]) == "9999":     # outside the Kreise (condominium, coast)
            if pop:
                raise ValueError(f"{path.name}: inhabited area outside the Kreise")
            continue
        if len(ags) != 8:
            raise ValueError(f"{path.name}: key {ags!r}")
        out[ags] = pop
    wb.close()
    return out


def _date(v) -> dt.date:
    if isinstance(v, (dt.datetime, pd.Timestamp)):
        return v.date() if hasattr(v, "date") else v
    if isinstance(v, dt.date):
        return v
    return dt.datetime.strptime(str(v).strip(), "%d.%m.%Y").date()


@functools.lru_cache(maxsize=1)
def _changes() -> pd.DataFrame:
    """Municipality rows of every change file: change id, old key, type, population moved, new key, legal date."""
    rows = []
    for path in sorted(CHANGES.glob("*.xlsx")):
        for name, df in pd.read_excel(path, sheet_name=None, header=None, dtype=object).items():
            if df.shape[1] < 13:
                continue
            g = df[df[1].astype(str).str.strip() == "Gemeinde"]
            for r in g.itertuples(index=False):
                old, new = r[3], r[9]
                if pd.isna(old) and (pd.isna(r[7]) or float(r[7]) == 0):
                    continue      # a new unit without inhabitants (2004: the German-Luxembourg condominium,
                    #               2012: the coastal waters of Mecklenburg-Vorpommern)
                if pd.isna(old) or pd.isna(new):
                    raise ValueError(f"{path.name}: municipality row without key: {list(r)}")
                rows.append(dict(change=f"{path.stem}/{r[0]}", old=str(old).strip().zfill(8),
                                 kind=str(r[5]).strip(), pop=0 if pd.isna(r[7]) else int(float(r[7])),
                                 area=0.0 if pd.isna(r[6]) else float(r[6]),
                                 new=str(new).strip().zfill(8), date=_date(r[11]), file=path.stem))
    out = pd.DataFrame(rows)
    out["kind"] = out["kind"].str.replace(".", ",").str.replace(" ", "")   # "2, 4" / "2.4" / "2,4": both types
    bad = {k for k in out["kind"] if not set(k.split(",")) <= {"1", "2", "3", "4"}}
    if bad:
        raise ValueError(f"unknown change types {bad}")
    return out


def changes() -> pd.DataFrame:
    return _changes().copy()


def follow(start_year: int, cutoff: dt.date | None = None, label=lambda ags: ags[:5]):
    """{municipality of 31 Dec 2023: {label of the start date: people}}, starting from the Gemeindeverzeichnis of
    31 Dec <start_year> after applying the changes with legal date <= cutoff (default: none), labelling then."""
    start = dt.date(start_year, 12, 31)
    gem = gv_municipalities(start_year)
    ch = changes()
    ch = ch[ch["date"] > start].sort_values(["date", "change"], kind="stable")
    comp: dict[str, dict[str, float]] = {}

    def apply(sub: pd.DataFrame) -> None:
        for _, c in sub.groupby(["date", "change"], sort=False):
            plan: dict[str, list[tuple[str, float]]] = {}
            for old, g in c.groupby("old", sort=False):
                if old not in comp:
                    if (g["new"] == old).all():
                        continue
                    raise ValueError(f"{g['change'].iloc[0]}: {old} not a municipality then")
                rows = list(zip(g["new"], g["pop"], g["area"]))
                rekey = [n for n, kind in zip(g["new"], g["kind"]) if "3" in kind and n != old]
                if rekey and len(rows) > 1:
                    # pieces given away and a new key for the rest (2011: Gutsbezirk Münsingen -> 08415971): the
                    # kept part (old -> old) goes to the new key
                    keep = [r for r, kind in zip(rows, g["kind"]) if not ("3" in kind and r[0] != old)]
                    rows = [(rekey[0] if r[0] == old else r[0], r[1], r[2]) for r in keep] or [(rekey[0], 0, 0.0)]
                if len(rows) == 1:
                    plan[old] = [(rows[0][0], 1.0)]
                    continue
                # several pieces (the kept part is listed as old -> old): shares of the published population of
                # the pieces, else of their area, else equal
                pops, areas = sum(r[1] for r in rows), sum(r[2] for r in rows)
                w = ([r[1] / pops for r in rows] if pops else [r[2] / areas for r in rows] if areas
                     else [1 / len(rows)] * len(rows))
                plan[old] = [(r[0], wi) for r, wi in zip(rows, w)]
            snapshot = {o: comp[o] for o in plan}
            for o in plan:
                comp[o] = {}
            for o, targets in plan.items():
                for n, f in targets:
                    acc = comp.setdefault(n, {})
                    for k, v in snapshot[o].items():
                        acc[k] = acc.get(k, 0.0) + v * f
            targets_all = {n for t in plan.values() for n, _ in t}
            for o in plan:
                if o not in targets_all:
                    del comp[o]

    if cutoff is not None:
        # first bring the municipalities to the cutoff date, unlabelled (carry their own key)
        comp = {a: {a: float(p)} for a, p in gem.items()}
        apply(ch[ch["date"] <= cutoff])
        totals = {a: sum(v.values()) for a, v in comp.items()}
        comp = {a: {label(a): totals[a]} for a in comp}
        ch = ch[ch["date"] > cutoff]
    else:
        comp = {a: {label(a): float(p)} for a, p in gem.items()}
    apply(ch)
    moved_total = sum(v for d in comp.values() for v in d.values())
    if abs(moved_total - sum(gem.values())) > 1:
        raise ValueError(f"people not conserved: {sum(gem.values())} -> {moved_total:.0f}")
    ref = gv_municipalities(2023)
    if set(comp) != set(ref):
        raise ValueError(f"chained municipalities differ from 31 Dec 2023: only chained "
                         f"{sorted(set(comp) - set(ref))[:10]}, only 2023 {sorted(set(ref) - set(comp))[:10]}")
    return {a: {k: max(v, 0.0) for k, v in d.items() if v > -1e-6} for a, d in comp.items()}


def assignment(comp: dict[str, dict[str, float]]) -> tuple[dict[str, str], dict[str, float], dict[str, float]]:
    """(municipality -> the old label holding most of its people (a municipality without people: its only label or
    the first), {old label: its people}, {old label: its people that end up in municipalities assigned to another
    label + other labels' people in the municipalities assigned to it})."""
    assign = {a: max(sorted(d), key=lambda k: d[k]) if d else "" for a, d in comp.items()}
    people: dict[str, float] = defaultdict(float)
    off: dict[str, float] = defaultdict(float)
    for a, d in comp.items():
        for k, v in d.items():
            people[k] += v
            if k != assign[a]:
                off[k] += v
                off[assign[a]] += v
    return assign, dict(people), dict(off)


def kreis_names(year: int) -> dict[str, str]:
    """{5-digit Kreis key: name} of the Gemeindeverzeichnis of 31 Dec <year> (record type 40)."""
    path = next((d / f"3112{year}_Auszug_GV.xlsx" for d in GV_DIRS if (d / f"3112{year}_Auszug_GV.xlsx").is_file()),
                None)
    if path is None:
        raise FileNotFoundError(f"Gemeindeverzeichnis 31.12.{year}")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {f"{r[2]}{r[3]}{r[4]}": str(r[7]).strip() for r in wb.worksheets[1].iter_rows(values_only=True)
           if str(r[0]) == "40"}
    wb.close()
    return out
