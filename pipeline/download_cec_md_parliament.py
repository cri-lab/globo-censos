"""Download the result of the parliamentary election of 28 September 2025 in the Republic of Moldova (Central Electoral
Commission, CEC), election mode (QUESTIONS.md Q164).

The CEC's results platform (pv.cec.md, "Rezultate preliminare") reads one JSON file, GetElectionResults.json on
pv-data.cec.md, with the votes per electoral competitor of the whole election (polling stations at home and abroad),
of the 37 first-level electoral districts (the 32 raioane, the municipalities of Chișinău and Bălți, ATU Gagauzia,
the administrative-territorial units of the Left Bank of the Dniester and the polling stations abroad), of the five
sectors of Chișinău, and per country abroad. The names of the competitors are in the platform's own page code (a
JSON list inside one of its JavaScript files), which is saved as published.

Writes  data/raw/moldova/cec_parliament2025/{GetElectionResults.json, competitors.json, SOURCE.md}
        (the JSON files are not versioned: no licence is stated)

Usage:  .venv\\Scripts\\python.exe pipeline/download_cec_md_parliament.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "moldova" / "cec_parliament2025"
PAGE = "https://pv.cec.md/preliminare"
SITE = "https://pv.cec.md"
RESULTS = "https://pv-data.cec.md/GetElectionResults.json"
HEADERS = {"User-Agent": "census-map-pipeline/1.0 (research; official statistics)"}
COMPETITORS = re.compile(r"JSON\.parse\('(\[\{\"CompetitorId\".*?\])'\)", re.S)


def competitors(session: requests.Session) -> tuple[str, list[dict]]:
    """The competitor list embedded in the results page's scripts: (script URL, list)."""
    page = session.get(PAGE, timeout=120)
    page.raise_for_status()
    for path in sorted(set(re.findall(r"/_next/static/chunks/[^\"']+\.js", page.content.decode("utf-8")))):
        js = session.get(SITE + path, timeout=120)
        js.raise_for_status()
        m = COMPETITORS.search(js.content.decode("utf-8"))
        if m:
            # The list is a JavaScript string literal: undo its escapes (\xNN, \uNNNN, \', \\) before reading the JSON.
            text = re.sub(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|'|\\)",
                          lambda e: "\\" if e.group(1) == "\\" else "'" if e.group(1) == "'"
                          else chr(int(e.group(1)[1:], 16)), m.group(1))
            return SITE + path, json.loads(text)
    raise RuntimeError("competitor list not found in the page's scripts")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers.update(HEADERS)
    r = s.get(RESULTS, timeout=300)
    r.raise_for_status()
    res = json.loads(r.content.decode("utf-8-sig"))
    rounds = {x["ElectionRoundId"] for x in res["Circumscriptions"]}
    if len(rounds) != 1:
        raise RuntimeError(f"several election rounds in the file: {rounds}")
    (OUT / "GetElectionResults.json").write_bytes(r.content)
    script, comps = competitors(s)
    ids = {x["ElectionCompetitorId"] for x in res["Circumscriptions"]}
    if not ids <= {c["CompetitorId"] for c in comps}:
        raise RuntimeError("competitors without a name")
    (OUT / "competitors.json").write_text(json.dumps(comps, ensure_ascii=False, indent=1), encoding="utf-8")
    country = [x for x in res["Circumscriptions"] if x["Type"] == 1]
    processed = f"{country[0]['TotalBalotsProcessed']} of {country[0]['TotalBalots']}"
    (OUT / "SOURCE.md").write_text(f"""# Parliamentary election 2025 — results by raion (Republic of Moldova)

- **Publisher**: Central Electoral Commission of the Republic of Moldova (CEC), results platform "Rezultate
  preliminare", {PAGE}
- **Files**:
  - `GetElectionResults.json` = {RESULTS} ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}):
    election round {rounds.pop()}, per electoral competitor and area: polling stations, polling stations processed
    ({processed} for the whole election), valid votes of the area and votes of the competitor. Area types (`Type`):
    0 = the polling stations in Moldova, 1 = the whole election (Moldova and abroad), 2 = the 37 first-level electoral
    districts (`KeyId`: 2 Chișinău, 3 Bălți, 5–36 the raioane, 37 ATU Gagauzia, 14721 administrative-territorial
    units of the Left Bank of the Dniester, 14722 polling stations abroad), 3 = the five sectors of Chișinău,
    4 = one other aggregate, 5 = countries abroad.
  - `competitors.json`: the list of the 23 electoral competitors (id, short name, Romanian and Russian name), read
    from the platform's script {script}.
  - The district codes (`KeyId` → ISO 3166-2 code `mapID`) are also in the platform's scripts; they are written in
    `pipeline/transform_cec_md_parliament.py` with the district names.
- **Kind of source**: official election result (results platform of the electoral commission, all protocols
  processed; the national shares are those of the CEC's final result, e.g. PAS 50.20 %).
- **Reference date**: election of 28 September 2025.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: none stated; the raw JSON files are not versioned (regenerate them with the download script) and the
  source is cited.
- **Reproduce**: `pipeline/download_cec_md_parliament.py`, then `pipeline/transform_cec_md_parliament.py`.
""", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
