"""Download Slovenia's population by country of birth per statistical region (SiStat table 05E4021S, register-based
census years 2011, 2015, 2018 and 2021, 1 January) from the SURS PxWeb API (pxweb.stat.si, no key).

For the timeline (QUESTIONS.md Q84, Q125): the regions of Slovenia between the 2002 census and the 2021 census hub
figures. SURS labels the dimension "country of first residence": the country where the person's mother had her
residence when the person was born, SURS's definition of country of birth (methodological explanations,
https://www.stat.si/statweb/File/DocSysFile/8033); the table title is "Population by region/country of birth".
Every year and region, sex = total, every country group. Metadata and a JSON-stat 2 extract in English and in
Slovenian are saved as-is to data/raw/eslovenia/surs_birth_regions_timeline/ with a SOURCE.md (SHA-256 recorded).
Licence CC BY 4.0 (as the other SURS tables), so the raw files are versioned.

Usage: python download_surs_birth_regions_timeline.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_surs_register import API, call, save  # noqa: E402

OUT_DIR = schema.RAW_DIR / "eslovenia" / "surs_birth_regions_timeline"
TABLE = "05E4021S"
TOTAL_DIMS = ("SPOL",)  # first value = total

SOURCE_MD = """# SURS — population by country of birth and statistical region, 2011-2021 (SiStat 05E4021S)

- **Table**: 05E4021S "Population by region/country of birth and sex, statistical regions, Slovenia, multiannually"
  (dimension "Country of first residence"; Slovenian: "država prvega prebivališča").
- **API**: SURS SiStat PxWeb v1, {api}; English (`en`) and Slovenian (`sl`); metadata via GET, data via POST
  (format json-stat2).
- **Download date**: {date}
- **Licence**: listed as Creative Commons Attribution 4.0 International (CC BY 4.0) in the Slovenian
  interoperability portal catalogue (https://nio.gov.si/nio/asset/sistat+podatkovna+baza?lang=en);
  SURS notices state that use and publication of data is allowed provided the source is acknowledged.
  Source: Statistical Office of the Republic of Slovenia (SURS).
- **Reference dates**: 1 January of each year (table note: "As of 1.1."): the register-based censuses of 2011, 2015,
  2018 and 2021. Shown as "census" with their year (QUESTIONS.md Q11).
- **Definition** (SURS methodological explanations, https://www.stat.si/statweb/File/DocSysFile/8033): "First
  residence is the country (Slovenia or foreign country) in which the mother of the person had her residence when
  the person was born"; this is how SURS publishes the country of birth of the register-based censuses.
- **Extract**: every year, sex = "Sex - TOTAL", every country (group) of first residence, Slovenia and the 12
  statistical regions (NUTS 3, table note).
- **Files** (versioned; regenerate with `pipeline/download_surs_birth_regions_timeline.py`):
{files}
- **Variable used** (transform: `pipeline/transform_surs_slovenia_birth_regions_timeline.py`): country of first
  residence -> `country_of_birth`, statistical regions (NUTS 3) and Slovenia (NUTS 0), years before 2021 only (2021
  is on the map from the Census 2021 hub, with every country). The totals ("TOTAL", "Foreign country of first
  residence - TOTAL", "FORMER YUGOSLAV COUNTRIES") are not categories.
"""


def query_for(meta: dict) -> dict:
    q = []
    for v in meta["variables"]:
        values = v["values"][:1] if v["code"] in TOTAL_DIMS else v["values"]
        q.append({"code": v["code"], "selection": {"filter": "item", "values": values}})
    return {"query": q, "response": {"format": "json-stat2"}}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for lang in ("en", "sl"):
        url = API.format(lang=lang, table=TABLE)
        r = call("GET", url)
        save(OUT_DIR / f"{TABLE}.meta.{lang}.json", r.content, lines, url)
        r = call("POST", url, json=query_for(json.loads(r.content.decode("utf-8-sig"))))
        save(OUT_DIR / f"{TABLE}.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|sl}", table=TABLE), date=dt.date.today().isoformat(),
                         files="\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
