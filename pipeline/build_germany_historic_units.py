r"""Germany: where to draw the figures published for the Kreise of an older date (user decision 2026-12-10, hybrid rule).

Several German sources publish Kreise (NUTS 3) as they were on their reference date; since then Kreise were merged
(Mecklenburg-Vorpommern 2011, Göttingen + Osterode am Harz 2016, Eisenach into the Wartburgkreis 2021) or
municipalities moved between Kreise (Thuringia 2018-2024, Bremen / Bremerhaven, Rhineland-Palatinate...). For every
Kreis of each reference date this script decides, from the official municipality changes (pipeline/germany_territory.py:
Gemeindeverzeichnis of the date + the Destatis territorial change files up to 31 Dec 2023 = LAU 2024):

  same    the Kreis holds the same people as one Kreis of today (NUTS 3 2024), both ways: the figure goes on it;
  small   the same, except that less than 1 % of the people of either Kreis lived in parts that moved: the figure goes
          on today's region with a territory note (config/territory_notes/de.yaml, written here);
  hist    otherwise: the figure goes on a historic unit (version DEHIST, config/historic_units/de.yaml, written here),
          drawn as the union of whole NUTS 3 2024 regions when its municipalities are exactly those, else as the union
          of the LAU 2024 municipalities that hold most of their people from it
          (data/boundaries/sources/de_hist_lau.csv). A Kreis of today that receives part of a historic unit never
          takes a 'same'/'small' figure of the same date (it is then a historic unit too), so units and today's regions
          with figures never overlap.
People are those of the reference date's Gemeindeverzeichnis (31 Dec of the year before the 2011 census, brought to
9 May 2011 by the changes up to that day), moved with the published population of each transferred piece; pieces
without inhabitants are not counted.

NUTS 2 (sums of Kreise, used by deutschland_zensus2011_timeline): each NUTS 2 2024 region gets the Kreise of the date
whose people lie mostly in it; the people outside / from outside are written in de_hist_nuts2.csv (0: exact, under 1 %:
territory note, else no figure).

Writes  config/historic_units/de.yaml, data/boundaries/sources/de_hist_lau.csv, data/boundaries/sources/de_hist_kreise.csv
        (year, kreis, name, kind, region_id, level, boundary_version, people, people_off, nuts2),
        data/boundaries/sources/de_hist_nuts2.csv (year, nuts2, people, people_off),
        data/boundaries/sources/de_hist_today.csv (year, kreis, nuts3, people: people of today's Kreise on that date),
        config/territory_notes/de.yaml
Then run  .venv\Scripts\python.exe pipeline/build_historic_units.py de

Usage:  .venv\Scripts\python.exe pipeline/build_germany_historic_units.py
"""
from __future__ import annotations

import datetime as dt
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import germany_territory as gt  # noqa: E402
import schema  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SMALL = 0.01
VERSION = "DEHIST"
# reference year of the figures -> (Gemeindeverzeichnis year, cutoff of the changes applied before labelling, sources)
DATES = {
    2000: (2000, None, ["deutschland/regionalstatistik_citizenship_timeline"]),
    2011: (2010, dt.date(2011, 5, 9), ["deutschland/zensus2011_timeline"]),
    2015: (2015, None, ["deutschland/destatis_azr_timeline"]),
    2020: (2020, None, ["deutschland/destatis_azr_timeline"]),
}
NUTS2_SOURCES = {2011: ["deutschland/zensus2011_timeline"]}
# Kreise of the date not used because the source publishes today's Kreise recomputed for that date instead (the
# Regionaldatenbank for 31 Dec 2000: Brandenburg, Saxony, Saxony-Anhalt, Region Hannover; see
# transform_regionalstatistik_germany_citizenship_timeline.py): no unit, and they never turn a neighbour historic.
EXCLUDE = {2000: ("12", "14", "15", "03201", "03253")}
# Länder that NUTS 2024 splits into several NUTS 2 regions: drawn as one NUTS2-level unit where a source publishes
# only the Land (deutschland_destatis_azr_timeline 2005); members = the Land's NUTS 2 regions
LAND_UNITS = {"08": "Baden-Württemberg", "09": "Bayern", "03": "Niedersachsen", "05": "Nordrhein-Westfalen",
              "06": "Hessen", "07": "Rheinland-Pfalz", "14": "Sachsen"}
LAND_NUTS1 = {"08": "DE1", "09": "DE2", "03": "DE9", "05": "DEA", "06": "DE7", "07": "DEB", "14": "DED"}
OUT_UNITS = ROOT / "config" / "historic_units" / "de.yaml"
OUT_NOTES = ROOT / "config" / "territory_notes" / "de.yaml"
SRC_DIR = schema.BOUNDARIES_DIR / "sources"
OUT_LAU = SRC_DIR / "de_hist_lau.csv"
OUT_KREISE = SRC_DIR / "de_hist_kreise.csv"
OUT_NUTS2 = SRC_DIR / "de_hist_nuts2.csv"
OUT_TODAY = SRC_DIR / "de_hist_today.csv"


