r"""Download older years of Lithuania's resident population at the beginning of the year by ethnicity, citizenship and
country of birth (Statistics Lithuania SDMX, indicator S3R167), for the timeline (QUESTIONS.md Q84).

Same dataflows and structures as download_lsd_lithuania_register.py, one folder per year of config/timeline.yaml (`annual_years`)
(`?startPeriod=<year>&endPeriod=<year>`); a dataflow is saved for the years it publishes (ethnicity: census
years 2001, 2011, 2021 only).
Whole country only. Licence not verified (as for the newest year): raw files not versioned; regenerate with this
script.

Usage:  .venv\Scripts\python.exe pipeline/download_lsd_lithuania_register_timeline.py
Writes data/raw/lietuva/lsd_register_timeline/<year>/<id>.{structure,data}.xml + <year>/SOURCE.md, and SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import shutil
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_lsd_lithuania_register as base  # noqa: E402

RAW = schema.RAW_DIR / "lietuva" / "lsd_register_timeline"

SOURCE_MD = """# Statistics Lithuania (State Data Agency) — resident population at the beginning of the year, older years

- **API**: {api} (`/data/<dataflow>?startPeriod=<year>&endPeriod=<year>`), same dataflows and structures as
  `../lsd_register/SOURCE.md`.
- **Years**: 1 January of {years}; each year in its own folder ({files}).
- **Download date**: {date}
- **Licence**: not verified (as for the newest year): figures shown citing the source; raw files not versioned,
  regenerate with `pipeline/download_lsd_lithuania_register_timeline.py`.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
"""


def main() -> int:
    years = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["annual_years"]
    done, notes = [], []
    for y in years:
        folder = RAW / str(y)
        folder.mkdir(parents=True, exist_ok=True)
        lines = []
        for flow, dsd in base.FLOWS.items():
            content = base.get(f"{base.API}/data/{flow}?startPeriod={y}&endPeriod={y}")
            got = set(re.findall(rb'id="LAIKOTARPIS" value="([0-9]{4})"', content))
            if got != {str(y).encode()}:
                print(y, flow, "not published")
                continue
            for name, data in ((f"{dsd}.structure.xml", base.get(f"{base.API}/datastructure/LSD/{dsd}?references=children")),
                               (f"{flow}.data.xml", content)):
                (folder / name).write_bytes(data)
                lines.append(f"  - `{name}` ({len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()})")
        if not lines:
            shutil.rmtree(folder)
            continue
        (folder / "SOURCE.md").write_text(f"# Statistics Lithuania S3R167, 1 January {y}\n\n- **Download date**: "
                                          f"{dt.date.today().isoformat()}\n- **Files**:\n" + "\n".join(lines) + "\n",
                                          encoding="utf-8")
        done.append(str(y))
        print(y, "ok")
    (RAW / "SOURCE.md").write_text(SOURCE_MD.format(api=base.API, years=", ".join(done), files="<year>/SOURCE.md",
                                                    date=dt.date.today().isoformat()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
