r"""Download the INSEE census RP 2023 tables of the overseas collectivities (Saint-Pierre-et-Miquelon).

Saint-Pierre-et-Miquelon is part of France but outside NUTS and outside the RP 2023 "DS_RP_TD_*" files of
download_insee_rp2023.py (France without Mayotte). INSEE publishes its census figures, with those of
Saint-Barthélemy and Saint-Martin, in separate "collectivités d'outre-mer" tables of the same releases
(https://www.insee.fr/fr/information/2409270):

  TD_NAT_AGESEX_PRINC_COM_2023          (NAT1) population by sex, age and nationality type: French / foreign
                                        page https://www.insee.fr/fr/statistiques/9005391
  TD_IMMI_AGESEXEMPSTA_PRINC_COM_2023   (IMG1A/IMG2A) population by sex, age, activity and immigrant status
                                        page https://www.insee.fr/fr/statistiques/9005340

Both cover the communes 97501 Miquelon-Langlade, 97502 Saint-Pierre, 97701 Saint-Barthélemy and 97801
Saint-Martin, reference date 1 January 2023, in the same long SDMX-like layout and with the same codes as the
national files. Licence: Licence Ouverte / Open Licence 2.0 (Etalab). Small files: all versioned.

Usage:
  .venv\Scripts\python.exe pipeline/download_insee_rp2023_com.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

BASE = "https://www.insee.fr/fr/statistiques/fichier"
PAGE_INDEX = "https://www.insee.fr/fr/information/2409270"
# (page id, file)
FILES = [
    ("9005391", "TD_NAT_AGESEX_PRINC_COM_2023.parquet"),
    ("9005340", "TD_IMMI_AGESEXEMPSTA_PRINC_COM_2023.parquet"),
]
RAW = schema.RAW_DIR / "france" / "insee_rp2023_com"
UA = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}

SOURCE_MD = """# INSEE — Recensement de la population 2023: overseas collectivities (Saint-Pierre-et-Miquelon)

- **Pages**: {index} («Résultats statistiques des collectivités d'outre-mer»); files listed on
  https://www.insee.fr/fr/statistiques/9005391 («Nationalité en 2023», collectivités d'outre-mer) and
  https://www.insee.fr/fr/statistiques/9005340 («Immigration en 2023», collectivités d'outre-mer), published
  25 June 2026. Files: `{base}/<page id>/<file>`.
- **Download date**: {downloaded}
- **Licence**: Licence Ouverte / Open Licence 2.0 (Etalab); source: Insee, Recensement de la population 2023,
  exploitation principale.
- **Reference date**: 1 January 2023; values are weighted census estimates (not integers).
- **Geography**: communes 97501 Miquelon-Langlade and 97502 Saint-Pierre (Saint-Pierre-et-Miquelon), 97701
  Saint-Barthélemy, 97801 Saint-Martin (GEO_OBJECT = COM).
- **Datasets** (long layout: GEO, GEO_OBJECT, AGE, SEX, OBS_VALUE; same codes as the national files of
  `data/raw/france/insee_rp2023`, whose `*.range.json` code lists give the labels):
  - `TD_NAT_AGESEX_PRINC_COM_2023` (NAT1): NATIONALITY_TYPE 100 = foreign, 250 = French.
  - `TD_IMMI_AGESEXEMPSTA_PRINC_COM_2023` (IMG1A/IMG2A): IMMI 0 = non-immigrant, 1 = immigrant (born abroad as a
    foreigner, INSEE definition).
- **Files** (SHA-256):
{files}
- **Reproduce**: `pipeline/download_insee_rp2023_com.py`; transform `pipeline/transform_insee_rp2023_spm.py`.
"""


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    lines = []
    for page, name in FILES:
        r = requests.get(f"{BASE}/{page}/{name}", headers=UA, timeout=120)
        r.raise_for_status()
        if not r.content.startswith(b"PAR1"):
            raise ValueError(f"{name}: not a Parquet file")
        (RAW / name).write_bytes(r.content)
        lines.append(f"  - `{name}` ({len(r.content)} bytes, {hashlib.sha256(r.content).hexdigest()})")
        print(RAW / name, len(r.content), "bytes")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(index=PAGE_INDEX, base=BASE, downloaded=dt.date.today().isoformat(),
                                                    files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
