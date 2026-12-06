"""Download Portugal's religion in the 1991 census from INE's historical census series, for the year-2000 step of the
timeline (QUESTIONS.md Q125: the last official figures up to 2000; Portugal's last census before 2001 is the one of
15 April 1991).

INE indicator 0014361 "População (N.º) por Localização geográfica à data dos Censos (Série 1900; 1940 - 2021), Sexo e
Religião; Decenal" (source: INE, Recenseamento da população e habitação - séries históricas): the religion of every
census since 1940 by district / autonomous-region island, in five groups as INE publishes them for the whole series
(Católica, Outras cristãs, Outras religiões, Sem religião, Não resposta). Only the 1991 census, both sexes, every
place, Portuguese and English editions.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_portugal_census_historical_timeline.py
Writes data/raw/portugal/ine_census_historical_timeline/0014361.{meta,PT,EN}.json + SOURCE.md (versioned, small).
pipeline/transform_ine_portugal_census_historical_timeline.py reads it.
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

OUT = schema.RAW_DIR / "portugal" / "ine_census_historical_timeline"
API = "https://www.ine.pt/ine/json_indicador"
VARCD = "0014361"
YEAR = "1991"

SOURCE_MD = """# Statistics Portugal (INE) — religion in the 1991 census (historical census series)

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal), database (BDD); source of the
  indicator: "INE, Recenseamento da população e habitação - séries históricas".
- **Indicator**: {varcd} — {name}, last updated {updated}
  (https://www.ine.pt/xurl/indx/{varcd}; metadata https://www.ine.pt/xurl/metax/{varcd}).
- **API**: {api}/pindica.jsp?op=2&varcd={varcd}&Dim1=S7A{year}&Dim3=T&lang=PT|EN (JSON, no key).
- **Selection**: census of {year} (reference date 15 April 1991), every place of the series (Portugal, Continente,
  the 18 districts of the mainland, the Autonomous Regions of the Azores and Madeira and their 11 islands), both sexes
  (HM), every religion group.
- **Download date**: {today}
- **Use**: timeline step of the year 2000 (QUESTIONS.md Q125). INE's five groups are used as published. Checked
  against the 2001 census volume (table 6.48): for 2001 the series' "Sem religião" equals "Sem Religião" + "População
  que não respondeu" + the residents younger than 15, who were not asked (342,987 + 786,822 + 1,656,602 =
  2,786,411), and the series' total is the whole resident population; the web says so.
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
    for lang in ("PT", "EN"):
        data = get(f"{API}/pindica.jsp?op=2&varcd={VARCD}&Dim1=S7A{YEAR}&Dim3=T&lang={lang}")
        if not data[0].get("Sucesso") or YEAR not in data[0]["Dados"]:
            raise RuntimeError(f"{VARCD} {lang}: no data for {YEAR}: {str(data)[:300]}")
        files.append(write(OUT / f"{VARCD}.{lang}.json", data))
        print(f"{VARCD} {lang}: {YEAR}, {len(data[0]['Dados'][YEAR])} cells")
    (OUT / "SOURCE.md").write_text(
        SOURCE_MD.format(year=YEAR, varcd=VARCD, name=meta[0]["IndicadorNome"], updated=meta[0]["DataUltimaAtualizacao"],
                         api=API, today=date.today().isoformat(), files="\n".join(files)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
