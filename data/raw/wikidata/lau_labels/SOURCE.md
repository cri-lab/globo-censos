# Wikidata — English and native labels of European settlements (for LAU exonyms)

- **URL**: https://query.wikidata.org/sparql (SPARQL endpoint; one query per country, template below)
- **Download date**: 2026-12-10
- **Licence**: CC0 1.0 (Wikidata structured data, https://www.wikidata.org/wiki/Wikidata:Licensing)
- **Reference year**: current Wikidata state at download date
- **Use**: English exonyms (`name_en`) of LAU 2024 units (pipeline/transform_boundaries_gisco_lau.py): an item names
  a unit when its coordinate lies inside the unit and one of its native labels is the unit's official name.
  No figure is taken from Wikidata; the population only filters the query (>= 20000).
- **Countries and label languages**: AL (sq), AT (de), BE (nl/fr/de), BG (bg), CH (de/fr/it/rm), CY (el/tr), CZ (cs), DE (de), DK (da), EE (et), EL (el), ES (es/ca/eu/gl), FI (fi/sv), FR (fr), HR (hr), HU (hu), IE (en/ga), IS (is), IT (it/de), LI (de), LT (lt), LU (lb/fr/de), LV (lv), MK (mk), MT (mt/en), NL (nl), NO (nb/nn/no), PL (pl), PT (pt), RO (ro), RS (sr/sr-el), SE (sv), SI (sl), SK (sk)

```sparql
SELECT ?item ?pop ?coord ?en ?native WHERE {
  ?country wdt:P297 "<ISO>" .
  ?item wdt:P17 ?country ; wdt:P1082 ?pop ; wdt:P625 ?coord .
  FILTER(?pop >= <band low> && ?pop < <band high>)
  ?item rdfs:label ?en . FILTER(LANG(?en) = "en")
  ?item rdfs:label ?native . FILTER(LANG(?native) IN (<languages>))
}
```
