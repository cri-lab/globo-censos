r"""LAU 2024 membership of the Slovenian statistical regions as they were before 2015 (config/historic_units/si.yaml).

Reads   data/raw/europa/eurostat_lau_census2011/EU-28_2011_Census.xlsx (Eurostat, official correspondence of the
        LAU 2 units of the 2011 census round to NUTS 2010; sheet SI; downloaded here when missing)
        data/boundaries/LAU2024.nuts2024.csv (official LAU 2024 -> NUTS 2024 table)
Writes  data/boundaries/sources/si_hist_lau2024.csv (unit_id, lau_id)

SURS changed the statistical regions on 1 January 2015 (municipalities moved between regions). In NUTS 2010 the
Slovenian NUTS 3 regions are the statistical regions before that change. Every NUTS 2010 NUTS 3 or NUTS 2 region (statistical
or cohesion region) whose municipalities are not exactly those of one NUTS 2024 region of the same level becomes a
historic unit SI-HIST-<NUTS 2010 code>, made of the
LAU 2024 polygons of its municipalities (SURS municipality code = LAU code, SI_<code, three digits>). The 210
municipalities of the file are all LAU 2024 units with unchanged codes; the two municipalities created later (Mirna
from Trebnje in 2012, Ankaran from Koper in 2015) fall in statistical regions that did not change (checked: such a region is today's
region plus its new municipality); a historic unit holding the parent (the cohesion regions) also gets the new one.

The transforms check every unit against SURS's own population figures before using it (a published regional total
must equal the population of the unit's municipalities on the same date), so the membership is confirmed by SURS.

Usage:  .venv\Scripts\python.exe pipeline/historic_members_si.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

URL = "https://ec.europa.eu/eurostat/documents/345175/501971/EU-28_2011_Census.xlsx"
XLSX = schema.RAW_DIR / "europa" / "eurostat_lau_census2011" / "EU-28_2011_Census.xlsx"
OUT = schema.BOUNDARIES_DIR / "sources" / "si_hist_lau2024.csv"
LATER = {"212": "130", "213": "050"}   # Mirna <- Trebnje, Ankaran <- Koper (as LATER_SPLITS of transform_surs_slovenia_timeline.py)


def download() -> None:
    if XLSX.exists():
        return
    XLSX.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=300)
    r.raise_for_status()
    XLSX.write_bytes(r.content)


def old_regions(country: str = "SI") -> pd.DataFrame:
    """(nuts3_2010, lau_id) of the 2011 census LAU units of `country`."""
    download()
    d = pd.read_excel(XLSX, sheet_name=country, dtype=str)
    d = d[d["NUTS_3"].notna() & d["LAU2_CODE"].notna()]
    return pd.DataFrame({"nuts3_2010": d["NUTS_3"].str.strip(),
                         "lau_id": "SI_" + d["LAU2_CODE"].str.strip().str.zfill(3)})


def units() -> dict[str, list[str]]:
    old = old_regions()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("SI_")]
    now = dict(zip(lau["lau_id"], lau["nuts3"]))
    if not set(old["lau_id"]) <= set(now):
        raise ValueError(f"not LAU 2024 units: {sorted(set(old['lau_id']) - set(now))}")
    later = set(now) - set(old["lau_id"])
    if later != {f"SI_{c}" for c in LATER}:
        raise ValueError(f"LAU 2024 units missing from the 2011 file: {sorted(later)}")
    for child, parent in LATER.items():
        if now[f"SI_{child}"] != now[f"SI_{parent}"]:
            raise ValueError(f"SI_{child} and SI_{parent} are in different NUTS 3 regions")
    out = {}
    for width in (5, 4):                       # NUTS 3 (statistical regions), NUTS 2 (cohesion regions)
        today = {n: set(g) for n, g in lau.groupby(lau["nuts3"].str[:width])["lau_id"]}
        for code, g in old.groupby(old["nuts3_2010"].str[:width]):
            members = set(g["lau_id"])
            n = {now[m][:width] for m in members}
            later_here = {f"SI_{c}" for c, p in LATER.items() if f"SI_{p}" in members}
            if len(n) == 1 and members | later_here == today[n.pop()]:
                continue
            out[f"SI-HIST-{code}"] = sorted(members | later_here)   # a later municipality goes with its parent
    return out


VERSION = "SIHIST"


def unit_members() -> dict[str, set[str]]:
    """{unit id: set of SURS municipality codes} from the written CSV (SI_042 -> '042')."""
    d = pd.read_csv(OUT, dtype=str)
    return {u: set(g.str[3:]) for u, g in d.groupby("unit_id")["lau_id"]}


def match(totals: dict[str, int], munis: dict[str, int], tolerance: float = 0.0) -> dict[str, str]:
    """{region key: unit id} for the regions whose published total equals the population of exactly one historic
    unit's municipalities on the same date (`munis`: SURS municipality code -> population; codes of municipalities
    created later are absent and simply not counted). With `tolerance` (a share, below the 1 % of the hybrid rule),
    a unit within that share of the total also matches (small boundary changes between municipalities; the caller
    writes a territory note for it)."""
    pops = {u: sum(munis.get(c, 0) for c in m) for u, m in unit_members().items()}
    out = {}
    for key, total in totals.items():
        hits = [u for u, p in pops.items() if abs(p - total) <= tolerance * total]
        if len(hits) == 1:
            out[key] = hits[0]
    if len(set(out.values())) != len(out):
        raise ValueError(f"two regions matched the same historic unit: {out}")
    return out


def main() -> int:
    u = units()
    rows = [(uid, lau) for uid, members in sorted(u.items()) for lau in members]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["unit_id", "lau_id"]).to_csv(OUT, index=False)
    for uid, members in sorted(u.items()):
        print(uid, len(members), "municipalities")
    print(OUT, len(rows), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
