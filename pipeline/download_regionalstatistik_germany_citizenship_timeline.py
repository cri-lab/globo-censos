r"""Germany, population by citizenship (German / foreign) per Kreis on 31 Dec 2000, from the Regionaldatenbank
Deutschland (table 12411-03-02-4), for the year-2000 step of the timeline (QUESTIONS.md Q125, Q141).

The Regionaldatenbank's REST interface needs a registered account; its web interface does not. The file was
retrieved on 2026-12-06 through the anonymous web interface (https://www.regionalstatistik.de/genesis/online,
table 12411-03-02-4 "Bevölkerung nach Geschlecht, Nationalität und Altersgruppen - Stichtag 31.12. - regionale
Tiefe: Kreise und krfr. Städte"), with these selections:
  - time: 31.12.2000;
  - Geschlecht: männlich, Altersgruppen: unter 3 Jahre (one value each, the anonymous size limit), each with its
    total "Insgesamt" (Unterordnung); Nationalität: all;
  - regions: every level (Deutschland, Bundesländer, Regierungsbezirke / statistische Regionen, Kreise);
then "Download" -> "Flat-CSV" (ffcsv, 1,937,261 bytes, SHA-256
76951ce5b9f153cd9f31a7aa46e6a636dae21c5940075216124cc7a9f67905bf). Its rows with sex and age "Insgesamt" were
pivoted, unchanged, into one row per area (level, code, name, total, German, foreign):
data/raw/deutschland/regionalstatistik_citizenship_timeline/12411-03-02-4_2000-12-31.csv (SHA-256 in SOURCE.md).

To reproduce: repeat the selections above, download the Flat-CSV and run this script with its path; it writes the
same pivot and SOURCE.md (it fails if the figures differ from the versioned file).

Usage:  .venv\Scripts\python.exe pipeline/download_regionalstatistik_germany_citizenship_timeline.py FLAT_CSV
"""
from __future__ import annotations

import csv
import hashlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "deutschland" / "regionalstatistik_citizenship_timeline"
PIVOT = OUT / "12411-03-02-4_2000-12-31.csv"
LEVELS = ("DINSG", "DLAND", "KREISE", "REGBEZ")

SOURCE_MD = """# Regionaldatenbank Deutschland — population by citizenship, 31 Dec 2000 (table 12411-03-02-4)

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
  - `{name}` — {sha}
"""


def pivot(flat: bytes) -> str:
    rows = list(csv.reader(io.StringIO(flat.decode("utf-8-sig")), delimiter=";"))
    h = {c: i for i, c in enumerate(rows[0])}
    out: dict[tuple[str, str], dict] = {}
    for r in rows[1:]:
        if r[h["3_variable_attribute_label"]] != "Insgesamt" or r[h["4_variable_attribute_label"]] != "Insgesamt":
            continue
        key = (r[h["1_variable_code"]], r[h["1_variable_attribute_code"]])
        d = out.setdefault(key, {"name": r[h["1_variable_attribute_label"]]})
        d[r[h["2_variable_attribute_code"]] or "INSG"] = r[h["value"]]
    lines = ["level;code;name;total;german;foreign"]
    for (lv, code), d in sorted(out.items(), key=lambda kv: (LEVELS.index(kv[0][0]), kv[0][1])):
        lines.append(";".join([lv, code, d["name"], d["INSG"], d["NATD"], d["NATA"]]))
    return "\n".join(lines) + "\n"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    text = pivot(Path(sys.argv[1]).read_bytes())
    if PIVOT.is_file() and PIVOT.read_text(encoding="utf-8") != text:
        raise SystemExit(f"the figures differ from {PIVOT}")
    OUT.mkdir(parents=True, exist_ok=True)
    PIVOT.write_bytes(text.encode("utf-8"))
    (OUT / "SOURCE.md").write_text(
        SOURCE_MD.format(name=PIVOT.name, sha=hashlib.sha256(PIVOT.read_bytes()).hexdigest()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
