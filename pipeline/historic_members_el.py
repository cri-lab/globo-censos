r"""LAU 2024 membership of the Greek historic units that are not a union of NUTS 2024 regions (config/historic_units/el.yaml).

Reads   data/raw/europa/eurostat_lau_nuts/EU-27-LAU-2024-NUTS-2024.xlsx (Eurostat, official LAU 2024 -> NUTS 2024
        correspondence; sheet EL)
Writes  data/boundaries/sources/el_hist_lau2024.csv (unit_id, lau_id)

Units:
  EL-HIST-RU-13  ELSTAT's 2011 regional unit "Χαλκιδικής και Άγιο Όρος (Αυτοδιοίκητο)": every LAU 2024 unit of the
                 NUTS 3 region EL527 (Χαλκιδική) plus Mount Athos (EL_99010000, NUTS3 'ELZZZ', outside every NUTS
                 region). Mount Athos is the only Greek LAU in ELZZZ (checked).

Also prints the population share of Mount Athos in EL527 + Athos and in EL52 + Athos from the POPULATION column of
the same file (used by transform_elstat_greece_census2011_timeline.py to choose a historic unit or a territory note).

Usage:  .venv\Scripts\python.exe pipeline/historic_members_el.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

XLSX = schema.RAW_DIR / "europa" / "eurostat_lau_nuts" / "EU-27-LAU-2024-NUTS-2024.xlsx"
OUT = schema.BOUNDARIES_DIR / "sources" / "el_hist_lau2024.csv"
ATHOS = "EL_99010000"


def main() -> int:
    d = pd.read_excel(XLSX, sheet_name="EL", dtype={"LAU CODE": str, "EU LAU CODE": str})
    d = d[d["NUTS3"].notna()]
    zz = d[d["NUTS3"] == "ELZZZ"]
    if list(zz["EU LAU CODE"]) != [ATHOS]:
        raise ValueError(f"ELZZZ is not Mount Athos alone: {list(zz['EU LAU CODE'])}")
    ru13 = d[d["NUTS3"].isin(["EL527", "ELZZZ"])]
    known = set(pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str)["region_id"])
    if not set(ru13["EU LAU CODE"]) <= known:
        raise ValueError(f"LAU codes not in LAU2024: {sorted(set(ru13['EU LAU CODE']) - known)[:5]}")
    out = pd.DataFrame({"unit_id": "EL-HIST-RU-13", "lau_id": sorted(ru13["EU LAU CODE"])})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    athos = float(zz["POPULATION"].iloc[0])
    for nuts in ("EL527", "EL52"):
        pop = float(d.loc[d["NUTS3"].str.startswith(nuts), "POPULATION"].sum())
        print(f"Mount Athos share of {nuts} + Athos: {athos / (pop + athos):.4%} ({athos:.0f} of {pop + athos:.0f})")
    print(OUT, len(out), "LAU units")
    return 0


if __name__ == "__main__":
    sys.exit(main())
