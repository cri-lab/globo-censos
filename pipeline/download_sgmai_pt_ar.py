"""Download the result of the Assembly of the Republic election of 18 May 2025 in Portugal (Ministry of Internal
Administration, SGMAI), election mode (QUESTIONS.md Q164).

The results site (https://www.eleicoes.mai.gov.pt/legislativas2025/) reads static JSON files; this saves the list of
parties and coalitions and the result of the country (domestic, `LOCAL-500000`), of the votes abroad
(`FOREIGN-600000`) and of every civil parish (`LOCAL-<DICOFRE>`, the official 6-digit district + municipality +
parish code that GISCO LAU 2024 uses: `PT_<DICOFRE>`), one answer per line as published. No licence is stated on the
site: the files are not versioned (.gitignore), regenerate them here.

Writes  data/raw/portugal/sgmai_ar2025/{parties-AR.json, results.jsonl} and SOURCE.md

Usage:  .venv\\Scripts\\python.exe pipeline/download_sgmai_pt_ar.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "portugal" / "sgmai_ar2025"
SITE = "https://www.eleicoes.mai.gov.pt/legislativas2025/"
STATIC = SITE + "assets/static/"
RESULT = STATIC + "territory-results/territory-results-{key}-AR.json"
HEADERS = {"User-Agent": "census-map-pipeline/1.0 (research; official statistics)"}
TOTALS = ["LOCAL-500000", "FOREIGN-600000"]


def get(url: str) -> bytes:
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=60, headers=HEADERS)
            r.raise_for_status()
            json.loads(r.content)
            return r.content
        except (requests.RequestException, ValueError):
            if attempt == 2:
                raise
            time.sleep(5)
    raise AssertionError


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "parties-AR.json").write_bytes(get(STATIC + "parties/parties-AR.json"))
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str).query("country == 'PT'")
    keys = TOTALS + [f"LOCAL-{rid[3:]}" for rid in sorted(cat["region_id"])]
    with open(OUT / "results.jsonl", "wb") as fh:
        for key in keys:
            body = get(RESULT.format(key=key))
            if json.loads(body)["territoryKey"] != key:
                raise ValueError(f"{key}: the answer is for another territory")
            fh.write(body.replace(b"\n", b"") + b"\n")
            time.sleep(0.1)
    sha = {n: hashlib.sha256((OUT / n).read_bytes()).hexdigest() for n in ("parties-AR.json", "results.jsonl")}
    (OUT / "SOURCE.md").write_text(f"""# Assembly of the Republic election 2025 — results (Portugal, Ministry of Internal Administration)

- **Publisher**: Portuguese Republic, Ministry of Internal Administration, Secretaria-Geral (SGMAI); results site
  {SITE} ("Legislativas 2025", election of the Assembly of the Republic of 18 May 2025).
- **Files** (static JSON files of the site, kept as published):
  - `parties-AR.json` (SHA-256 {sha['parties-AR.json']}): acronym and name of every party and coalition;
    {STATIC}parties/parties-AR.json
  - `results.jsonl` (SHA-256 {sha['results.jsonl']}): one answer per territory of {RESULT.format(key='<key>')}:
    `LOCAL-500000` (the country, domestic), `FOREIGN-600000` (the votes abroad) and the {len(keys) - 2} civil
    parishes `LOCAL-<DICOFRE>` (the parishes of GISCO LAU 2024, `PT_<DICOFRE>`).
- **Content**: votes per party or coalition (`resultsParty`, by acronym), blank and null votes, registered voters.
  The site publishes the provisional count (escrutínio provisório) of every parish, all of them counted; the general
  count (apuramento geral) published afterwards by the Comissão Nacional de Eleições is by constituency only.
- **Kind of source**: official election result (provisional count).
- **Reference date**: election of 18 May 2025.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: none stated on the results site. Shown with citation ("SGMAI, eleicoes.mai.gov.pt"); the files are
  not versioned.
- **Reproduce**: `pipeline/download_sgmai_pt_ar.py`, then `pipeline/transform_sgmai_pt_ar.py`.
""", encoding="utf-8")
    print(OUT, len(keys))
    return 0


if __name__ == "__main__":
    sys.exit(main())
