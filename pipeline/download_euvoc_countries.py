"""Download the EU Vocabularies "Countries and territories" authority table (English short names).

Usage:  .venv\\Scripts\\python.exe pipeline/download_euvoc_countries.py

The Publications Office of the EU maintains this authority table; its English preferred labels are the
short country names of the Interinstitutional Style Guide (Annex A5). They are used as the English
name (`name_en`) of country-level regions (see pipeline/country_names.py); sub-national names keep
their own sources.

Writes:
  data/raw/europa/euvoc_countries/countries_en.csv   (SPARQL CSV result: concept URI, English preferred label)
  data/raw/europa/euvoc_countries/country_codes.csv  (SPARQL CSV results: concept URI, status, code type, code)
  data/raw/europa/euvoc_countries/SOURCE.md

The endpoint times out on a single scheme-wide join with the notations, so the codes are fetched with
one query per batch of concepts (VALUES); the batch results are concatenated under one header, untransformed.
"""
from __future__ import annotations

import csv
import io
import sys
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw" / "europa" / "euvoc_countries"
URL = "https://publications.europa.eu/webapi/rdf/sparql"
LABELS_FILE = "countries_en.csv"
CODES_FILE = "country_codes.csv"
BATCH = 60
LABELS_QUERY = """SELECT DISTINCT ?concept ?label_en WHERE {
  ?concept <http://www.w3.org/2004/02/skos/core#inScheme> <http://publications.europa.eu/resource/authority/country> .
  ?concept <http://www.w3.org/2004/02/skos/core#prefLabel> ?label_en .
  FILTER(LANG(?label_en) = "en")
}"""
CODES_QUERY = """SELECT ?concept ?status ?code_type ?code WHERE {
  VALUES ?concept { {values} }
  ?concept <http://www.w3.org/2004/02/skos/core#notation> ?code .
  BIND(STR(DATATYPE(?code)) AS ?code_type)
  FILTER(?code_type IN ("http://publications.europa.eu/ontology/euvoc#ISG_COU",
                        "http://publications.europa.eu/ontology/euvoc#ISO_3166_1_ALPHA_2",
                        "http://publications.europa.eu/ontology/euvoc#IBAN_COU"))
  OPTIONAL { ?concept <http://publications.europa.eu/ontology/euvoc#status> ?status }
}"""
HEADERS = {"User-Agent": "census-globe-pipeline/0.1", "Accept": "text/csv"}


def sparql_csv(query: str) -> str:
    resp = requests.get(URL, params={"query": query}, headers=HEADERS, timeout=(30, 240))
    resp.raise_for_status()
    text = resp.content.decode("utf-8")
    if not text.startswith('"'):
        raise ValueError(f"Unexpected response: {text[:200]!r}")
    return text


SOURCE_MD = """# EU Vocabularies — Countries and territories (English short names)

- **Publisher**: Publications Office of the European Union, EU Vocabularies authority table
  "Countries and territories" (http://publications.europa.eu/resource/authority/country,
  https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/country).
  Its English preferred labels are the short names of the Interinstitutional Style Guide, Annex A5
  (list of countries, territories and currencies).
- **URL**: {url} (Publications Office SPARQL endpoint; query below)
- **Download date**: {fecha}
- **Licence**: Creative Commons Attribution 4.0 International (CC BY 4.0); reuse of EU Vocabularies is
  authorised under Commission Decision 2011/833/EU. © European Union.
- **Reference year**: current state of the authority table at download date.
- **Files**: `countries_en.csv` — concept URI and English preferred label (`skos:prefLabel@en`) of every
  concept of the scheme; `country_codes.csv` — concept URI, status (CURRENT / DEPRECATED) and the
  Interinstitutional Style Guide code (`ISG_COU` notation: EL for Greece, UK for the United Kingdom, as in
  Eurostat/NUTS), ISO 3166-1 alpha-2 code and IBAN country code (`skos:notation` typed literals; the
  IBAN code is the only one carrying `XK` for Kosovo, which has no ISO 3166-1 code). Both are SPARQL CSV results
  (the codes fetched in batches of concepts and concatenated under one header).
- **Use**: English name (`name_en`) of country-level regions (NUTS0 rows of the GISCO catalogues),
  matched by Style Guide code first, then ISO 3166-1 alpha-2, then IBAN code, current concepts only
  (pipeline/country_names.py).
- **Kosovo**: the table publishes the English preferred label `Kosovo*` (concept XKX); the asterisk refers
  to the designation footnote that the same concept publishes as its `euvoc:disclaimer` ("This designation
  is without prejudice to positions on status and is in line with UNSCR 1244/1999 and the ICJ Opinion on
  the Kosovo declaration of independence."; it also lists `Kosovo` as an alternative label). Only the name
  is kept (`Kosovo`): trailing asterisks are stripped when the names are loaded (pipeline/country_names.py).
  The footnote is not reproduced on the map.

```sparql
{labels_query}
```

```sparql
{codes_query}
```
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    labels = sparql_csv(LABELS_QUERY)
    concepts = [r["concept"] for r in csv.DictReader(io.StringIO(labels))]
    print(f"{len(concepts)} concepts; fetching codes in batches of {BATCH}", flush=True)
    if len(concepts) < 200:
        raise ValueError(f"Only {len(concepts)} concepts returned")
    header, rows = None, []
    for i in range(0, len(concepts), BATCH):
        values = " ".join(f"<{c}>" for c in concepts[i:i + BATCH])
        lines = sparql_csv(CODES_QUERY.replace("{values}", values)).splitlines()
        header = header or lines[0]
        rows.extend(line for line in lines[1:] if line)
    (OUT_DIR / LABELS_FILE).write_text(labels, encoding="utf-8", newline="")
    (OUT_DIR / CODES_FILE).write_text("\n".join([header, *rows]) + "\n", encoding="utf-8", newline="")
    print(f"Saved: {OUT_DIR / LABELS_FILE} ({len(concepts)} concepts), {OUT_DIR / CODES_FILE} ({len(rows)} codes)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(url=URL, fecha=date.today().isoformat(), labels_query=LABELS_QUERY,
                         codes_query=CODES_QUERY),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
