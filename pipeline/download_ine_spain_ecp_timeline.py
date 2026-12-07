r"""Download older years of Spain's Continuous Population Statistics (INE ECP) by nationality and country of birth, for
the timeline (QUESTIONS.md Q84).

Same tables and filters as download_ine_spain_ecp.py (newest date), at 1 January of the years of config/timeline.yaml (`annual_years`)
that INE publishes (the ECP series start on 1 January 2002, recalculated by INE from the municipal registers).

Usage:  .venv\Scripts\python.exe pipeline/download_ine_spain_ecp_timeline.py
Writes data/raw/espana/ine_ecp_timeline/<year>/<id>.json and <id>_en.json (series with metadata, as served) + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import download_ine_spain_ecp as base  # noqa: E402

OUT = base.ROOT / "data" / "raw" / "espana" / "ine_ecp_timeline"

SOURCE_MD = """# INE (Spain) — Estadística Continua de Población (ECP), population at 1 January, older years

- **Publisher**: Instituto Nacional de Estadística (INE), Spain.
- **API**: {api}/DATOS_TABLA/<id>?date=<YYYY>0101&tip=AM&tv=356:15668&tv=18:451 (all ages, both sexes, series with
  metadata; Spanish and English editions). Table pages: https://www.ine.es/jaxiT3/Tabla.htm?t=<id>
- **Tables**: the same as `../ine_ecp/`:
{tables}
- **Reference dates**: 1 January of {years}.
- **Download date**: {today}
- **Licence / reuse**: INE open data, free reuse citing INE as the source (https://www.ine.es/dyngs/AYU/index.htm?cid=1304).
- **Use**: older figures for the timeline (QUESTIONS.md Q84); the newest date comes from `../ine_ecp/`.
- **Files** (SHA-256):
{files}
"""


def fetch(table: int, year: int, api: str) -> list:
    params = [("date", f"{year}0101"), ("tip", "AM")] + base.FILTERS
    r = requests.get(f"{api}/DATOS_TABLA/{table}", params=params, timeout=300)
    r.raise_for_status()
    data = json.loads(r.content)
    if not isinstance(data, list):
        raise RuntimeError(f"table {table} {year}: unexpected answer {str(data)[:200]}")
    return data


def main() -> int:
    years = yaml.safe_load((base.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["annual_years"]
    files, kept = [], []
    for year in years:
        if year < 2002:
            continue  # the ECP series start on 1 January 2002
        out = OUT / str(year)
        out.mkdir(parents=True, exist_ok=True)
        for t in base.TABLES:
            for api, suffix in ((base.API, ""), (base.API_EN, "_en")):
                data = fetch(t, year, api)
                refs = {base.ref_date(d["Fecha"]) for s in data for d in s["Data"]}
                if refs != {f"{year}-01-01"}:
                    raise RuntimeError(f"table {t}: reference dates {sorted(refs)} for {year}")
                path = out / f"{t}{suffix}.json"
                path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
                files.append(f"  - `{year}/{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}")
            print(year, t)
        kept.append(str(year))
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        api=base.API, tables="\n".join(f"  - {t}: {d}" for t, d in base.TABLES.items()), years=", ".join(kept),
        today=date.today().isoformat(), files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
