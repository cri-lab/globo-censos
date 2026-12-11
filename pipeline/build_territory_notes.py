r"""Territory notes: figures drawn on today's region although its territory then differed slightly.

User decision 2026-12-10 (hybrid option): when only a few municipalities moved between the figure's reference date and
today's NUTS 2024 / LAU 2024 regions (less than 1 % of the region's people), the published figure is drawn on today's
region and the detail panel says what differed. Bigger redraws get their own geometry instead
(pipeline/build_historic_units.py).

Each country writes config/territory_notes/<cc>.yaml, a list of:

    - source: italia/istat_rcs_timeline      # source_id of the rows
      regions: [ITH5, ITH59]                 # region ids the note applies to
      from: 2002                             # first and last reference year it applies to (inclusive)
      to: 2009
      change: >-                             # English, shown after "Territory as in <year>: "
        the seven Valmarecchia municipalities then belonged to Pesaro e Urbino (Marche)

Writes web/src/generated/territory_notes.json ([{source, regions, from, to, change}], read by web/src/territory-notes.ts).

Usage:  .venv\Scripts\python.exe pipeline/build_territory_notes.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config" / "territory_notes"
OUT = ROOT / "web" / "src" / "generated" / "territory_notes.json"


def load() -> list[dict]:
    out = []
    for path in sorted(CONFIG_DIR.glob("*.yaml")):
        for n in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
            missing = {"source", "regions", "from", "to", "change"} - set(n)
            if missing:
                raise ValueError(f"{path.name}: note without {sorted(missing)}: {n}")
            if int(n["from"]) > int(n["to"]):
                raise ValueError(f"{path.name}: from > to in {n}")
            out.append({"source": str(n["source"]), "regions": [str(r) for r in n["regions"]],
                        "from": int(n["from"]), "to": int(n["to"]), "change": " ".join(str(n["change"]).split())})
    return out


def main() -> int:
    notes = load()
    OUT.write_text(json.dumps(notes, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(OUT, f"{len(notes)} notes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
