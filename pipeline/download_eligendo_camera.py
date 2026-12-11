"""Download the official result of the Italian Chamber of Deputies election of 25 September 2022 (Ministero
dell'Interno, Eligendo open data) and ISTAT's list of comuni (to give the comuni, published by name, their ISTAT
code), election mode (QUESTIONS.md Q164).

No reuse licence is stated on the Eligendo open-data pages: the files are not versioned (.gitignore).

Writes  data/raw/italia/eligendo_camera/{camera-20220925.zip, Elenco-comuni-italiani.csv, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_eligendo_camera.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "italia" / "eligendo_camera"
ZIP = "https://elezionistorico.interno.gov.it/daithome/documenti/opendata/camera/camera-20220925.zip"
ISTAT = "https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv"
UA = {"User-Agent": "Mozilla/5.0 (globo-censos pipeline)"}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for url, name in ((ZIP, "camera-20220925.zip"), (ISTAT, "Elenco-comuni-italiani.csv")):
        r = requests.get(url, timeout=300, headers=UA)
        r.raise_for_status()
        (OUT / name).write_bytes(r.content)
        lines.append(f"  - `{name}` ({url}); {len(r.content)} bytes, SHA-256 {hashlib.sha256(r.content).hexdigest()}")
    (OUT / "SOURCE.md").write_text(f"""# Chamber of Deputies election 2022 — official results by comune (Ministero dell'Interno, Eligendo)

- **Publisher**: Ministero dell'Interno, Dipartimento per gli Affari Interni e Territoriali, Eligendo / archivio
  storico delle elezioni, open data (https://elezionistorico.interno.gov.it/), election of 25 September 2022.
- **Files**:
{chr(10).join(lines)}
  The zip holds `camera2022_Italia_LivComune.csv` (list votes in every comune of the 27 constituencies "Italia",
  by single-member college: large cities are split between colleges), `camera2022_VAosta_LivComune.csv` (Valle
  d'Aosta, single-member: votes per candidate and symbol), and the abroad constituency (`camera2022_Estero*`).
  `Elenco-comuni-italiani.csv` is ISTAT's list of comuni (codes and names; ISTAT, CC BY 3.0 IT).
- **Content**: final result. The national figure used is the one the ministry gives for the territory "Italia"
  (proportional list votes, Valle d'Aosta and abroad excluded: they are separate constituencies with other ballots);
  Valle d'Aosta's comuni are shown with their symbols as published.
- **Kind of source**: official election result.
- **Reference date**: election of 25 September 2022.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: none stated on the Eligendo open-data pages; shown with citation ("Ministero dell'Interno -
  Eligendo"); the files are not versioned.
- **Reproduce**: `pipeline/download_eligendo_camera.py`, then `pipeline/transform_eligendo_camera.py`.
""", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
