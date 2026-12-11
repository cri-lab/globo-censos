r"""Population of Slovenia and its statistical regions on 1 January (SURS 05C2002S, already downloaded as the region
check table of the foreigners timeline), the same-date population of the older years of the foreign-citizens
table (eslovenia/surs_foreigners_timeline). User decision 2026-12-07: the people not counted (Slovenian citizens)
are shown as this population minus the foreigners counted, only with a population of the same date.

Reads   data/raw/eslovenia/surs_foreigners_timeline/05C2002S.<year>.sl.json
        data/processed/slovenija_surs_foreigners_timeline.csv (which regions and years carry data)
Writes  data/processed/population_matched/eslovenia_surs_foreigners.csv

Slovenia = NUTS 0 (published total) and statistical regions = NUTS 3 (published, matched by name as in the
timeline transform; only the regions the timeline keeps, i.e. today's regions). Cohesion regions (NUTS 2, from
2015): exact sum of the published population of their NUTS 3 statistical regions (05C2002S has no cohesion
regions); the NUTS 3 regions are checked to add up to Slovenia.
Historic units (SIHIST, regions before 2015, pipeline/historic_members_si.py): the population on 1 January of the
unit's municipalities (05C4004S, same download); for a statistical region it must equal the published population
of one region of that year (checked: that is how the timeline placed its figures on the unit).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import historic_members_si as hist  # noqa: E402
from transform_surs_slovenia_timeline import ALIASES, COUNTRY, OUT as TIMELINE, VERSION, population, read  # noqa: E402

SOURCE_ID = "eslovenia/surs_population"
FOR_SOURCE = "eslovenia/surs_foreigners"
OUT = schema.PROCESSED_DIR / "population_matched" / "eslovenia_surs_foreigners.csv"
COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id", "for_source"]
DIM = "STATISTIČNA REGIJA"


def main() -> int:
    tl = pd.read_csv(TIMELINE, dtype={"region_id": str})
    tl = tl[(tl["category"] != "no data") & tl["region_id"].str.startswith("SI")]
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / (VERSION + ".regions.csv"), dtype=str, keep_default_na=False)
    n3 = nuts[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("SI")]
    by_name = dict(zip(n3["name"], n3["region_id"]))
    rows = []
    for year in sorted(tl["year"].unique()):
        have = tl[tl["year"] == year].groupby("level")["region_id"].unique().to_dict()
        pops = population("05C2002S", int(year), DIM)
        labels = read("05C2002S", int(year), "sl")["dimension"][DIM]["category"]["label"]
        if sum(v for c, v in pops.items() if c != COUNTRY) != pops[COUNTRY]:
            raise SystemExit(f"{year}: statistical regions do not add up to Slovenia")
        rec = {"SI": pops[COUNTRY]}
        for code, name in labels.items():
            if code != COUNTRY:
                rec[by_name[ALIASES.get(name, name)]] = pops[code]
        units = hist.unit_members()
        munis = population("05C4004S", int(year), "OBČINE")
        for level, ids in have.items():
            for rid in ids:
                if rid in units:
                    value = sum(munis.get(c, 0) for c in units[rid])
                    if level == "NUTS3" and value not in pops.values():
                        raise SystemExit(f"{year} {rid}: no published region with its population")
                    rows.append({"region_id": rid, "level": level, "boundary_version": hist.VERSION,
                                 "year": int(year), "population": int(value), "source_id": SOURCE_ID,
                                 "for_source": FOR_SOURCE})
                    continue
                if level == "NUTS2":
                    parts = [k for k in rec if len(k) == 5 and k.startswith(rid)]
                    if not parts:
                        raise SystemExit(f"{year} {rid}: no statistical regions")
                    value = sum(rec[k] for k in parts)
                else:
                    value = rec[rid]
                rows.append({"region_id": rid, "level": level, "boundary_version": VERSION, "year": int(year),
                             "population": int(value), "source_id": SOURCE_ID, "for_source": FOR_SOURCE})
    out = pd.DataFrame(rows, columns=COLUMNS).sort_values(["year", "level", "region_id"])
    n2 = out[out["level"] == "NUTS2"].groupby("year")["population"].sum()
    n0 = out[out["level"] == "NUTS0"].set_index("year")["population"]
    if not (n2 == n0.reindex(n2.index)).all():
        raise SystemExit("cohesion regions do not add up to Slovenia")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} rows, years {sorted(out['year'].unique())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
