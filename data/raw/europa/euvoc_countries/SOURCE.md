# EU Vocabularies — Countries and territories (English short names)

- **Publisher**: Publications Office of the European Union, EU Vocabularies authority table
  "Countries and territories" (http://publications.europa.eu/resource/authority/country,
  https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/country).
  Its English preferred labels are the short names of the Interinstitutional Style Guide, Annex A5
  (list of countries, territories and currencies).
- **URL**: https://publications.europa.eu/webapi/rdf/sparql (Publications Office SPARQL endpoint; query below)
- **Download date**: 2026-12-08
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
SELECT DISTINCT ?concept ?label_en WHERE {
  ?concept <http://www.w3.org/2004/02/skos/core#inScheme> <http://publications.europa.eu/resource/authority/country> .
  ?concept <http://www.w3.org/2004/02/skos/core#prefLabel> ?label_en .
  FILTER(LANG(?label_en) = "en")
}
```

```sparql
SELECT ?concept ?status ?code_type ?code WHERE {
  VALUES ?concept { {values} }
  ?concept <http://www.w3.org/2004/02/skos/core#notation> ?code .
  BIND(STR(DATATYPE(?code)) AS ?code_type)
  FILTER(?code_type IN ("http://publications.europa.eu/ontology/euvoc#ISG_COU",
                        "http://publications.europa.eu/ontology/euvoc#ISO_3166_1_ALPHA_2",
                        "http://publications.europa.eu/ontology/euvoc#IBAN_COU"))
  OPTIONAL { ?concept <http://publications.europa.eu/ontology/euvoc#status> ?status }
}
```
