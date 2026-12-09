"""Download INE Spain's ECEPOV-2021 tables of the most frequent initial language (lengua inicial más frecuente).

Encuesta de Características Esenciales de la Población y las Viviendas 2021 (ECEPOV-2021), a sample survey of the
2021 census programme (reference date 1 January 2021). Tables "Personas según la lengua inicial más frecuente por
sexo, grupo de edad y lugar de nacimiento (España/Otro país)" from the INEbase index
https://www.ine.es/dynt3/inebase/es/index.htm?padre=9008 :
  55485          whole of Spain           (section "Datos nacionales > Lengua inicial", padre=9012)
  55528-55546    19 autonomous communities and cities, INE code order 01-19 (padre=9019)
  55673-55724    52 provinces, INE code order 01-52 (padre=9008&capsel=9027)
The index pages are saved too: the table titles they list (place name first) document which table is which place.

Usage:  .venv\\Scripts\\python.exe pipeline/download_ine_spain_ecepov2021.py
Writes data/raw/espana/ine_ecepov2021/<id>.json (Spanish edition; INE's English edition keeps the Spanish language
names, so it is not downloaded), index_*.html, + SOURCE.md. Polite: one request at a time with a pause; stops on any error.
"""
from __future__ import annotations

import hashlib
import sys
import time
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "espana" / "ine_ecepov2021"
API = "https://servicios.ine.es/wstempus/js/ES"
INDEX = "https://www.ine.es/dynt3/inebase/es/index.htm?padre={padre}&capsel={capsel}"
INDEX_PAGES = {"national": (9012, 9012), "communities": (9019, 9019), "provinces": (9008, 9027)}
NATIONAL = [55485]
COMMUNITIES = list(range(55528, 55547))
PROVINCES = list(range(55673, 55725))
PAUSE = 1.0

SOURCE_MD = """# INE (Spain) — ECEPOV-2021, most frequent initial language (lengua inicial más frecuente)

- **Publisher**: Instituto Nacional de Estadística (INE), Spain.
- **Survey**: Encuesta de Características Esenciales de la Población y las Viviendas 2021 (ECEPOV-2021), a
  **sample survey** of the 2021 census programme. Figures are survey estimates (grossed up to the population).
- **Reference date**: 1 January 2021.
- **Variable**: "Lengua inicial más frecuente" (most frequent initial language). Each person is counted once: INE
  publishes single languages, the most frequent pairs (e.g. "Castellano y catalán") and "Otra" (all other answers),
  which add up to the published "Total" up to the rounding of a few persons. The languages listed differ by
  province/community; a few provincial cells are empty (not published): the transform keeps those people as one
  row, "Not published (suppressed cells: total minus published languages)", never split or estimated.
- **Tables** (INEbase index https://www.ine.es/dynt3/inebase/es/index.htm?padre=9008, table pages
  https://www.ine.es/jaxiT3/Tabla.htm?t=<id>):
  - 55485: whole of Spain;
  - 55528-55546: the 19 autonomous communities and cities (INE code order 01-19);
  - 55673-55724: the 52 provinces (INE code order 01-52).
  The titles of the index pages saved here (index_*.html) name the place of each table.
- **API**: {api}/DATOS_TABLA/<id>?nult=1&tip=AM (series with metadata). INE's English edition keeps the Spanish
  language names; the English labels are plain translations (pipeline/transform_ine_spain_ecepov2021.py, EN_LABELS).
- **Download date**: {today}
- **Licence / reuse**: INE open data, reusable under INE's conditions of reuse
  (https://www.ine.es/dyngs/AYU/index.htm?cid=1304: free reuse citing INE as the source).
- **Files** (SHA-256):
{files}
"""


def get(session: requests.Session, url: str) -> bytes:
    r = session.get(url, timeout=120)
    r.raise_for_status()
    time.sleep(PAUSE)
    return r.content


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "globo-censos data pipeline (research; contact via repository)"
    written = []
    for name, (padre, capsel) in INDEX_PAGES.items():
        path = OUT / f"index_{name}.html"
        try:
            path.write_bytes(get(s, INDEX.format(padre=padre, capsel=capsel)))
        except requests.exceptions.SSLError as e:
            # www.ine.es serves an incomplete certificate chain that Python's CA bundle cannot verify (the API host
            # servicios.ine.es is fine). Certificate checks are never disabled: the index pages are documentation
            # only, so a copy saved with the system's TLS stack (Windows curl) is kept if present.
            if not path.exists():
                raise SystemExit(f"{path.name}: {e}; save {INDEX.format(padre=padre, capsel=capsel)} there by hand")
            print(f"{path.name}: kept the existing copy ({type(e).__name__})")
        written.append(path)
    for t in NATIONAL + COMMUNITIES + PROVINCES:
        body = get(s, f"{API}/DATOS_TABLA/{t}?nult=1&tip=AM")
        if not body.lstrip().startswith(b"["):
            raise SystemExit(f"table {t}: unexpected answer {body[:120]!r}")
        path = OUT / f"{t}.json"
        path.write_bytes(body)
        written.append(path)
        print(t, "ok")
    files = "\n".join(f"  - `{p.name}` {hashlib.sha256(p.read_bytes()).hexdigest()}" for p in written)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(api=API, today=date.today().isoformat(),
                                                    files=files), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
