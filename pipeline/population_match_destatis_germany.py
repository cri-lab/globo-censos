r"""Population of Germany and its regions on 31 December 2000, 2005, 2010, 2015 and 2020 (Destatis
Gemeindeverzeichnis), the same-date population of the older years of the Central Register of Foreigners
(deutschland/destatis_azr_timeline). User decision 2026-12-07: the people not counted are shown as this population
minus the foreigners counted, only with a population of the same date.

Reads   data/raw/deutschland/destatis_gv_population_match/3112<year>_Auszug_GV.xlsx (download_..._match.py)
        data/raw/deutschland/destatis_gv_population/31122023_Auszug_GV.xlsx (district areas, territorial check)
        data/processed/deutschland_destatis_azr_timeline.csv (which regions and years carry data)
Writes  data/processed/population_matched/deutschland_destatis_azr.csv

Only additions of published municipality populations (record type 60), on the territory of each reference date:
  NUTS0  Germany = all municipalities.
  NUTS2  a Land that is one NUTS 2 2024 unit: the Land (key digits 1-2); otherwise a Regierungsbezirk (or
         statistical region, key digits 1-3) whose districts are exactly the districts of one NUTS 2 2024 unit in
         LAU 2024.
  NUTS3  a district (key digits 1-5) that is in LAU 2024 under the same key with the same area (within 1 %) as in
         the edition of 31 December 2023: districts merged or changed later get nothing.
  DEAZR2025 units: sum of their NUTS 3 components when every one has a figure.
  DEHIST units (historic Kreise "DE-HIST-<5-digit key>" and Länder "DE-HIST-L<2-digit key>", Q168): the
         municipalities under that key in the edition of the same date (the unit's own territory on that date).
Only the regions and years the foreigners timeline carries are written.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "deutschland" / "destatis_gv_population_match"
REF = schema.RAW_DIR / "deutschland" / "destatis_gv_population" / "31122023_Auszug_GV.xlsx"
TIMELINE = schema.PROCESSED_DIR / "deutschland_destatis_azr_timeline.csv"
OUT = schema.PROCESSED_DIR / "population_matched" / "deutschland_destatis_azr.csv"
SOURCE_ID = "deutschland/destatis_gv_population_match"
FOR_SOURCE = "deutschland/destatis_azr"   # web: baseSource of deutschland/destatis_azr_timeline
COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id", "for_source"]
AREA_CHANGE = 0.01


def municipalities(path: Path) -> tuple[int, pd.DataFrame]:
    """(year, municipalities: 8-digit key, population, area). Same layout in every edition: record type in column 1,
    Land, RB, Kreis, VB, Gem keys in columns 3-7, area in 9, population in 10."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.worksheets[1]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    year = int(str(rows[0][0]).split("am 31.12.")[1][:4])
    recs = [(f"{r[2]}{r[3]}{r[4]}{r[6]}", r[4], r[5], r[9], r[8]) for r in rows if str(r[0]) == "60"]
    df = pd.DataFrame(recs, columns=["ags", "kreis", "vb", "population", "area"])
    df["population"] = pd.to_numeric(df["population"]).fillna(0)
    outside = (df["vb"] == "9999") & (df["kreis"] == "00")   # condominium, unincorporated area: no inhabitants
    if df.loc[outside, "population"].ne(0).any():
        raise SystemExit(f"{year}: inhabited area outside the districts")
    df = df.loc[~outside]
    if df["ags"].str.len().ne(8).any():
        raise SystemExit(f"{year}: unexpected municipality keys")
    df["area"] = pd.to_numeric(df["area"]).fillna(0)
    return year, df.astype({"population": int})


