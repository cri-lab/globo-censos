r"""Total population of Portugal's 308 municipalities (INE annual estimates, 31 December) for the F2 field of the
concelho geometry PTCON2024 (QUESTIONS.md Q105.1, Q58.3).

Source: INE indicator 0008273 (download_ine_portugal_municipal_population.py, data/raw/portugal/ine_population_municipal/),
both sexes, all ages, newest year. INE's 7-digit municipal place code = NUTS 3 (3, NUTS 2013) + DICO (4); the
region_id of the concelho unit is `PT_<DICO>`. Checked: 308 municipalities, every PTCON2024 unit present, and the
municipalities add up exactly to the published total for Portugal. Only municipalities are written (the NUTS levels
keep portugal_ine_0012903.csv, newer).

Writes data/processed/population/portugal_ine_0008273.csv   region_id, level, boundary_version, year, population,
                                                            source_id
Usage:  .venv\Scripts\python.exe pipeline/population_ine_portugal_municipal.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "portugal/ine_population_municipal"
RAW = schema.RAW_DIR / "portugal" / "ine_population_municipal" / "0008273.PT.json"
OUT = schema.PROCESSED_DIR / "population" / "portugal_ine_0008273.csv"
CATALOG = schema.BOUNDARIES_DIR / "PTCON2024.regions.csv"
VERSION, LEVEL = "PTCON2024", "municipality"
POP_COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id"]


def build(path: Path = RAW) -> pd.DataFrame:
    data = json.loads(path.read_text(encoding="utf-8"))[0]
    (year, rows), = data["Dados"].items()
    values = {r["geocod"]: int(r["valor"]) for r in rows if r.get("dim_3") == "T" and r.get("dim_4") == "T"}
    munis = {c[3:]: v for c, v in values.items() if len(c) == 7}
    if len(munis) != 308 or sum(munis.values()) != values["PT"]:
        raise SystemExit(f"{len(munis)} municipalities adding up to {sum(munis.values())}, Portugal {values['PT']}")
    expected = set(pd.read_csv(CATALOG, dtype=str)["region_id"])
    out = pd.DataFrame([{"region_id": f"PT_{d}", "level": LEVEL, "boundary_version": VERSION, "year": int(year),
                         "population": v, "source_id": SOURCE_ID} for d, v in sorted(munis.items())], columns=POP_COLUMNS)
    if set(out["region_id"]) != expected:
        raise SystemExit(f"municipalities differ from {CATALOG.name}: {sorted(set(out['region_id']) ^ expected)[:5]}")
    return out


def main() -> int:
    out = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} municipalities, 31 Dec {out['year'].iloc[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
