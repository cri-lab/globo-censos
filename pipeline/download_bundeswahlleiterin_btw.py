"""Download the official final results of the 2025 Bundestag election (Die Bundeswahlleiterin, open data).

File: kerg2.csv, "Ergebnisse nach Wahlkreisen" in long format (federal territory, the 16 Länder and the 299
constituencies; first and second votes per party), final result of 14.03.2025.

Writes  data/raw/deutschland/bundeswahlleiterin_btw/{kerg2.csv, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_bundeswahlleiterin_btw.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "deutschland" / "bundeswahlleiterin_btw"
URL = "https://www.bundeswahlleiterin.de/bundestagswahlen/2025/ergebnisse/opendata/btw25/csv/kerg2.csv"
PAGE = "https://www.bundeswahlleiterin.de/bundestagswahlen/2025/ergebnisse/opendata.html"
LICENCE_LINE = "Datenlizenz Deutschland – Namensnennung – Version 2.0"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=120, headers={"User-Agent": "globo-censos data pipeline"})
    r.raise_for_status()
    body = r.content
    head = body[:2000].decode("utf-8-sig", errors="replace")
    if LICENCE_LINE not in head or "Endgültig" not in head:
        print("kerg2.csv: licence line or final status not found in the header", file=sys.stderr)
        return 1
    (OUT / "kerg2.csv").write_bytes(body)
    sha = hashlib.sha256(body).hexdigest()
    (OUT / "SOURCE.md").write_text(f"""# Bundestag election 2025 — official final result (Die Bundeswahlleiterin)

- **Publisher**: Die Bundeswahlleiterin (Federal Returning Officer), Wiesbaden — open data of the Bundestag election
  of 23 February 2025, {PAGE}
- **File**: `kerg2.csv` ({URL}); {len(body)} bytes, SHA-256 {sha}.
- **Content**: "Ergebnisse nach Wahlkreisen", final result (Endgültig, as of 14.03.2025), long format: one row per
  area (Bund = federal territory, Land, Wahlkreis), group (system groups: electorate, voters, invalid and valid votes;
  parties; individual candidates) and vote (1 = first vote for a constituency candidate, 2 = second vote for a party
  list). The second vote decides the strength of the parties in the Bundestag; it is the one shown on the map.
  Germans living abroad vote by post in their home constituency, so their votes are inside these totals.
- **Kind of source**: official election result.
- **Reference date**: election of 23 February 2025.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (https://www.govdata.de/dl-de/by-2-0), as stated
  in the file header. Attribution: "© Die Bundeswahlleiterin, Wiesbaden 2025".
- **Reproduce**: `pipeline/download_bundeswahlleiterin_btw.py`, then `pipeline/transform_bundeswahlleiterin_btw.py`.
""", encoding="utf-8")
    print(f"{OUT / 'kerg2.csv'}: {len(body)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
