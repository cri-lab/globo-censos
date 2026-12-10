"""Download the official party-list results of the 2026 Hungarian parliamentary election (National Election Office).

Files from the NVI results site (https://vtr.valasztas.hu/ogy2026): ListasJkv.json (final party-list protocol for the
whole country and each of the 20 counties incl. Budapest, with postal votes cast from abroad given apart),
ListakEsJeloltek.json (lists and their names), Szervezetek.json (nominating organisations) and Megyek.json
(county codes and names).

The NVI allows free reuse "without modification, citing the source"; the raw files are therefore not versioned
(.gitignore) and are regenerated with this script.

Writes  data/raw/magyarorszag/nvi_ogy/{ListasJkv.json, ListakEsJeloltek.json, Szervezetek.json, Megyek.json, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_nvi_ogy.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "magyarorszag" / "nvi_ogy"
SITE = "https://vtr.valasztas.hu/ogy2026"
TERMS = "https://www.valasztas.hu/impresszum"


def get(url: str):
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return r.content, json.loads(r.content)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    _, cfg = get(f"{SITE}/data/config.json")
    final, reg = cfg["szavossz"], cfg["ver"]   # versions of the final count and of the registry data
    files = {"ListasJkv.json": f"{SITE}/data/{final}/szavossz/ListasJkv.json",
             "ListakEsJeloltek.json": f"{SITE}/data/{reg}/ver/ListakEsJeloltek.json",
             "Szervezetek.json": f"{SITE}/data/{reg}/ver/Szervezetek.json",
             "Megyek.json": f"{SITE}/data/{reg}/ver/Megyek.json"}
    lines = []
    for name, url in files.items():
        body, data = get(url)
        if name == "ListasJkv.json" and (not all(x["feldar"] == 100.0 for x in data["list"])
                                         or any(x["oszint"] == "5" and x["jogeros"] != "I" for x in data["list"])):
            raise ValueError("the party-list result is not final")
        (OUT / name).write_bytes(body)
        lines.append(f"  - `{name}`: {url} ({len(body)} bytes, SHA-256 {hashlib.sha256(body).hexdigest()})")
    (OUT / "SOURCE.md").write_text(f"""# Hungarian parliamentary election 2026 — party-list results (National Election Office)

- **Publisher**: Nemzeti Választási Iroda (National Election Office, NVI), results site of the election of the
  members of the National Assembly of 12 April 2026 ({SITE}).
- **Files**:
{chr(10).join(lines)}
- **Content**: final, legally binding party-list protocol ("jogerős"): votes per party list and national minority
  list for Hungary and each county (Budapest included). Postal votes of voters without a Hungarian address
  ("levélszavazat", cast from abroad) are counted in the national result only, and given apart per list.
- **Kind of source**: official election result.
- **Reference date**: election of 12 April 2026.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: the information on the NVI website may be used freely without modification, citing the source
  ({TERMS}: "változtatás nélkül, a forrás megjelölésével szabadon felhasználhatók"). Raw files not versioned.
- **Reproduce**: `pipeline/download_nvi_ogy.py`, then `pipeline/transform_nvi_ogy.py`.
""", encoding="utf-8")
    print(OUT, "final version", final)
    return 0


if __name__ == "__main__":
    sys.exit(main())
