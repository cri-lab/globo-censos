"""Download English labels of NUTS regions from Wikidata (property P605, NUTS code).

Usage:  .venv\\Scripts\\python.exe pipeline/download_wikidata_nuts.py [--all-ranks-only]

Writes:
  data/raw/wikidata/nuts_labels/nuts_labels_en.json            (SPARQL JSON result, untransformed: best-rank codes)
  data/raw/wikidata/nuts_labels/nuts_labels_en_allranks.csv    (SPARQL CSV result, untransformed: every code of a
      non-deprecated P605 statement with its item, so a region whose code Wikidata keeps only at normal rank beside
      a preferred newer one -- Brittany FRH0, Canary Islands ES70 -- still finds its label)
  data/raw/wikidata/nuts_labels/SOURCE.md

--all-ranks-only downloads the second file alone (the first stays as downloaded).
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "wikidata" / "nuts_labels"
URL = "https://query.wikidata.org/sparql"
FILENAME = "nuts_labels_en.json"
ALLRANKS_FILENAME = "nuts_labels_en_allranks.csv"
ALLRANKS_QUERY = """SELECT ?item ?code ?label WHERE {
  ?item p:P605 ?statement .
  ?statement ps:P605 ?code .
  FILTER NOT EXISTS { ?statement wikibase:rank wikibase:DeprecatedRank }
  ?item rdfs:label ?label .
  FILTER(LANG(?label) = "en")
}"""
QUERY = """SELECT ?code ?label WHERE {
  ?item wdt:P605 ?code .
  ?item rdfs:label ?label .
  FILTER(LANG(?label) = "en")
}"""

SOURCE_MD = """# Wikidata — English labels of NUTS regions

- **URL**: {url} (SPARQL endpoint; query below)
- **Download date**: {fecha}
- **Licence**: CC0 1.0 (Wikidata structured data, https://www.wikidata.org/wiki/Wikidata:Licensing)
- **Reference year**: current Wikidata state at download date; codes are NUTS identifiers (P605)
  and are matched against `NUTS_ID` of the NUTS2024 boundaries.
- **Use**: English exonyms (`name_en`) for regions; the official name stays in `name`.

```sparql
{query}
```

Second file, `{allranks_file}` (download date {allranks_fecha}): every non-deprecated NUTS code statement with its
item, used only for codes missing from the first file and carried by a single item:

```sparql
{allranks_query}
```
"""


def fetch(query: str, accept: str) -> bytes:
    resp = requests.get(
        URL, params={"query": query, "format": "json"} if "json" in accept else {"query": query},
        headers={"User-Agent": "census-globe-pipeline/0.1", "Accept": accept}, timeout=300)
    resp.raise_for_status()
    return resp.content


def main(argv: list[str]) -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    md = OUT_DIR / "SOURCE.md"
    old = md.read_text(encoding="utf-8") if md.is_file() else ""
    m = re.search(r"\*\*Download date\*\*: (\S+)", old)
    fecha = m[1] if m and "--all-ranks-only" in argv else date.today().isoformat()
    if "--all-ranks-only" not in argv:
        content = fetch(QUERY, "application/sparql-results+json")
        (OUT_DIR / FILENAME).write_bytes(content)
        print(f"Saved: {OUT_DIR / FILENAME} ({len(content) / 1_000_000:.1f} MB)")
    content = fetch(ALLRANKS_QUERY, "text/csv")
    if not content.startswith(b"item,"):
        raise RuntimeError("unexpected answer to the all-ranks query")
    (OUT_DIR / ALLRANKS_FILENAME).write_bytes(content)
    print(f"Saved: {OUT_DIR / ALLRANKS_FILENAME} ({len(content) / 1_000_000:.1f} MB)")
    md.write_text(SOURCE_MD.format(url=URL, fecha=fecha, query=QUERY, allranks_file=ALLRANKS_FILENAME,
                                   allranks_fecha=date.today().isoformat(), allranks_query=ALLRANKS_QUERY),
                  encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
