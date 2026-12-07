r"""Population of Czechia and its NUTS regions on 31 December 2024 (ČSÚ DataStat OBY02A), the date of the register of
foreigners on the map (cesko/czso_cizinci, 31 Dec 2024).

User decision 2026-12-07: a foreign-only table's uncovered people (here Czech citizens) are shown as the official
population minus the people counted, only with a population of the SAME reference date; the shares of that table
are then of this population too. The newest population (1 January 2026, population_czso_czechia.py) stays the
region's population everywhere else.

Source: ČSÚ DataStat open dataset OBY02A (population by sex), downloaded by pipeline/download_czso_population.py
(data/raw/cesko/czso_population/, SOURCE.md): indicator 2406K2 "Počet obyvatel k 31. 12. (konečný stav)", sex 0
"Celkem", year 2024. Czechia (CZ) -> NUTS 0, cohesion regions CZ01..CZ08 -> NUTS 2, kraje CZ010..CZ080 -> NUTS 3
(each NUTS 2024 unit must be in the table); the NUTS 2 and NUTS 3 units must each add up exactly to Czechia.

Writes  data/processed/population_matched/cesko_czso_cizinci.csv
        region_id, level, boundary_version, year, population, source_id, for_source
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from population_czso_czechia import CODE, RAW, SEX_TOTAL, SOURCE_ID  # noqa: E402

INDICATOR = "2406K2"   # population at 31 December
YEAR = 2024
FOR_SOURCE = "cesko/czso_cizinci"
OUT = schema.PROCESSED_DIR / "population_matched" / "cesko_czso_cizinci.csv"
COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id", "for_source"]


def main() -> int:
    df = pd.read_csv(RAW, dtype=str, compression="gzip", usecols=["IndicatorType", "POHL2", "Roky", CODE, "Hodnota"])
    df = df[(df["IndicatorType"] == INDICATOR) & (df["POHL2"] == SEX_TOTAL) & (df["Roky"] == str(YEAR))]
    if df[CODE].duplicated().any():
        raise SystemExit("duplicate territory codes")
    pop = df.set_index(CODE)["Hodnota"].astype(int)
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    nuts = nuts[nuts["region_id"].str.startswith("CZ")].set_index("region_id")["level"].to_dict()
    # NUTS 1 (CZ0 = Czechia) is not drawn; the table names the country "CZ"
    nuts = {c: lvl for c, lvl in nuts.items() if lvl in ("NUTS0", "NUTS2", "NUTS3")}
    missing = sorted(c for c in nuts if c not in pop.index)
    if missing:
        raise SystemExit(f"NUTS 2024 units missing from the table: {missing}")
    total = int(pop["CZ"])
    for lvl in ("NUTS2", "NUTS3"):
        s = int(pop[[c for c, l in nuts.items() if l == lvl]].sum())
        if s != total:
            raise SystemExit(f"{lvl} adds up to {s}, Czechia {total}")
    out = pd.DataFrame([{"region_id": c, "level": lvl, "boundary_version": "NUTS2024", "year": YEAR,
                         "population": int(pop[c]), "source_id": SOURCE_ID, "for_source": FOR_SOURCE}
                        for c, lvl in sorted(nuts.items())], columns=COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} regions, 31 Dec {YEAR}; Czechia {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
