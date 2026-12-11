r"""LAU 2024 membership of the Swedish historic counties (config/historic_units/se.yaml), from SCB's own cubes.

Reads   data/raw/sverige/scb_timeline/FolkmRegFlandK_<year>.json (SCB, population by region and country of birth,
        every county and municipality, each year in the regional division of 1 January of the following year)
        data/boundaries/LAU2024.nuts2024.csv (Eurostat / GISCO LAU 2024 -> NUTS 2024)
Writes  data/boundaries/sources/se_hist_lau2024.csv (unit_id, lau_id)

SCB publishes each municipality under its current code even in years when it belonged to another county (Heby, 0331,
moved from Västmanland county 19 to Uppsala county 03 on 1 January 2007), but the county rows count it where it then
was. For every year a county's total differs from the sum of the totals of the municipalities whose code starts with
the county code, the difference must be the total of exactly one municipality (plus sign: counted in this county then;
minus sign: counted elsewhere then). Totals only: the cells of single countries of birth do not add up from
municipalities to counties (small cells differ while the totals agree). The old county = today's municipalities of the county, minus those counted
elsewhere, plus those counted in it. The membership must be the same in every such year; it is written as unit
SE-HIST-<county code>. Also prints the population share of each moved municipality in the old and the new county.

Usage:  .venv\Scripts\python.exe pipeline/historic_members_se.py
"""
from __future__ import annotations

import itertools
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "sverige" / "scb_timeline"
OUT = schema.BOUNDARIES_DIR / "sources" / "se_hist_lau2024.csv"


def wide(path: Path) -> pd.DataFrame:
    j = json.loads(path.read_text(encoding="utf-8"))
    dims = j["id"]
    df = pd.DataFrame(list(itertools.product(*[list(j["dimension"][d]["category"]["index"]) for d in dims])),
                      columns=dims)
    df["value"] = j["value"]
    w = df.pivot(index="Region", columns="Fodelseregion", values="value").fillna(0.0)
    return w.drop(columns="TOTfod")


def main() -> int:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    munis_2024 = sorted(x[3:] for x in lau["lau_id"] if x.startswith("SE_"))
    found: dict[str, tuple[frozenset, frozenset]] = {}
    years = []
    for path in sorted(RAW.glob("FolkmRegFlandK_*.json")):
        year = int(re.search(r"_(\d{4})", path.name).group(1))
        w = wide(path)
        munis = [r for r in w.index if len(r) == 4]
        if sorted(munis) != munis_2024:
            raise ValueError(f"{year}: municipalities differ from LAU 2024")
        counties = [r for r in w.index if len(r) == 2 and r != "00"]
        moved = {}
        for c in counties:
            tot = w.sum(axis=1)
            diff = tot[c] - tot[[m for m in munis if m[:2] == c]].sum()
            if not diff:
                continue
            plus = [m for m in munis if m[:2] != c and tot[m] == diff]
            minus = [m for m in munis if m[:2] == c and tot[m] == -diff]
            if len(plus) + len(minus) != 1:
                raise ValueError(f"{year}: county {c} differs from its municipalities by no single municipality")
            moved[c] = (frozenset(plus), frozenset(minus))
        if not moved:
            continue
        years.append(year)
        for c, pm in moved.items():
            if found.setdefault(c, pm) != pm:
                raise ValueError(f"{year}: county {c} membership differs from earlier years")
        if set(moved) != set(found):
            raise ValueError(f"{year}: counties with differences {sorted(moved)} != {sorted(found)}")
    rows = []
    last = wide(RAW / f"FolkmRegFlandK_{years[-1]}.json")
    for c, (plus, minus) in sorted(found.items()):
        members = sorted((set(m for m in munis_2024 if m[:2] == c) - minus) | plus)
        rows += [dict(unit_id=f"SE-HIST-{c}", lau_id=f"SE_{m}") for m in members]
        for m in sorted(plus | minus):
            share = last.loc[m].sum() / last.loc[c].sum()
            print(f"{years[-1]}: municipality {m} {'in' if m in plus else 'outside'} county {c}, "
                  f"{share:.2%} of the county as published")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print("years in the old division:", years)
    print(OUT, len(rows), "rows,", {c: len([r for r in rows if r["unit_id"] == f"SE-HIST-{c}"]) for c in found})
    return 0


if __name__ == "__main__":
    sys.exit(main())
