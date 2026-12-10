"""Download the official result of the Slovenian National Assembly election of 22 March 2026 (State Election
Commission, DVK), election mode (QUESTIONS.md Q164). Only the national result is used (the commission publishes
electoral districts, not municipalities).

No reuse licence is stated: the JSON is not versioned (.gitignore); regenerate it here.

Writes  data/raw/eslovenia/dvk_dz/{rezultati.json, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_dvk_dz.py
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

OUT = schema.RAW_DIR / "eslovenia" / "dvk_dz"
URL = "https://volitve.dvk-rs.si/dz2026/data/rezultati.json"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=120)
    r.raise_for_status()
    (OUT / "rezultati.json").write_bytes(r.content)
    stamp = json.loads(r.content)["datum"]
    (OUT / "SOURCE.md").write_text(f"""# National Assembly election 2026 — official result (State Election Commission of Slovenia)

- **Publisher**: Državna volilna komisija (DVK), results site https://volitve.dvk-rs.si/dz2026/ (election to the
  National Assembly of 22 March 2026).
- **File**: `rezultati.json` ({URL}); {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()};
  results timestamp {stamp}.
- **Content**: votes per list for Slovenia (`slovenija`, postal votes and votes from abroad included) and per
  electoral district; only the national figures are used.
- **Kind of source**: official election result.
- **Reference date**: election of 22 March 2026.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: none stated; shown with citation ("Državna volilna komisija"); the file is not versioned.
- **Reproduce**: `pipeline/download_dvk_dz.py`, then `pipeline/transform_dvk_dz.py`.
""", encoding="utf-8")
    print(OUT, stamp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