def kreis_nuts3() -> dict[str, str]:
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    corr = corr[corr["lau_id"].str.startswith("DE_")]
    k = corr.assign(k=corr["lau_id"].str[3:8]).drop_duplicates(["k", "nuts3"])
    if k["k"].duplicated().any() or k["nuts3"].duplicated().any():
        raise ValueError("Kreise and NUTS 3 2024 regions are not 1:1")
    return dict(zip(k["k"], k["nuts3"]))


def pct(x: float) -> str:
    return f"{100 * x:.2f} %" if x < 0.1 else f"{100 * x:.1f} %"


def classify(comp: dict[str, dict[str, float]], exclude: tuple[str, ...] = ()):
    """{old Kreis: (kind, today's Kreis or None, people, people off)}, assignment of the municipalities, matrix."""
    m: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for a, d in comp.items():
        for k, v in d.items():
            m[k][a[:5]] += v
    assign, people, off = gt.assignment(comp)
    today_people: dict[str, float] = defaultdict(float)
    for k, row in m.items():
        for t, v in row.items():
            today_people[t] += v
    out = {}
    for k, row in m.items():
        if k.startswith(exclude):
            continue
        t = max(sorted(row), key=lambda x: row[x])
        pk, pt = sum(row.values()), today_people[t]
        k_off, t_off = pk - row[t], pt - row[t]
        worst = max(k_off / pk if pk else 0, t_off / pt if pt else 0)
        if k_off < 0.5 and t_off < 0.5:
            out[k] = ("same", t, pk, 0.0)
        elif worst < SMALL:
            out[k] = ("small", t, pk, max(k_off, t_off))
        else:
            out[k] = ("hist", None, pk, off.get(k, 0.0))
    # a today's Kreis that receives municipalities of a historic unit takes no 'same'/'small' figure
    while True:
        hist_kreise = {a[:5] for a, k in assign.items() if out.get(k, ("",))[0] == "hist"}
        demote = [k for k, v in out.items() if v[0] != "hist" and v[1] in hist_kreise]
        if not demote:
            break
        for k in demote:
            out[k] = ("hist", None, out[k][2], off.get(k, 0.0))
    return out, assign, m


