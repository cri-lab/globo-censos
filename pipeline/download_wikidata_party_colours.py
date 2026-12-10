"""Download the colours of political parties from Wikidata (property P465, "sRGB colour hex triplet").

For each country of the election mode: every item of a party type (political party, coalition, electoral
alliance...) with that country (P17) and a colour, with its English label, short names (P1813) and its labels and
aliases in the country's languages and English. Used only to colour the parties of the election mode with the colour
they are known by (pipeline/party_colours.py); never as map data.

Writes  data/raw/world/wikidata_party_colours/{<ISO>.csv, SOURCE.md}

Usage:  .venv\\Scripts\\python.exe pipeline/download_wikidata_party_colours.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "world" / "wikidata_party_colours"
SPARQL = "https://query.wikidata.org/sparql"
HEADERS = {"Accept": "text/csv", "User-Agent": "globo-censos-pipeline/1.0 (open census map; party colours)"}
# Party-like item types (and their subclasses: "social democratic party"...): political party, coalition, electoral alliance, political alliance, parliamentary group,
# list of candidates
TYPES = ["Q7278", "Q2659904", "Q1393724", "Q22927613", "Q6138528", "Q1052584"]
# ISO code -> (Wikidata item of the country, label languages)
COUNTRIES = {
    "AT": ("Q40", "de"), "BE": ("Q31", "nl fr de"), "BG": ("Q219", "bg"), "CH": ("Q39", "de fr it rm"),
    "CY": ("Q229", "el tr"), "CZ": ("Q213", "cs"), "DE": ("Q183", "de"), "DK": ("Q35", "da"), "EE": ("Q191", "et"),
    "ES": ("Q29", "es ca eu gl"), "FI": ("Q33", "fi sv"), "FR": ("Q142", "fr"), "GB": ("Q145", "en cy ga gd"),
    "GR": ("Q41", "el"), "HR": ("Q224", "hr"), "HU": ("Q28", "hu"), "IE": ("Q27", "ga"), "IS": ("Q189", "is"),
    "IT": ("Q38", "it de"), "LT": ("Q37", "lt"), "LU": ("Q32", "lb fr de"), "LV": ("Q211", "lv"), "MT": ("Q233", "mt"),
    "NL": ("Q55", "nl fy"), "NO": ("Q20", "nb nn no se"), "PL": ("Q36", "pl"), "PT": ("Q45", "pt"),
    "RO": ("Q218", "ro hu"), "SE": ("Q34", "sv"), "SI": ("Q215", "sl"), "SK": ("Q214", "sk hu"), "TR": ("Q43", "tr"),
}


def query(item: str, langs: str) -> str:
    lang_list = ", ".join(f'"{x}"' for x in [*langs.split(), "en"])
    roots = " ".join(f"wd:{t}" for t in TYPES)
    return f"""SELECT ?party ?color ?en ?short (SAMPLE(?end) AS ?dissolved) (GROUP_CONCAT(DISTINCT ?lab; separator="|") AS ?labels) WHERE {{
  {{ SELECT DISTINCT ?party ?color WHERE {{
      ?party wdt:P17 wd:{item} ; wdt:P465 ?color ; wdt:P31 ?t . VALUES ?root {{ {roots} }} ?t wdt:P279* ?root . }} }}
  OPTIONAL {{ ?party rdfs:label ?en FILTER(LANG(?en) = "en") }}
  OPTIONAL {{ ?party wdt:P1813 ?short }}
  OPTIONAL {{ ?party wdt:P576 ?end }}
  OPTIONAL {{ ?party rdfs:label|skos:altLabel ?lab FILTER(LANG(?lab) IN ({lang_list})) }}
}} GROUP BY ?party ?color ?en ?short"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for iso, (item, langs) in COUNTRIES.items():
        for attempt in range(3):
            r = requests.get(SPARQL, params={"query": query(item, langs)}, headers=HEADERS, timeout=120)
            if r.status_code == 200:
                break
            time.sleep(10)
        r.raise_for_status()
        df = pd.read_csv(io.BytesIO(r.content), dtype=str, keep_default_na=False)
        df.to_csv(OUT / f"{iso}.csv", index=False)
        body = (OUT / f"{iso}.csv").read_bytes()
        lines.append(f"  - `{iso}.csv`: {df['party'].nunique()} parties, SHA-256 {hashlib.sha256(body).hexdigest()}")
        time.sleep(1)
    (OUT / "SOURCE.md").write_text(f"""# Party colours from Wikidata (reference file for the election mode)

Not map data: used only to paint each party of the election mode in the colour it is known by (user request
2026-12-10: "get the parties aligned with the colors that people link them with"), through
`pipeline/party_colours.py`; config/party_colours.yaml overrides single parties.

- **Publisher**: Wikidata (Wikimedia Foundation), SPARQL endpoint {SPARQL}.
- **Query** (one per country): items of a party type ({', '.join(TYPES)}, or a subclass of one) with the country (P17) and a colour (P465),
  with their English label, short names (P1813), dissolution date (P576) and labels and aliases in the country's languages and English
  (see `pipeline/download_wikidata_party_colours.py`).
- **Files**:
{chr(10).join(lines)}
- **Download date**: {dt.date.today().isoformat()}
- **Licence**: CC0 1.0 (Wikidata structured data).
- **Reproduce**: `pipeline/download_wikidata_party_colours.py`.
""", encoding="utf-8")
    print(OUT, len(COUNTRIES), "countries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
