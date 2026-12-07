r"""Download older years of ISTAT's resident population by citizenship and by country of birth (RCS, demo.istat.it),
Italy, for the timeline (QUESTIONS.md Q84).

Same files as download_istat_rcs.py (newest year), for every year of config/timeline.yaml (`annual_years`) before the newest that RCS publishes (series
since 2002), plus the ISTAT SITUAS country names valid on 1 January of each year. Each year is published in the
municipalities and provinces of that year, so the list of every administrative and territorial change of the Italian
municipalities since 1991 is also saved (SITUAS report 129, «Variazioni amministrative e territoriali dei comuni dal
1991»): transform_istat_rcs_timeline.py uses it to keep only the units whose territory did not change between the
year and the LAU 2024 reference date (never split or reassigned).

Licence CC BY 4.0 (Istat); the yearly zips are too large to version (SOURCE.md keeps their SHA-256).

Usage:  .venv\Scripts\python.exe pipeline/download_istat_rcs_timeline.py
Writes data/raw/italia/istat_rcs_timeline/<year>/{Dati_RCS_*_<year>.zip, situas_paesi_esteri_<year>.json},
       situas_variazioni_comuni.json and SOURCE.md.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import download_istat_rcs as base  # noqa: E402

OUT = schema.RAW_DIR / "italia" / "istat_rcs_timeline"
VARIATIONS = "https://situas.istat.it/ShibO2Module/api/Report/Spool/1991-01-01/129"
VARIATIONS_PAGE = "https://situas.istat.it/web/#/home/in-evidenza?id=129&dateFrom=1991-01-01"

SOURCE_MD = """# ISTAT — Popolazione residente per cittadinanza o paese di nascita (demo.istat.it, RCS), older years

- **Page**: {page}; files `{data}Dati_RCS_<cittadinanza|nascita>_<year>.zip`, same content as `../istat_rcs/`.
- **Years**: {years} (resident population on 1 January, Italian citizens included), each in the municipalities and
  provinces of that year.
- **Country names**: ISTAT SITUAS report {report} valid on 1 January of each year (`<year>/situas_paesi_esteri_<year>.json`).
- **Administrative changes**: ISTAT SITUAS report 129, «Variazioni amministrative e territoriali dei comuni dal 1991»
  ({vpage}; API `{vapi}`, POST, every row): one row per change and municipality (extinctions, creations, mergers,
  transfers of territory, changes of province, renumbering, name changes) with the related municipality, codes and
  effective date (`situas_variazioni_comuni.json`, {vrows} rows).
- **Download date**: {date}
- **Licence**: Creative Commons Attribution 4.0 (CC BY 4.0), per ISTAT's legal notes (https://www.istat.it/note-legali/);
  source: Istat, demo.istat.it and SITUAS. Raw files versioned.
- **Use**: older figures for the timeline (QUESTIONS.md Q84).
- **Files**:
{files}
"""


def save(path: Path, content: bytes, files: list[str]) -> None:
    path.write_bytes(content)
    files.append(f"  - `{path.relative_to(OUT).as_posix()}` ({len(content)} bytes, "
                 f"SHA-256 {hashlib.sha256(content).hexdigest()})")
    print(path.relative_to(OUT), len(content), "bytes")


def main() -> int:
    years = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["annual_years"]
    page = requests.get(base.PAGE, timeout=120, headers=base.UA)
    page.raise_for_status()
    published = [set(int(y) for y in re.findall(rf"Dati_RCS_{kind}_(\d{{4}})\.zip", page.text))
                 for kind in ("cittadinanza", "nascita")]
    newest = min(max(p) for p in published)    # on the map from download_istat_rcs.py: not repeated
    wanted = [y for y in years if all(y in p for p in published) and y < newest]
    files: list[str] = []
    for year in wanted:
        out_dir = OUT / str(year)
        out_dir.mkdir(parents=True, exist_ok=True)
        for kind in ("cittadinanza", "nascita"):
            name = f"Dati_RCS_{kind}_{year}.zip"
            r = requests.get(base.DATA + name, timeout=600, headers=base.UA)
            r.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                members = z.namelist()
                header = z.read(members[0])[:200].decode("utf-8", "replace")
            if len(members) != 1 or not header.startswith("Anno;Codice Istat;"):
                raise RuntimeError(f"{name}: unexpected content {members} / {header[:60]!r}")
            save(out_dir / name, r.content, files)
        r = requests.get(base.SITUAS, params={"pfun": base.SITUAS_REPORT, "pdata": f"01/01/{year}"}, timeout=120,
                         headers=base.UA)
        r.raise_for_status()
        if not r.json().get("resultset"):
            raise RuntimeError(f"SITUAS report {base.SITUAS_REPORT} {year}: empty resultset")
        save(out_dir / f"situas_paesi_esteri_{year}.json", r.content, files)
    r = requests.post(VARIATIONS, params={"PageNum": 1, "PageSize": 100000}, json={}, timeout=300, headers=base.UA)
    r.raise_for_status()
    js = r.json()
    if not js.get("body") or len(js["body"]) != js["totalRows"]:
        raise RuntimeError("SITUAS report 129: incomplete")
    save(OUT / "situas_variazioni_comuni.json", r.content, files)
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        page=base.PAGE, data=base.DATA, years=", ".join(map(str, wanted)), report=base.SITUAS_REPORT,
        vpage=VARIATIONS_PAGE, vapi=VARIATIONS, vrows=js["totalRows"], date=dt.date.today().isoformat(),
        files="\n".join(files)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
