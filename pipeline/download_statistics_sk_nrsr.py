"""Download the official result of the 2023 election to the National Council of the Slovak Republic (Statistical
Office of the Slovak Republic, volby.statistics.sk), election mode (QUESTIONS.md Q164).

Keeps from the CSV archive only the party-vote tables: tab03a (Slovakia), tab03b (regions), tab03e (municipalities).
No reuse licence is stated on the election site: the CSVs are not versioned (.gitignore), regenerate them here.

Writes  data/raw/slovensko/statistics_nrsr/{NRSR2023_SK_tab03a.csv, ..._tab03b.csv, ..._tab03e.csv, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_statistics_sk_nrsr.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "slovensko" / "statistics_nrsr"
URL = "https://volby.statistics.sk/nrsr/nrsr2023/files/NRSR2023_SK_csv.zip"
KEEP = ["NRSR2023_SK_tab03a.csv", "NRSR2023_SK_tab03b.csv", "NRSR2023_SK_tab03e.csv"]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, timeout=600)
    r.raise_for_status()
    zsha = hashlib.sha256(r.content).hexdigest()
    lines = []
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        names = {Path(n).name: n for n in z.namelist()}
        for k in KEEP:
            body = z.read(names[k])
            (OUT / k).write_bytes(body)
            lines.append(f"  - `{k}`: {len(body)} bytes, SHA-256 {hashlib.sha256(body).hexdigest()}")
    (OUT / "SOURCE.md").write_text(f"""# National Council election 2023 — official results (Statistical Office of the Slovak Republic)

- **Publisher**: Statistical Office of the Slovak Republic (ŠÚ SR), election server volby.statistics.sk, election to
  the National Council of the Slovak Republic of 30 September 2023
  (https://volby.statistics.sk/nrsr/nrsr2023/sk/subory_na_stiahnutie.html).
- **File**: {URL} ({len(r.content)} bytes, SHA-256 {zsha}); kept from it:
{chr(10).join(lines)}
  (tab03a: votes per party in Slovakia; tab03b: per region (kraj); tab03e: per municipality (obec), with the
  6-digit statistical municipality code, as in GISCO LAU 2024 `SK_<code>`).
- **Content**: final result. Votes cast abroad (postal votes, region 9 / municipality 599999 "Cudzina") are part of
  the national total but of no region or municipality.
- **Kind of source**: official election result.
- **Reference date**: election of 30 September 2023.
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: none stated on the election site; shown with citation ("Štatistický úrad Slovenskej republiky,
  volby.statistics.sk"); the CSVs are not versioned.
- **Reproduce**: `pipeline/download_statistics_sk_nrsr.py`, then `pipeline/transform_statistics_sk_nrsr.py`.
""", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
