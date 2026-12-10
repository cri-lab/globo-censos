"""Download the official results of the 2023 National Council election by party (Swiss FSO, opendata.swiss).

File: sd-t-17.02-NRW2023-parteien-appendix.csv (dataset "eidg-wahlen-2023"): party strength for Switzerland, the
26 cantons and every commune, with notional voters ("fiktive Wählende") for Switzerland and the cantons and party
votes (list votes) for the communes.

Writes  data/raw/schweiz/bfs_nrw/{sd-t-17.02-NRW2023-parteien-appendix.csv, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_bfs_nrw.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "schweiz" / "bfs_nrw"
NAME = "sd-t-17.02-NRW2023-parteien-appendix.csv"
URL = f"https://ogd-static.voteinfo-app.ch/v4/ogd/{NAME}"
API = "https://opendata.swiss/api/3/action/package_show?id=eidg-wahlen-2023"
TERMS = "https://opendata.swiss/terms-of-use#terms_by"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = requests.get(API, timeout=60, headers={"User-Agent": "Mozilla/5.0"}).json()["result"]
    res = [r for r in meta["resources"] if (r.get("download_url") or r.get("url")) == URL]
    if not res or (res[0].get("rights") or res[0].get("license")) != TERMS:
        print(f"{NAME}: not found in the opendata.swiss record or terms changed", file=sys.stderr)
        return 1
    body = requests.get(URL, timeout=120).content
    (OUT / NAME).write_bytes(body)
    sha = hashlib.sha256(body).hexdigest()
    (OUT / "SOURCE.md").write_text(f"""# National Council election 2023 — results by party (Swiss Federal Statistical Office)

- **Publisher**: Federal Statistical Office (FSO / BFS), "Eidgenössische Wahlen 2023", opendata.swiss dataset
  `eidg-wahlen-2023` (https://opendata.swiss/de/dataset/eidg-wahlen-2023).
- **File**: `{NAME}` ({URL}); {len(body)} bytes, SHA-256 {sha}. Semicolon-separated; lines in UTF-8 or Windows-1252.
- **Content**: National Council election of 22 October 2023, one row per area (Schweiz, Kanton, Gemeinde) and party
  group (FSO party groups, "Übrige" = other lists). Party strength (`partei_staerke`, %) for every area; for
  Switzerland and the cantons the FSO's notional voters (`fiktive_waehlende`: each voter's list votes divided by the
  number of seats of the canton, so that cantons with different seat numbers can be added up); for the communes the
  party (list) votes (`stimmen_partei`). Swiss citizens abroad are counted in their canton (pseudo-communes
  "<canton>-Ausland-CH", numbers 19xxx, which have no territory).
- **Kind of source**: official election result.
- **Reference date**: election of 22 October 2023.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: opendata.swiss "Open use. Must provide the source." ({TERMS}). Source: FSO, Eidgenössische Wahlen 2023.
- **Reproduce**: `pipeline/download_bfs_nrw.py`, then `pipeline/transform_bfs_nrw.py`.
""", encoding="utf-8")
    print(f"{OUT / NAME}: {len(body)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
