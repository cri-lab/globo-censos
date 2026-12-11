# Wikidata — English labels of NUTS regions

- **URL**: https://query.wikidata.org/sparql (SPARQL endpoint; query below)
- **Download date**: 2026-11-17
- **Licence**: CC0 1.0 (Wikidata structured data, https://www.wikidata.org/wiki/Wikidata:Licensing)
- **Reference year**: current Wikidata state at download date; codes are NUTS identifiers (P605)
  and are matched against `NUTS_ID` of the NUTS2024 boundaries.
- **Use**: English exonyms (`name_en`) for regions; the official name stays in `name`.

```sparql
SELECT ?code ?label WHERE {
  ?item wdt:P605 ?code .
  ?item rdfs:label ?label .
  FILTER(LANG(?label) = "en")
}
```

Second file, `nuts_labels_en_allranks.csv` (download date 2026-12-10): every non-deprecated NUTS code statement with its
item, used only for codes missing from the first file and carried by a single item:

```sparql
SELECT ?item ?code ?label WHERE {
  ?item p:P605 ?statement .
  ?statement ps:P605 ?code .
  FILTER NOT EXISTS { ?statement wikibase:rank wikibase:DeprecatedRank }
  ?item rdfs:label ?label .
  FILTER(LANG(?label) = "en")
}
```
