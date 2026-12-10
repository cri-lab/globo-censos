# Bundestag election 2025 — official final result (Die Bundeswahlleiterin)

- **Publisher**: Die Bundeswahlleiterin (Federal Returning Officer), Wiesbaden — open data of the Bundestag election
  of 23 February 2025, https://www.bundeswahlleiterin.de/bundestagswahlen/2025/ergebnisse/opendata.html
- **File**: `kerg2.csv` (https://www.bundeswahlleiterin.de/bundestagswahlen/2025/ergebnisse/opendata/btw25/csv/kerg2.csv); 1792225 bytes, SHA-256 c68b097e37da16b13a21c0b21871a7e06b1fd8d6c32e01a415d434becf761288.
- **Content**: "Ergebnisse nach Wahlkreisen", final result (Endgültig, as of 14.03.2025), long format: one row per
  area (Bund = federal territory, Land, Wahlkreis), group (system groups: electorate, voters, invalid and valid votes;
  parties; individual candidates) and vote (1 = first vote for a constituency candidate, 2 = second vote for a party
  list). The second vote decides the strength of the parties in the Bundestag; it is the one shown on the map.
  Germans living abroad vote by post in their home constituency, so their votes are inside these totals.
- **Kind of source**: official election result.
- **Reference date**: election of 23 February 2025.
- **Download date**: 2026-12-10
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (https://www.govdata.de/dl-de/by-2-0), as stated
  in the file header. Attribution: "© Die Bundeswahlleiterin, Wiesbaden 2025".
- **Reproduce**: `pipeline/download_bundeswahlleiterin_btw.py`, then `pipeline/transform_bundeswahlleiterin_btw.py`.