def main() -> int:
    k2n = kreis_nuts3()
    today_names = gt.kreis_names(2023)
    lau_ids = set(pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str)["region_id"])
    by_today: dict[str, set[str]] = defaultdict(set)
    for a in gt.gv_municipalities(2023):
        by_today[a[:5]].add(a)

    units, lau_rows, kreis_rows, nuts2_rows, today_rows, notes = [], [], [], [], [], []
    seen: dict[tuple, str] = {}        # (old Kreis, members) -> unit id (a unit shared by several dates)
    unit_years: dict[str, list[int]] = defaultdict(list)
    for year, (gv_year, cutoff, sources) in DATES.items():
        comp = gt.follow(gv_year, cutoff)
        names = gt.kreis_names(gv_year)
        cls, assign, m = classify(comp, EXCLUDE.get(year, ()))
        n2_of = {k: k2n[max(sorted(row), key=lambda x: row[x])][:4] for k, row in m.items()}
        tp: dict[str, float] = defaultdict(float)
        for a, d in comp.items():
            tp[a[:5]] += sum(d.values())
        today_rows += [dict(year=year, kreis=t, nuts3=k2n[t], people=round(v)) for t, v in sorted(tp.items())]
        for k in sorted(cls):
            kind, t, pk, poff = cls[k]
            name = names.get(k, k)
            if kind in ("same", "small"):
                kreis_rows.append(dict(year=year, kreis=k, name=name, kind=kind, region_id=k2n[t], level="NUTS3",
                                       boundary_version="NUTS2024", people=round(pk), people_off=round(poff),
                                       nuts2=n2_of[k]))
                if kind == "small":
                    others = sorted({today_names.get(x, x) for x in m[k] if x != t and m[k][x] >= 0.5}
                                    | {names.get(o, o) for o in m if o != k and m[o].get(t, 0) >= 0.5})
                    notes.append(dict(source=sources, regions=[k2n[t]], year=year,
                                      change=f"{round(poff):,} inhabitants ({pct(poff / pk)}) lived in parts that have "
                                             f"since moved between {name} and {', '.join(others)}"))
                continue
            members = sorted(a for a, kk in assign.items() if kk == k)
            if not members:
                raise ValueError(f"{year} {k}: no municipality holds most of its people")
            whole = sorted(t for t in {a[:5] for a in members} if by_today[t] <= set(members))
            if set().union(*[by_today[t] for t in whole]) == set(members) if whole else False:
                key = (k, ("nuts", tuple(k2n[t] for t in whole)))
            else:
                key = (k, ("lau", tuple(members)))
            if key not in seen:
                uid = f"DE-HIST-{k}" if not any(s[0] == k for s in seen) else f"DE-HIST-{k}-{year}"
                seen[key] = uid
                unit = dict(id=uid, level="NUTS3", name=name)
                if key[1][0] == "nuts":
                    unit["nuts2024"] = list(key[1][1])
                else:
                    unit["lau2024_csv"] = OUT_LAU.relative_to(ROOT).as_posix()
                    missing = [a for a in members if f"DE_{a}" not in lau_ids]
                    if any(sum(comp[a].values()) >= 0.5 for a in missing):
                        raise ValueError(f"{uid}: inhabited municipalities not in LAU 2024: {missing}")
                    lau_rows += [dict(unit_id=uid, lau_id=f"DE_{a}") for a in members if f"DE_{a}" in lau_ids]
                units.append(unit)
            uid = seen[key]
            unit_years[uid].append(year)
            kreis_rows.append(dict(year=year, kreis=k, name=name, kind="hist", region_id=uid, level="NUTS3",
                                   boundary_version=VERSION, people=round(pk), people_off=round(poff),
                                   nuts2=n2_of[k]))
            if poff >= 0.5:
                if poff / pk >= SMALL:
                    print(f"WARNING {year} {uid} {name}: {pct(poff / pk)} of its people misplaced by whole municipalities")
                others = sorted({names.get(o, o) for a in members for o in comp[a] if o != k and comp[a][o] >= 0.5}
                                | {names.get(assign[a], assign[a]) for a in comp
                                   if assign[a] != k and comp[a].get(k, 0) >= 0.5})
                notes.append(dict(source=sources, regions=[uid], year=year,
                                  change=f"drawn with whole municipalities of today: {round(poff):,} inhabitants "
                                         f"({pct(poff / pk)}) lived in parts of municipalities since divided between "
                                         f"{name} and {', '.join(others)}"))
        # NUTS 2: Kreise of the date by the NUTS 2 region holding most of their people
        acc: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
        for k, row in m.items():
            for t, v in row.items():
                acc[n2_of[k]][0] += v
                if k2n[t][:4] != n2_of[k]:
                    acc[n2_of[k]][1] += v
                    acc[k2n[t][:4]][1] += v
        for n2, (p, o) in sorted(acc.items()):
            nuts2_rows.append(dict(year=year, nuts2=n2, people=round(p), people_off=round(o)))
            if year in NUTS2_SOURCES and 0.5 <= o and o / p < SMALL:
                notes.append(dict(source=NUTS2_SOURCES[year], regions=[n2], year=year,
                                  change=f"{round(o):,} inhabitants ({pct(o / p)}) lived in parts that have since "
                                         f"moved across its boundary"))
        print(year, {kind: sum(1 for v in cls.values() if v[0] == kind) for kind in ("same", "small", "hist")})
    for uid in unit_years:
        u = next(u for u in units if u["id"] == uid)
        ys = sorted(set(unit_years[uid]))
        u["name"] = f"{u['name']} ({', '.join(str(y) for y in ys)})"
    for code, land in LAND_UNITS.items():
        n2 = sorted({n[:4] for n in k2n.values() if n.startswith(LAND_NUTS1[code])})
        units.append(dict(id=f"DE-HIST-L{code}", level="NUTS2", name=land, nuts2024=n2))

    SRC_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(lau_rows, columns=["unit_id", "lau_id"]).to_csv(OUT_LAU, index=False)
    pd.DataFrame(kreis_rows).to_csv(OUT_KREISE, index=False)
    pd.DataFrame(nuts2_rows).to_csv(OUT_NUTS2, index=False)
    pd.DataFrame(today_rows).to_csv(OUT_TODAY, index=False)
    head = ("# Historic units of Germany: written by pipeline/build_germany_historic_units.py (do not edit by hand);\n"
            "# drawn by pipeline/build_historic_units.py (user decision 2026-12-10).\n")
    cfg = dict(version=VERSION, country="DE", definition=(
        "Kreise of an older reference date (2000, 9 May 2011, 2015, 2020) whose territory is not one of today's NUTS 3 "
        "regions, rebuilt from the Destatis Gemeindeverzeichnis of that date and the Destatis territorial change "
        "files 2001-2023 (data/raw/deutschland/destatis_gv_population_match/, "
        "data/raw/deutschland/destatis_gebietsaenderungen/): the union of the NUTS 3 2024 regions when the Kreis is "
        "exactly those, else of the LAU 2024 municipalities holding most of their people from it. Länder that NUTS "
        "2024 splits into several NUTS 2 regions, for sources that publish only the Land: the union of those NUTS 2 "
        "regions (data/boundaries/NUTS2024.regions.csv, GISCO)."), units=units)
    OUT_UNITS.write_text(head + yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    note_rows = [dict(source=s, regions=n["regions"], **{"from": n["year"], "to": n["year"]}, change=n["change"])
                 for n in notes for s in n["source"]]
    OUT_NOTES.write_text("# Territory notes of Germany: written by pipeline/build_germany_historic_units.py.\n"
                         + yaml.safe_dump(note_rows, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    print(OUT_UNITS, len(units), "units;", OUT_NOTES, len(note_rows), "notes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
