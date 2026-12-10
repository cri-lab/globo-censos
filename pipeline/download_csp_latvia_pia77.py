"""Download Latvia's 2022 Adult Education Survey table on mother tongue and language used at home by statistical
region (CSP, PxWeb API data.stat.gov.lv, database OSP_OD, no key).

QUESTIONS.md Q150 = A (user, 2026-12-10): the register-based 2021 census has no language, so the newest official
figure is table PIA77 of the Adult Education Survey 2022 (population aged 18-69, per cent only). Every cell
(2 language uses x 6 languages x Latvia + 6 statistical regions) in English and Latvian, metadata + JSON-stat 2
extract, saved as-is to data/raw/latvija/csp_pia77/ with a SOURCE.md (SHA-256 recorded). No reuse licence found
on the portal (Q17): raw files not versioned.

Usage: python download_csp_latvia_pia77.py
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from download_csp_latvia import call, save  # noqa: E402  (same API, pacing and SHA-256 logging)

API = "https://data.stat.gov.lv/api/v1/{lang}/OSP_OD/apsekojumi/pieaug_izgl/PIA77.px"
OUT_DIR = schema.RAW_DIR / "latvija" / "csp_pia77"
DIMS = ["Valodas lietojums", "Valoda", "Reģioni"]

SOURCE_MD = """# Official Statistics Portal of Latvia (Central Statistical Bureau, CSP) — Adult Education Survey 2022

- **API**: PxWeb, {api}; English (`en`) and Latvian (`lv`).
- **Table**: PIA77 "Mother tongue and language used at home by region in 2022 (per cent of the population in the
  relevant group)". Every cell: language use (mother tongue, language used at home) x language (Latvian,
  ..Latgalian, Belarusian, Russian, Ukrainian, Other) x region (Latvia and the 6 statistical regions LV006 Riga,
  LV007 Pierīga, LV008 Vidzeme, LV003 Kurzeme, LV009 Zemgale, LV005 Latgale = NUTS 3).
- **Survey**: Adult Education Survey 2022, sample survey of the population aged 18-69. Per cent only, no counts.
  "..Latgalian" is a sub-item of Latvian (indented in the table).
- **Download date**: {date}
- **Reference year**: 2022. Shown as a sample survey (QUESTIONS.md Q150 = A).
- **Licence**: no reuse licence found on the portal (QUESTIONS.md Q17). Shown citing the source: Official Statistics
  Portal of Latvia, Central Statistical Bureau, Adult Education Survey 2022. **Raw files not versioned**:
  regenerate with `pipeline/download_csp_latvia_pia77.py`.
- **Files**:
{files}
- Transform: `pipeline/transform_csp_latvia_pia77.py` -> `mother_tongue` and `language_at_home` at NUTS0 LV,
  NUTS2 LV00 and NUTS3.
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    query = None
    for lang in ("en", "lv"):
        url = API.format(lang=lang)
        r = call("GET", url)
        save(OUT_DIR / f"PIA77.meta.{lang}.json", r.content, lines, url)
        if query is None:  # codes are language-independent
            meta = json.loads(r.content.decode("utf-8-sig"))
            codes = [v["code"] for v in meta["variables"]]
            if codes != DIMS:
                raise SystemExit(f"unexpected dimensions {codes}")
            query = {"query": [{"code": v["code"], "selection": {"filter": "item", "values": v["values"]}}
                               for v in meta["variables"]],
                     "response": {"format": "json-stat2"}}
        r = call("POST", url, json=query)
        save(OUT_DIR / f"PIA77.{lang}.json", r.content, lines, url + " (POST, json-stat2)")
    (OUT_DIR / "SOURCE.md").write_text(
        SOURCE_MD.format(api=API.format(lang="{en|lv}"), date=dt.date.today().isoformat(), files="\n".join(lines)),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
