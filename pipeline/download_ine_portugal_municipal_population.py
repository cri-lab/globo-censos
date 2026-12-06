"""Download the resident population of Portugal's 308 municipalities (INE annual estimates) for the F2 field of the
concelho geometry (PTCON2024, QUESTIONS.md Q105.1).

INE indicator 0008273 "Resident population (No.) by Place of residence (NUTS - 2013), Sex and Age group; Annual -
Statistics Portugal, Annual estimates of resident population": the same annual estimates (31 December; from 2021
onwards based on administrative sources) as 0012903, which stops at NUTS 2; 0008273 is published down to the
municipalities (CAOP 2020, the 308 municipalities in force since 2013) and its newest year is 2023, the reference date
of the municipal figures of foreign residents (indicator 0013219, 31 December 2023). Both sexes, all ages, every
place of residence of the newest year, Portuguese and English editions.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_portugal_municipal_population.py
Writes data/raw/portugal/ine_population_municipal/0008273.{meta,PT,EN}.json + SOURCE.md (versioned, small).
pipeline/population_ine_portugal_municipal.py reads it.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "portugal" / "ine_population_municipal"
API = "https://www.ine.pt/ine/json_indicador"
VARCD = "0008273"

SOURCE_MD = """# Statistics Portugal (INE) — resident population by municipality, annual estimates {year}

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal), database (BDD).
- **Indicator**: {varcd} — {name}, last updated {updated}
  (https://www.ine.pt/xurl/indx/{varcd}; metadata https://www.ine.pt/xurl/metax/{varcd}).
- **API**: {api}/pindica.jsp?op=2&varcd={varcd}&Dim1=S7A{year}&Dim3=T&Dim4=T&lang=PT|EN (JSON, no key).
- **Selection**: every place of residence (Portugal, NUTS 1-3 of NUTS 2013 and the 308 municipalities of the CAOP
  2020), both sexes (HM), all ages (Total), newest year {year}.
- **Download date**: {today}
- **Reference date**: 31 December {year} (annual estimates of resident population; from 2021 onwards based on
  administrative sources).
- **Use**: only the separate total-population field of Portugal's municipalities (PTCON2024 geometry, QUESTIONS.md
  Q105.1), never mixed with the shares of the map modes.
- **Licence**: INE's terms of use of its portal and database, which ask for the source to be cited ("Fonte: INE")
  (as ../ine_estimativas/SOURCE.md; exact terms to be confirmed in Phase 7). The figures are shown citing INE.
- **Files** (SHA-256):
{files}
"""


def get(url: str):
    r = requests.get(url, timeout=180)
    r.raise_for_status()
    return json.loads(r.content.decode("utf-8"))


def write(path: Path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return f"  - `{path.name}` — {hashlib.sha256(path.read_bytes()).hexdigest()}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = get(f"{API}/pindicaMeta.jsp?varcd={VARCD}&lang=EN")
    files = [write(OUT / f"{VARCD}.meta.json", meta)]
    year = meta[0]["UltimoPeriodo"]
    for lang in ("PT", "EN"):
        data = get(f"{API}/pindica.jsp?op=2&varcd={VARCD}&Dim1=S7A{year}&Dim3=T&Dim4=T&lang={lang}")
        if not data[0].get("Sucesso") or year not in data[0]["Dados"]:
            raise RuntimeError(f"{VARCD} {lang}: no data for {year}: {str(data)[:300]}")
        files.append(write(OUT / f"{VARCD}.{lang}.json", data))
        print(f"{VARCD} {lang}: {year}, {len(data[0]['Dados'][year])} cells")
    (OUT / "SOURCE.md").write_text(
        SOURCE_MD.format(year=year, varcd=VARCD, name=meta[0]["IndicadorNome"], updated=meta[0]["DataUltimaAtualizacao"],
                         api=API, today=date.today().isoformat(), files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
