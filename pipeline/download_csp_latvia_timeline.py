r"""Download older years of Latvia's population-register statistics (CSP tables IRE031, IRV031, IRV071), for the
timeline (QUESTIONS.md Q84).

Same tables, query and files as download_csp_latvia.py, once per year of config/timeline.yaml (`annual_years`) that the tables publish
(they start in 2012). CSP publishes every year in today's territorial units (the 2021 reform's municipalities and
State cities, the statistical regions valid from 2024), so no figure has to be split or reassigned.
No reuse licence found (as for the newest year): raw files not versioned; regenerate with this script.

Usage:  .venv\Scripts\python.exe pipeline/download_csp_latvia_timeline.py
Writes data/raw/latvija/csp_register_timeline/<year>/<table>.{meta.,}{en,lv}.json + <year>/SOURCE.md, and
SOURCE.md (the years, pointing to the yearly files).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_csp_latvia as base  # noqa: E402

RAW = schema.RAW_DIR / "latvija" / "csp_register_timeline"

SOURCE_MD = """# Official Statistics Portal of Latvia (CSP) — population register statistics, older years

- **Tables**: IRE031 (ethnicity), IRV031 (citizenship), IRV071 (country of birth), as in `../csp_register/SOURCE.md`.
- **Years**: 1 January of {years}; each year in its own folder with its own SOURCE.md (URLs, download date,
  SHA-256 of every file).
- **Licence**: no reuse licence found on the portal (QUESTIONS.md Q17): figures shown citing the source; raw files
  not versioned, regenerate with `pipeline/download_csp_latvia_timeline.py`.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
"""


def published_years() -> set[str]:
    years = None
    for path in base.TABLES.values():
        meta = json.loads(base.call("GET", base.API.format(lang="en", path=path)).content.decode("utf-8-sig"))
        t = set(next(v["values"] for v in meta["variables"] if v["code"] == "TIME"))
        years = t if years is None else years & t
    return years


def main() -> int:
    wanted = [str(y) for y in yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["annual_years"]]
    have = published_years()
    saved, done = base.OUT_DIR, []
    try:
        for y in wanted:
            if y not in have:
                print(y, "not published")
                continue
            base.OUT_DIR = RAW / y
            base.main([y])
            done.append(y)
    finally:
        base.OUT_DIR = saved
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(years=", ".join(done)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
