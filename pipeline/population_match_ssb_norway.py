r"""Population of Norway on 1 January 2000-2025 (SSB 07459), the same-date population of the older years of the
foreign-born table (norge/ssb_05185_timeline, whole country). User decision 2026-12-07: the people born in Norway
are shown as this population minus the foreign-born counted, only with a population of the same date.

Reads   data/raw/norge/ssb_population_match/07459.json (download_ssb_population_match.py)
Writes  data/processed/population_matched/norge_ssb_05185.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

RAW = schema.RAW_DIR / "norge" / "ssb_population_match" / "07459.json"
SOURCE_ID = "norge/ssb_population"
FOR_SOURCE = "norge/ssb_05185"
OUT = schema.PROCESSED_DIR / "population_matched" / "norge_ssb_05185.csv"
COLUMNS = ["region_id", "level", "boundary_version", "year", "population", "source_id", "for_source"]


def main() -> int:
    ds = json.loads(RAW.read_bytes().decode("utf-8-sig"))
    if [d for d in ds["id"] if ds["size"][ds["id"].index(d)] > 1] != ["Tid"]:
        raise SystemExit(f"unexpected dimensions {ds['id']} {ds['size']}")
    years = sorted(ds["dimension"]["Tid"]["category"]["index"], key=ds["dimension"]["Tid"]["category"]["index"].get)
    values = ds["value"]
    if len(values) != len(years) or any(v is None or v <= 0 for v in values):
        raise SystemExit("missing or empty cells")
    out = pd.DataFrame([{"region_id": "NO", "level": "NUTS0", "boundary_version": "NUTS2024", "year": int(y),
                         "population": int(v), "source_id": SOURCE_ID, "for_source": FOR_SOURCE}
                        for y, v in zip(years, values)], columns=COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"{OUT.relative_to(schema.ROOT)}: {len(out)} years {out['year'].min()}-{out['year'].max()}; "
          f"2000 {out['population'].iloc[0]}, 2025 {out['population'].iloc[-1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
