"""Download the result of the Chamber of Deputies election of 8 October 2023 in Luxembourg (Government of Luxembourg,
elections.public.lu; published on data.public.lu), election mode (QUESTIONS.md Q164).

The dataset "Elections législatives 2023 (données officieuses)" (CC0) gives, in one XML file, the votes per list of the
country, the four constituencies, the cantons and the 100 communes (postal votes included). The official general
count ("Elections législatives 2023 (résultats officiels)") is published only as PDF minutes per constituency.

Writes  data/raw/luxembourg/legislatives2023/leg2023.xml and SOURCE.md

Usage:  .venv\\Scripts\\python.exe pipeline/download_lu_legislatives.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "luxembourg" / "legislatives2023"
PAGE = "https://data.public.lu/fr/datasets/elections-legislatives-2023-donnees-officieuses/"
URL = ("https://download.data.public.lu/resources/elections-legislatives-2023-donnees-officieuses/20231009-102942/"
       "leg-2023-10-08-22-57-35-939.xml")
HEADERS = {"User-Agent": "census-map-pipeline/1.0 (research; official statistics)"}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=300, headers=HEADERS)
    r.raise_for_status()
    (OUT / "leg2023.xml").write_bytes(r.content)
    (OUT / "SOURCE.md").write_text(f"""# Chamber of Deputies election 2023 — results by commune (Luxembourg)

- **Publisher**: Government of the Grand Duchy of Luxembourg (elections.public.lu), published on the national open data
  portal: dataset "Elections législatives 2023 (données officieuses)", {PAGE}
- **File**: `leg2023.xml` = {URL} ({len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}), XML of
  2023-10-08 22:57 with `typeResultat` OFFICIEUX (provisional count of all 739 polling stations).
- **Content**: per entity (country, the 4 constituencies, 13 cantons, 100 communes): registered voters, ballots
  (polling station and postal), and per list its total votes (`suffragesTotal` = list votes + preferential votes;
  every voter has as many votes as the constituency has seats: 23 Sud, 21 Centre, 9 Nord, 7 Est) and the share of
  the votes cast (`pourcentage`); the country also has weighted figures. The official general count is published
  only as PDF minutes ("Elections législatives 2023 (résultats officiels)").
- **Kind of source**: official election result (provisional count).
- **Reference date**: election of 8 October 2023.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: Creative Commons CC0 (data.public.lu).
- **Reproduce**: `pipeline/download_lu_legislatives.py`, then `pipeline/transform_lu_legislatives.py`.
""", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
