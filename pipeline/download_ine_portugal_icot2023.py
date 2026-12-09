"""Download Statistics Portugal's (INE) ICOT 2023 survey tables (self-declared ethnic group).

ICOT 2023, "Inquérito às Condições de Vida, Origens e Trajetórias da População Residente" (Survey on Living
Conditions, Origins and Trajectories of the Resident Population), press release of 22 December 2023:
  https://www.ine.pt/xportal/xmain?xpid=INE&xpgid=ine_destaques&DESTAQUESdest_boui=625453580&DESTAQUESmodo=2
The census does not ask about ethnicity in Portugal; this sample survey is the only official figure. Table 1
("Quadro 1") gives people aged 18 to 74 by self-declared ethnic group, in thousands, for Portugal and the NUTS 2
regions (NUTS 2013). The press release offers the tables workbook in Portuguese (Quadros_ICOT2023_rev.xlsx, the
labels kept as published) and in English (Tables_ICOT2023_rev.xlsx, INE's own English edition, used for the display
names). Both are fetched from the attachment links of the press release page (no key).

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_portugal_icot2023.py
Writes data/raw/portugal/ine_icot2023/Quadros_ICOT2023_rev.xlsx, Tables_ICOT2023_rev.xlsx + SOURCE.md.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "portugal" / "ine_icot2023"
PAGE = ("https://www.ine.pt/xportal/xmain?xpid=INE&xpgid=ine_destaques&DESTAQUESdest_boui=625453580"
        "&DESTAQUESmodo=2")
ATTACH = "https://www.ine.pt/ngt_server/attachfileu.jsp?look_parentBoui={boui}&att_display=n&att_download=y"
# Attachment ids of the "Quadros/Tables" Excel links on the Portuguese (xlang=pt) and English pages.
HEADERS = {"User-Agent": "Mozilla/5.0 (census-globe-pipeline)"}   # as download_ine_portugal_foreign_residents.py
FILES = {"Quadros_ICOT2023_rev.xlsx": "643800280", "Tables_ICOT2023_rev.xlsx": "643800914"}

SOURCE_MD = """# Statistics Portugal (INE) — ICOT 2023 survey: people aged 18 to 74 by self-declared ethnic group

- **Publisher**: Instituto Nacional de Estatística (INE, Statistics Portugal).
- **Publication**: "Inquérito às Condições de Vida, Origens e Trajetórias da População Residente – 2023" (ICOT 2023),
  press release of 22 December 2023: {page} (Portuguese edition: add `&xlang=pt`).
  Table 1 rectified by INE on 21 June 2024 (marital status percentages only).
- **Table used**: Quadro 1 / Table 1 — "People aged 18 to 74, by Ethnic group and NUTS 2 region (NUTS 2013), ...,
  2023"; only the "Portugal" row (country level) is used, in thousands of persons.
- **Downloads**: {links}
- **Download date**: {today}
- **Reference year**: 2023 (fieldwork January to August 2023).
- **Survey caveats** (INE's methodological note): sample survey of 35,035 dwellings (21,608 complete interviews), one
  person per dwelling; universe = residents aged 18 to 74; ethnic group is self-classification; results calibrated
  to the resident population estimates of 31 December 2022. Estimates carry a margin of error; cells of low
  reliability are flagged and cells above the quality threshold are suppressed ("x"), which is why only the
  country row is used. INE notes that due to rounding and non-response the total may differ from the sum of the
  groups (Portugal: total 7,585.0 thousand, groups 6,917.4 thousand).
- **Licence**: INE's terms of use of its portal, which ask for the source to be cited ("Fonte: INE"); the exact terms
  are to be confirmed (Phase 7). The figures are shown citing INE.
- **Files** (SHA-256):
{files}
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines, links = [], []
    for name, boui in FILES.items():
        url = ATTACH.format(boui=boui)
        r = requests.get(url, headers=HEADERS, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"PK"):
            raise RuntimeError(f"{name}: not an xlsx workbook ({r.headers.get('Content-Type')})")
        (OUT / name).write_bytes(r.content)
        lines.append(f"  - `{name}` — {hashlib.sha256(r.content).hexdigest()}")
        links.append(f"`{name}` {url}")
        print(name, len(r.content), "bytes")
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(page=PAGE, links="; ".join(links), today=date.today().isoformat(),
                                                    files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
