"""Download Czechia's foreign residents by citizenship and kraj (ČSÚ DataStat dataset CIZ003) and the ČSÚ country
code list.

Newest official figures for Czechia's nationality (QUESTIONS.md Q55 answered by Q58). ČSÚ's yearly open dataset
290038 (31 December, by okres) ends with 2024 and is marked "bude ukončeno v roce 2026" (to be discontinued in 2026);
its successor in ČSÚ's DataStat database is
  CIZ003  Cizinci podle kraje, regionu soudržnosti a státního občanství
          (foreigners by kraj, cohesion region and citizenship), source: Directorate of the Alien Police Service
whose selection CIZ003T001 "Cizinci podle kraje a státního občanství" gives Czechia and the 14 kraje (plus "not
stated") by citizenship for the newest quarter-end date. FOREIGN RESIDENTS ONLY: Czech citizens are not in it.

The DataStat API serves the selection as JSON-stat 2.0 (codes and labels) and CSV; both are saved, the transform
reads the JSON-stat. Citizenship codes are those of ČSÚ code list 3228 (citizenship), downloaded in its Czech and
English editions from ČSÚ's classification system (iSMS) for the English names.

Usage:  .venv\\Scripts\\python.exe pipeline/download_czso_cizinci.py
Writes data/raw/cesko/czso_cizinci/CIZ003T001.json, CIZ003T001.csv, CIZ003.json (dataset definition),
cis3228_{cs,en}.csv, cis86_{cs,en}.csv + SOURCE.md.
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

OUT = schema.RAW_DIR / "cesko" / "czso_cizinci"
API = "https://data.csu.gov.cz/api"
DEFINITION = f"{API}/katalog/v1/sady/CIZ003"
SELECTION = f"{API}/dotaz/v1/data/vybery/CIZ003T001"
PAGE = "https://csu.gov.cz/pocet-cizincu-demograficke-udalosti"
DASHBOARD = "https://data.csu.gov.cz/datastat/dash?aPolozka=CIZ01"
TERMS = "https://csu.gov.cz/podminky_pro_vyuzivani_a_dalsi_zverejnovani_statistickych_udaju_csu"
CODELIST = ("https://apl2.czso.cz/iSMS/do_cis_export?kodcis={cis}&typdat=0&cisvaz=&datpohl=&cisjaz={lang}"
            "&format=2&separator=%2C")
CODELISTS = ("3228", "86")    # citizenship; countries (ISO numeric), for the codes 3228 lacks
LANGS = {"cs": 203, "en": 8260}
HEADERS = {"User-Agent": "census-globe-pipeline"}

SOURCE_MD = """# ČSÚ — Foreigners by kraj and citizenship (DataStat CIZ003, selection CIZ003T001), {date}

- **Publisher**: Český statistický úřad (ČSÚ, Czech Statistical Office), DataStat database; source of the figures:
  Directorate of the Alien Police Service (Ministry of the Interior).
- **Dataset**: CIZ003 «Cizinci podle kraje, regionu soudržnosti a státního občanství» (definition changed
  {changed}); selection CIZ003T001 «Cizinci podle kraje a státního občanství».
- **Pages**: {page} · {dashboard}
- **URLs**:
  - data (JSON-stat 2.0): {selection}
  - data (CSV): {selection}?format=CSV
  - dataset definition: {definition}
  - code lists 3228 (citizenship) and 86 (countries) of the ČSÚ classification system iSMS, Czech and
    English editions: {codelist}
- **Selection**: as published by the API (newest quarter-end date): Czechia, the 14 kraje and «Nezjištěno» (kraj
  not stated); every citizenship (ISO numeric codes of code list 3228) with the subtotals «Cizinci celkem», «Celkem
  EU27», «Ostatní země celkem».
- **Universe**: FOREIGN RESIDENTS ONLY — persons who are not Czech citizens (EU citizens included) registered by the
  Alien Police with a residence permit, long-term visa or temporary protection. Czech citizens are not included.
- **Reference date**: {date} (stock).
- **Download date**: {today}
- **Licence**: CC BY 4.0 — «Statistické informace Českého statistického úřadu zveřejněné prostřednictvím
  internetových stránek https://csu.gov.cz jsou licencovány v souladu s CC BY 4.0» ({terms}). Raw files versioned.
- **Replaces**: the yearly open dataset 290038 (31 December 2024, by okres), discontinued by ČSÚ in 2026.
- **Files** (SHA-256):
{files}
- Transform: `pipeline/transform_czso_cizinci.py`.
"""


def get(url: str) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=300)
    r.raise_for_status()
    return r.content


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for name, url in (("CIZ003.json", DEFINITION), ("CIZ003T001.json", SELECTION),
                      ("CIZ003T001.csv", SELECTION + "?format=CSV")):
        (OUT / name).write_bytes(get(url))
        files.append(OUT / name)
    for cis in CODELISTS:
        for lang, code in LANGS.items():
            path = OUT / f"cis{cis}_{lang}.csv"
            path.write_bytes(get(CODELIST.format(cis=cis, lang=code)))
            files.append(path)
    for old in [*OUT.glob("290038-*.zip"), *OUT.glob("290038-*.json")]:   # the discontinued dataset
        old.unlink()
    data = json.loads((OUT / "CIZ003T001.json").read_text(encoding="utf-8"))
    (day,) = data["dimension"]["CASQD"]["category"]["index"]
    changed = json.loads((OUT / "CIZ003.json").read_text(encoding="utf-8"))["casZmenyDefinice"][:10]
    (OUT / "SOURCE.md").write_text(
        SOURCE_MD.format(date=day, changed=changed, page=PAGE, dashboard=DASHBOARD, selection=SELECTION,
                         definition=DEFINITION, codelist=CODELIST.format(cis="3228|86", lang="203|8260"), terms=TERMS,
                         today=date.today().isoformat(),
                         files="\n".join(f"  - `{p.name}` — {hashlib.sha256(p.read_bytes()).hexdigest()}"
                                         for p in files)),
        encoding="utf-8")
    print("CIZ003T001:", day)
    return 0


if __name__ == "__main__":
    sys.exit(main())
