"""Download English and native-language labels of the larger European settlements from Wikidata.

They give the municipal level (LAU 2024) its English exonyms ("Rome" for Roma, "Warsaw" for Warszawa, "Copenhagen"
for København), so the place search finds a city by its English name and the panel shows it, the official name
staying in `name` (CLAUDE.md: exonyms come from a downloaded, cited source). The matching is done by
pipeline/transform_boundaries_gisco_lau.py: an item names a LAU unit when its point lies inside the unit and its
label in a language of the country is the unit's official name.

One query per country (the whole of Europe at once times out): items of that country (P17) with a population
(P1082) of at least MIN_POPULATION, a coordinate (P625), the English label and the labels in the country's
languages.

Usage:  .venv\\Scripts\\python.exe pipeline/download_wikidata_lau_labels.py [CC ...]

Writes:
  data/raw/wikidata/lau_labels/<CC>.csv    (SPARQL CSV result per country, untransformed)
  data/raw/wikidata/lau_labels/SOURCE.md
"""
from __future__ import annotations

import sys
import time
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "wikidata" / "lau_labels"
URL = "https://query.wikidata.org/sparql"
MIN_POPULATION = 20000
# GISCO country code of the LAU geometry -> (ISO 3166-1 alpha-2, label languages)
COUNTRIES: dict[str, tuple[str, list[str]]] = {
    "AL": ("AL", ["sq"]), "AT": ("AT", ["de"]), "BE": ("BE", ["nl", "fr", "de"]), "BG": ("BG", ["bg"]),
    "CH": ("CH", ["de", "fr", "it", "rm"]), "CY": ("CY", ["el", "tr"]), "CZ": ("CZ", ["cs"]), "DE": ("DE", ["de"]),
    "DK": ("DK", ["da"]), "EE": ("EE", ["et"]), "EL": ("GR", ["el"]), "ES": ("ES", ["es", "ca", "eu", "gl"]),
    "FI": ("FI", ["fi", "sv"]), "FR": ("FR", ["fr"]), "HR": ("HR", ["hr"]), "HU": ("HU", ["hu"]),
    "IE": ("IE", ["en", "ga"]), "IS": ("IS", ["is"]), "IT": ("IT", ["it", "de"]), "LI": ("LI", ["de"]),
    "LT": ("LT", ["lt"]), "LU": ("LU", ["lb", "fr", "de"]), "LV": ("LV", ["lv"]), "MK": ("MK", ["mk"]),
    "MT": ("MT", ["mt", "en"]), "NL": ("NL", ["nl"]), "NO": ("NO", ["nb", "nn", "no"]), "PL": ("PL", ["pl"]),
    "PT": ("PT", ["pt"]), "RO": ("RO", ["ro"]), "RS": ("RS", ["sr", "sr-el"]), "SE": ("SE", ["sv"]),
    "SI": ("SI", ["sl"]), "SK": ("SK", ["sk"]),
}
QUERY = """SELECT ?item ?pop ?coord ?en ?native WHERE {{
  ?country wdt:P297 "{iso}" .
  ?item wdt:P17 ?country ; wdt:P1082 ?pop ; wdt:P625 ?coord .
  FILTER(?pop >= {min_pop} && ?pop < {max_pop})
  ?item rdfs:label ?en . FILTER(LANG(?en) = "en")
  ?item rdfs:label ?native . FILTER(LANG(?native) IN ({langs}))
}}"""

SOURCE_MD = """# Wikidata — English and native labels of European settlements (for LAU exonyms)

- **URL**: {url} (SPARQL endpoint; one query per country, template below)
- **Download date**: {fecha}
- **Licence**: CC0 1.0 (Wikidata structured data, https://www.wikidata.org/wiki/Wikidata:Licensing)
- **Reference year**: current Wikidata state at download date
- **Use**: English exonyms (`name_en`) of LAU 2024 units (pipeline/transform_boundaries_gisco_lau.py): an item names
  a unit when its coordinate lies inside the unit and one of its native labels is the unit's official name.
  No figure is taken from Wikidata; the population only filters the query (>= {min_pop}).
- **Countries and label languages**: {countries}

```sparql
{query}
```
"""


# Population bands queried one at a time (a large country in one query runs past the endpoint's time limit).
BANDS = [(MIN_POPULATION, 40000), (40000, 100000), (100000, 10**9)]


def fetch_band(iso: str, langs: list[str], lo: int, hi: int) -> str:
    q = QUERY.format(iso=iso, min_pop=lo, max_pop=hi, langs=", ".join(f'"{x}"' for x in langs))
    status = "no answer"
    for attempt in range(4):
        try:
            r = requests.get(URL, params={"query": q},
                             headers={"User-Agent": "census-map-pipeline/0.1", "Accept": "text/csv"}, timeout=300)
            status = f"HTTP {r.status_code}"
            if r.status_code == 200 and r.text.startswith("item,"):
                return r.text
        except requests.RequestException as e:
            status = type(e).__name__
        time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"{iso} {lo}-{hi}: {status}")


def fetch(iso: str, langs: list[str]) -> str:
    """CSV of every band, one header."""
    parts = [fetch_band(iso, langs, lo, hi) for lo, hi in BANDS]
    return parts[0] + "".join(p.split("\n", 1)[1] for p in parts[1:])


def main(argv: list[str]) -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for cc in argv or sorted(COUNTRIES):
        if not argv and (OUT_DIR / f"{cc}.csv").is_file() and "--refresh" not in argv:
            continue  # already downloaded (pass the country codes to download again)
        iso, langs = COUNTRIES[cc]
        text = fetch(iso, langs)
        (OUT_DIR / f"{cc}.csv").write_text(text, encoding="utf-8")
        print(cc, text.count("\n") - 1, "rows")
        time.sleep(1)
    (OUT_DIR / "SOURCE.md").write_text(SOURCE_MD.format(
        url=URL, fecha=date.today().isoformat(), min_pop=MIN_POPULATION,
        countries=", ".join(f"{k} ({'/'.join(v[1])})" for k, v in sorted(COUNTRIES.items())),
        query=QUERY.format(iso="<ISO>", min_pop="<band low>", max_pop="<band high>", langs="<languages>")), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
