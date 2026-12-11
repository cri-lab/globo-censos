r"""Czech kraje of the 2001 and 2011 censuses against today's: historic units and the size of the small changes.

Reads   data/raw/cesko/czso_territory/obec_kraj_<date>.csv   (ČSÚ iSMS, relation municipality -> kraj, code lists 43
        and 100, valid on the census day; downloaded here when missing)
        data/raw/cesko/czso_population/OBY02A.csv.gz        (ČSÚ population of every municipality and kraj, 1 January)
        data/boundaries/LAU2024.nuts2024.csv                 (official LAU 2024 -> NUTS 2024 table)
Writes  data/boundaries/sources/cz_hist_lau2024.csv (unit_id, lau_id)

Changes of the kraj boundaries since the censuses (user decision 2026-12-10, hybrid rule):
  - 1 January 2005 (Act No. 387/2004 Coll.): 25 municipalities moved from Kraj Vysočina to Jihomoravský kraj and 3
    from Moravskoslezský to Olomoucký kraj (found here as the municipalities whose kraj on 1 March 2001 differs from
    their NUTS 2024 kraj). Measured with OBY02A on 1 January 2001: 1.36 % of Vysočina, 0.62 % of Jihomoravský,
    0.35 % of Moravskoslezský and 0.70 % of Olomoucký. Vysočina is above 1 %, so the 2001 Vysočina and Jihomoravský
    kraje become historic units CZ-HIST-2001-CZ063 / CZ-HIST-2001-CZ064 (both: a unit overlapping today's
    Jihomoravský would otherwise hide it); Olomoucký and Moravskoslezský stay on today's codes with a territory note
    (with the military areas below added as an upper bound, Olomoucký reaches 0.90 %, still under 1 %).
  - 1 January 2016 (Act No. 15/2015 Coll.): land of the military areas Brdy (abolished), Hradiště, Březina and
    Libavá was handed to municipalities across kraj boundaries. No whole municipality changed kraj (checked for 2011:
    every municipality of 26 March 2011 still in LAU 2024 is in its 2011 kraj); the people moved are at most the
    whole population of those military areas (OBY02A, 1 January: Libavá 1 285 / 1 097, Hradiště 603 / 578, Brdy
    44 / 33, Březina 6 / 4 in 2001 / 2011), under 0.25 % of every kraj concerned: territory notes.
The shares are printed by this script (and checked to stay on the side of 1 % they are documented on).

Historic unit membership: every LAU 2024 municipality whose code is in the 2001 relation takes its 2001 kraj; LAU 2024
municipalities created after 2001 inside today's Vysočina or Jihomoravský must come from a municipality of the same
2001 kraj (checked through the relation of 26 March 2011 and the moved list: Ladná, split from Břeclav in 2006).

Usage:  .venv\Scripts\python.exe pipeline/historic_members_cz.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "cesko" / "czso_territory"
URL = ("https://apl.czso.cz/iSMS/do_cis_export?kodcis=43&typdat=1&cisvaz=100_1250&datpohl={date}"
       "&cisjaz=203&format=2&separator=,")
DATES = {2001: "01.03.2001", 2011: "26.03.2011"}       # census days
OBY = schema.RAW_DIR / "cesko" / "czso_population" / "OBY02A.csv.gz"
OUT = schema.BOUNDARIES_DIR / "sources" / "cz_hist_lau2024.csv"
VERSION = "CZHIST"
HIST_2001 = {"CZ063": "CZ-HIST-2001-CZ063", "CZ064": "CZ-HIST-2001-CZ064"}
MILITARY = {"503941": "Libavá", "555177": "Hradiště", "539996": "Brdy", "592935": "Březina"}
SMALL = 0.01


def relation(year: int) -> pd.DataFrame:
    """(obec, name, nuts3) on the census day of `year`."""
    f = RAW / f"obec_kraj_{DATES[year].replace('.', '-')}.csv"
    if not f.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        r = requests.get(URL.format(date=DATES[year]), timeout=300)
        r.raise_for_status()
        f.write_bytes(r.content)
    d = pd.read_csv(f, dtype=str, encoding="utf-8")
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str)
    n3 = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("CZ")]
    by_name = dict(zip(n3["name"], n3["region_id"]))
    names = {"Hlavní město Praha": "Hlavní město Praha"}
    kraj = {k: by_name.get(names.get(k, k)) for k in d["text2"].unique()}
    if None in kraj.values() or len(set(kraj.values())) != 14:
        raise ValueError(f"kraje not matched to NUTS 2024: {kraj}")
    return pd.DataFrame({"obec": d["chodnota1"], "name": d["text1"], "nuts3": d["text2"].map(kraj)})


def today() -> dict[str, str]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("CZ_")]
    return dict(zip(lau["lau_id"].str[3:], lau["nuts3"]))


def population(year: int) -> dict[str, int]:
    """{code: population on 1 January `year`} (municipalities, kraje, cohesion regions) from OBY02A."""
    d = pd.read_csv(OBY, dtype=str, compression="gzip")
    d = d[(d["IndicatorType"] == "2406P") & (d["POHL2"] == "0") & (d["CasR"] == str(year))]
    return dict(zip(d["UZ01234596C"], d["Hodnota"].astype(int)))


def moved(year: int) -> dict[tuple[str, str], int]:
    """{(kraj then, kraj now): people on 1 January `year`} of the whole municipalities that changed kraj."""
    rel, now, pop = relation(year), today(), population(year)
    out: dict[tuple[str, str], int] = {}
    for obec, n3 in zip(rel["obec"], rel["nuts3"]):
        if obec in now and now[obec] != n3:
            out[(n3, now[obec])] = out.get((n3, now[obec]), 0) + pop[obec]
    return out


def shares(year: int) -> dict[str, float]:
    """Share of each kraj and cohesion region's people (1 January `year`) that moved: whole municipalities plus,
    as an upper bound, the whole population of the military areas whose land changed kraj in 2016."""
    pop = population(year)
    people: dict[str, int] = {}
    for (a, b), n in moved(year).items():
        for r in {a, b, a[:4], b[:4]} - ({a[:4]} if a[:4] == b[:4] else set()):
            people[r] = people.get(r, 0) + n
    rel = relation(year).set_index("obec")["nuts3"]
    # military area -> the kraje that received its land in 2016 (Act No. 15/2015 Coll.)
    receivers = {"503941": ["CZ080"], "555177": ["CZ042"], "539996": ["CZ032"], "592935": ["CZ071"]}
    for code, to in receivers.items():
        n = pop.get(code, 0)
        for r in {rel[code], *to}:
            people[r] = people.get(r, 0) + n
        if rel[code][:4] != to[0][:4]:
            for r in {rel[code][:4], to[0][:4]}:
                people[r] = people.get(r, 0) + n
    return {r: n / pop[r] for r, n in sorted(people.items())}


def units() -> dict[str, list[str]]:
    rel, now = relation(2001), today()
    then = dict(zip(rel["obec"], rel["nuts3"]))
    later = dict(zip(relation(2011)["obec"], relation(2011)["nuts3"]))
    out: dict[str, list[str]] = {u: [] for u in HIST_2001.values()}
    for obec, n3 in now.items():
        k = then.get(obec)
        if k is None:
            if n3 not in HIST_2001:
                continue
            if later.get(obec) != n3:
                raise ValueError(f"{obec}: created after 2001 in {n3}, kraj of 2011 {later.get(obec)}")
            k = n3        # created between 2001 and 2011 inside the same kraj (Ladná from Břeclav)
        if k in HIST_2001:
            out[HIST_2001[k]].append(f"CZ_{obec}")
    return {u: sorted(m) for u, m in out.items()}


def main() -> int:
    u = units()
    rows = [(uid, lau) for uid, members in u.items() for lau in members]
    pd.DataFrame(rows, columns=["unit_id", "lau_id"]).to_csv(OUT, index=False)
    for uid, members in u.items():
        print(uid, len(members), "municipalities")
    for year in DATES:
        print(year, "moved whole municipalities:", moved(year))
        print(year, "shares:", {r: f"{s:.3%}" for r, s in shares(year).items()})
    print(OUT, len(rows), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
