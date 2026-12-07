r"""Download Eurostat's population on 1 January 2000 by citizenship (migr_pop1ctz) and by country of birth
(migr_pop3ctb) for the countries whose own offices publish no machine-readable figure up to 2000, for the first
step of the timeline (QUESTIONS.md Q125: the last official figures up to the year 2000).

Why Eurostat and why these countries (checked 2026-12-03):
  - Italy: the 1991 census volumes are scanned books (ebiblio.istat.it) and ISTAT's open files of the foreign
    residents by citizenship (RCS, demo.istat.it) start in 2002. Eurostat holds what ISTAT transmitted for
    1 January 2000 (every citizenship, whole population).
  - Portugal: the definitive results of the 1991 census are scanned PDFs without a text layer
    (www.ine.pt, "Censos - Resultados definitivos - 1991") and INE's database has no 1991 indicator by nationality.
    Eurostat holds the figures of 1 January 2000 by citizenship.
  - Malta: the 1995 census volumes are not on NSO's site; Eurostat publishes for 1 January 2000 only the nationals
    and the foreign citizens (two groups).
  - Hungary, Ireland, Sweden, Slovenia (second pass, citizenship): no national source with a figure up to 2000 is in
    the project (Hungary's and Ireland's first census with citizenship are 2001 and 2002; SCB and SURS are used
    from later years). Their citizenships of 1 January 2000 in Eurostat do not add up to the published total
    (former countries are published next to their successors), so only the published groups are used: nationals,
    foreign citizens and stateless, unknown.
  - Slovenia (country of birth, migr_pop3ctb): every country of birth is published for 1 January 2000.
Greece and Cyprus are not taken from Eurostat (their 1991 and 1992 censuses are used). Checked and not usable: the
dataset starts in 1998; Poland, Slovakia, Lithuania and Spain only have the total; Bulgaria, Romania and Croatia
have no figure up to 2000; the United Kingdom (1999) is not a NUTS 0 region of this project; Latvia (every
citizenship, adds up exactly) and Estonia are left to their own national sources.

Separate from download_eurostat_migr_pop_timeline.py, which downloads every year from 2001 for every
country: here one year and a few countries, so no other country gets Eurostat figures for 2000.

Licence: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU): raw files versioned.

Usage:  .venv\Scripts\python.exe pipeline/download_eurostat_migr_pop_y2000_timeline.py
Writes data/raw/europa/eurostat_<dataset>_y2000_timeline/{<dataset>.json, SOURCE.md} for the two datasets.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
# dataset -> (countries, title, what is published, transform script)
DATASETS = {
    "migr_pop1ctz": (
        ["IT", "PT", "MT", "HU", "IE", "SE", "SI"],
        "Population on 1 January by age group, sex and citizenship",
        "Italy and Portugal (every citizenship published), Malta (only the nationals and the foreign citizens as a "
        "whole are published for 2000), Hungary, Ireland, Sweden and Slovenia (the published groups are used: "
        "nationals, foreign citizens and stateless, unknown)",
        "transform_eurostat_migr_pop_y2000_timeline.py"),
    "migr_pop3ctb": (
        ["SI"],
        "Population on 1 January by age group, sex and country of birth",
        "Slovenia (every country of birth published)",
        "transform_eurostat_migr_pop3ctb_y2000_timeline.py"),
}
YEAR = "2000"
HEADERS = {"User-Agent": "Mozilla/5.0 (globo-censos data pipeline)"}

SOURCE_MD = """# Eurostat — {dataset}: {title}, 1 January 2000 ({geos})

- **URL**: {url}
- **Query**: {params}
- **Download date**: {today} (dataset last updated by Eurostat {updated})
- **Licence**: Eurostat, free reuse with attribution (Commission Decision 2011/833/EU). Raw file versioned.
- **Reference date**: 1 January 2000; figures transmitted to Eurostat by the national statistical institutes,
  national level only, whole population (age TOTAL, sex T).
- **Countries**: {countries}.
- **File** (SHA-256): `{dataset}.json` — {sha}
- **Use**: first step of the timeline (QUESTIONS.md Q125); transform:
  `pipeline/{transform}`.
"""


def out_dir(dataset: str) -> Path:
    return schema.RAW_DIR / "europa" / f"eurostat_{dataset}_y2000_timeline"


def main() -> int:
    for dataset, (geos, title, countries, transform) in DATASETS.items():
        out = out_dir(dataset)
        out.mkdir(parents=True, exist_ok=True)
        url = API + dataset
        params = {"format": "JSON", "lang": "EN", "age": "TOTAL", "sex": "T", "unit": "NR", "geo": geos,
                  "time": YEAR}
        r = requests.get(url, params=params, timeout=300, headers=HEADERS)
        r.raise_for_status()
        d = json.loads(r.content.decode("utf-8"))
        if list(d["dimension"]["time"]["category"]["index"]) != [YEAR]:
            raise ValueError(f"unexpected years {d['dimension']['time']['category']['index']}")
        (out / f"{dataset}.json").write_bytes(r.content)
        (out / "SOURCE.md").write_text(SOURCE_MD.format(
            dataset=dataset, title=title, geos=", ".join(geos), countries=countries, url=url, params=params,
            transform=transform, today=date.today().isoformat(), updated=d.get("updated", "?"),
            sha=hashlib.sha256(r.content).hexdigest()), encoding="utf-8")
        print(out / f"{dataset}.json", len(r.content), "bytes;", len(d["value"]), "values")
    return 0


if __name__ == "__main__":
    sys.exit(main())
