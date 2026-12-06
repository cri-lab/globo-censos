# Regionaldatenbank Deutschland — population by citizenship, 31 Dec 2000 (table 12411-03-02-4)

- **Publisher**: Statistische Ämter des Bundes und der Länder, Regionaldatenbank Deutschland
  (https://www.regionalstatistik.de/genesis/online).
- **Table**: 12411-03-02-4 "Bevölkerung nach Geschlecht, Nationalität und Altersgruppen - Stichtag 31.12. -
  regionale Tiefe: Kreise und krfr. Städte" (Fortschreibung des Bevölkerungsstandes, statistic 12411).
- **Selection**: reference date 31.12.2000; Geschlecht "männlich" and Altersgruppen "unter 3 Jahre" (one value each,
  the anonymous size limit) with their totals "Insgesamt", of which only the totals are used; Nationalität "deutsch",
  "ausländisch" and "Insgesamt"; every regional level (Deutschland, Bundesländer, Regierungsbezirke / statistische
  Regionen, Kreise und kreisfreie Städte). The table lists both the Kreise of 2000 and today's Kreise recomputed
  for 2000.
- **Retrieval**: 2026-12-06, anonymous web interface (the REST interface needs an account), "Download" ->
  "Flat-CSV" (1,937,261 bytes, SHA-256 76951ce5b9f153cd9f31a7aa46e6a636dae21c5940075216124cc7a9f67905bf). The
  rows with sex and age "Insgesamt" were pivoted, unchanged, into one row per area; how to reproduce:
  pipeline/download_regionalstatistik_germany_citizenship_timeline.py.
- **Reference year**: 31 Dec 2000 (stored as year 2000, the timeline step of the year 2000, QUESTIONS.md Q125).
- **Licence**: Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0), as stated by the
  Regionaldatenbank for its data; cited as "© Statistische Ämter des Bundes und der Länder, Regionaldatenbank
  Deutschland, 12411-03-02-4".
- **Files** (SHA-256):
  - `12411-03-02-4_2000-12-31.csv` — 32eb9e88215f83ccbd86921d379b132306ff8e4438d1be6e6fd6cd1b1cd12f5a