def main() -> int:
    tl = pd.read_csv(TIMELINE, dtype={"region_id": str})
    tl = tl[(tl["category"] != "no data") & tl["region_id"].str.startswith(("DE", "DEAZR", "DE-HIST-"))]
    wanted = set(map(tuple, tl[["boundary_version", "level", "region_id", "year"]].drop_duplicates().values))
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DE_")]
    lau["kreis"] = lau["lau_id"].str[3:8]
    k2n3 = lau.groupby("kreis")["nuts3"].unique()
    if (k2n3.str.len() != 1).any():
        raise SystemExit("districts in several NUTS 3 regions")
    k2n3 = k2n3.str[0]
    n3_kreise = k2n3.groupby(k2n3).apply(lambda s: set(s.index)).to_dict()
    # Land / Regierungsbezirk prefixes that are exactly one NUTS 2 unit
    prefix2n2: dict[str, str] = {}
    for width in (2, 3):
        pre = k2n3.groupby(k2n3.index.str[:width]).apply(lambda s: set(s.str[:4]))
        for p, n2s in pre.items():
            if len(n2s) == 1:
                n2 = next(iter(n2s))
                if {k[:width] for k, v in k2n3.items() if v[:4] == n2} == {p}:
                    prefix2n2.setdefault(n2, p)
    _, ref = municipalities(REF)
    ref_area = ref.groupby(ref["ags"].str[:5])["area"].sum()
    derived = json.loads((schema.BOUNDARIES_DIR / "DEAZR2025.geojson").read_text(encoding="utf-8"))["features"]
    rows = []
    for path in sorted(RAW.glob("3112*_Auszug_GV.xlsx")):
        year, gem = municipalities(path)
        if not any(w[3] == year for w in wanted):
            continue
        kreis = gem.groupby(gem["ags"].str[:5]).agg(population=("population", "sum"), area=("area", "sum"))
        rec: dict[tuple[str, str, str], int] = {("NUTS2024", "NUTS0", "DE"): int(gem["population"].sum())}
        for n2, p in prefix2n2.items():
            sel = gem["ags"].str.startswith(p)
            if sel.any():
                rec[("NUTS2024", "NUTS2", n2)] = int(gem.loc[sel, "population"].sum())
        ok = {k for k in kreis.index if k in k2n3.index and k in ref_area.index
              and abs(kreis.at[k, "area"] - ref_area[k]) <= AREA_CHANGE * ref_area[k]}
        for n3, ks in n3_kreise.items():
            if ks <= ok:
                rec[("NUTS2024", "NUTS3", n3)] = int(kreis.loc[sorted(ks), "population"].sum())
        for f in derived:
            p = f["properties"]
            parts = [rec.get(("NUTS2024", "NUTS3", c)) for c in p["components"]]
            if all(x is not None for x in parts):
                rec[("DEAZR2025", "NUTS3", p["region_id"])] = sum(parts)
        # Historic units (DEHIST, Q168): a Kreis or Land of that reference date, keyed by its own official key, so its
        # population is the sum of the municipalities under that key in the edition of the same date.
        for version, level, rid, y in wanted:
            if version != "DEHIST" or y != year:
                continue
            key = rid.removeprefix("DE-HIST-").split("-")[0]   # "16063-2020": the same key, another date
            prefix = key[1:] if key.startswith("L") else key
            sel = gem["ags"].str.startswith(prefix)
            if len(prefix) in (2, 5) and sel.any():
                rec[(version, level, rid)] = int(gem.loc[sel, "population"].sum())
        for (version, level, rid), value in rec.items():
            if (version, level, rid, year) in wanted:
                rows.append({"region_id": rid, "level": level, "boundary_version": version, "year": year,
                             "population": value, "source_id": SOURCE_ID, "for_source": FOR_SOURCE})
    out = pd.DataFrame(rows, columns=COLUMNS).sort_values(["year", "level", "region_id"])
    have = set(map(tuple, out[["boundary_version", "level", "region_id", "year"]].values))
    missing = sorted(wanted - have)
    print(f"{len(missing)} timeline regions without a same-date population: {missing[:12]}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} rows;",
          out[out["level"] == "NUTS0"][["year", "population"]].values.tolist())
    print(out.groupby(["year", "level"]).size().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
