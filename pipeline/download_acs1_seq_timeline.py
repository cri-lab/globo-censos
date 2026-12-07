r"""Download the ACS 1-year estimates of 2010, 2012-2015 and 2017-2019 (Census Bureau Sequence-Based Summary File, no
key) for the timeline (QUESTIONS.md Q84; user request 2026-12-07: as many years between 2000 and today as published).

The timeline already has the 1-year releases of 2006 (download_acs1_2006_timeline.py) and 2022-2024
(download_acs1_timeline.py, Table-Based Summary File), the 5-year releases dated 2011, 2016 and 2021
(download_acs_timeline.py) and the newest releases on the map. These years have only the Sequence-Based Summary File
(the Census Data API now asks for a key, which is not requested). Same reader as the 5-year releases of 2011/2016:
each table is a range of columns of one "sequence" file, given by the release's lookup; the indentation of the rows
comes from the release's table shells.
Tables: B03002, B04006, B05012, B05006, C16001, B05001 and Puerto Rico's B05012PR, B05006PR, B05001PR where the
release has them. One folder per state (50 states, DC, Puerto Rico) and the country-wide folder "UnitedStates"
(saved as "us"), used only for its United States record (summary level 010, the published national figure):
data/1_year_seq_by_state/<State>/<year>1<st><seq>000.zip (estimates file e<year>1<st><seq>000.txt) and the geography
file g<year>1<st>.csv. The 1-year release covers areas of 65,000 people or more: the transform keeps the nation and
the states.

Public domain (U.S. Government Work). Data files not versioned (.gitignore); this script regenerates them (files
already on disk are kept, so it can be resumed).

Usage:  .venv\Scripts\python.exe pipeline/download_acs1_seq_timeline.py [year ...] [--source-only]
Writes data/raw/eeuu/acs1_seq_timeline/<year>/
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

OUT = schema.RAW_DIR / "eeuu" / "acs1_seq_timeline"
SF = "https://www2.census.gov/programs-surveys/acs/summary_file"
TABLES = ["B03002", "B04006", "B05012", "B05006", "C16001", "B05001", "B05012PR", "B05006PR", "B05001PR"]
OLD_DOCS = "documentation/1_year/user_tools"
NEW_DOCS = "documentation/user_tools"
# year -> (lookup, table shells)
DOCS = {
    2010: (f"{OLD_DOCS}/Sequence_Number_and_Table_Number_Lookup.txt", f"{OLD_DOCS}/ACS2010_1-Year_TableShells.xls"),
    2012: (f"{OLD_DOCS}/Sequence_Number_and_Table_Number_Lookup.txt", f"{OLD_DOCS}/ACS2012_1-Year_TableShells.xls"),
    2013: (f"{NEW_DOCS}/ACS_1yr_Seq_Table_Number_Lookup.txt", f"{NEW_DOCS}/ACS2013_TableShells.xls"),
    2014: (f"{NEW_DOCS}/ACS_1yr_Seq_Table_Number_Lookup.txt", f"{NEW_DOCS}/ACS2014_Table_Shells.xlsx"),
    2015: (f"{NEW_DOCS}/ACS_1yr_Seq_Table_Number_Lookup.txt", f"{NEW_DOCS}/ACS2015_Table_Shells.xlsx"),
    2017: (f"{NEW_DOCS}/ACS_1yr_Seq_Table_Number_Lookup.txt", f"{NEW_DOCS}/ACS2017_Table_Shells.xlsx"),
    2018: (f"{NEW_DOCS}/ACS_1yr_Seq_Table_Number_Lookup.txt", f"{NEW_DOCS}/ACS2018_Table_Shells.xlsx"),
    2019: (f"{NEW_DOCS}/ACS_1yr_Seq_Table_Number_Lookup.txt", f"{NEW_DOCS}/ACS2019_Table_Shells.xlsx"),
}
YEARS = sorted(DOCS)
STATES = "data/1_year_seq_by_state"
HEADERS = {"User-Agent": "census-globe-pipeline"}
# folder name -> USPS abbreviation of the file names (the server's firewall rejects some folder listings, e.g.
# Pennsylvania 2010, so the file names are not read from the listing); checked against the listing when it answers
ABBR = {"Alabama": "al", "Alaska": "ak", "Arizona": "az", "Arkansas": "ar", "California": "ca", "Colorado": "co",
        "Connecticut": "ct", "Delaware": "de", "DistrictofColumbia": "dc", "Florida": "fl", "Georgia": "ga",
        "Hawaii": "hi", "Idaho": "id", "Illinois": "il", "Indiana": "in", "Iowa": "ia", "Kansas": "ks",
        "Kentucky": "ky", "Louisiana": "la", "Maine": "me", "Maryland": "md", "Massachusetts": "ma",
        "Michigan": "mi", "Minnesota": "mn", "Mississippi": "ms", "Missouri": "mo", "Montana": "mt",
        "Nebraska": "ne", "Nevada": "nv", "NewHampshire": "nh", "NewJersey": "nj", "NewMexico": "nm",
        "NewYork": "ny", "NorthCarolina": "nc", "NorthDakota": "nd", "Ohio": "oh", "Oklahoma": "ok", "Oregon": "or",
        "Pennsylvania": "pa", "PuertoRico": "pr", "RhodeIsland": "ri", "SouthCarolina": "sc", "SouthDakota": "sd",
        "Tennessee": "tn", "Texas": "tx", "Utah": "ut", "Vermont": "vt", "Virginia": "va", "Washington": "wa",
        "WestVirginia": "wv", "Wisconsin": "wi", "Wyoming": "wy", "UnitedStates": "us"}

SOURCE_MD = """# U.S. Census Bureau — American Community Survey 1-year estimates {first}-{last}, Sequence-Based Summary File (timeline)

- **Base URL**: {sf}/<year>/
  - `data/1_year_seq_by_state/<State>/` (50 states, DC, Puerto Rico) and `data/1_year_seq_by_state/UnitedStates/`
    (saved as `us`, used only for its United States record, summary level 010): `<year>1<st><seq>000.zip` (estimates
    file `e<year>1<st><seq>000.txt`) and the geography file `g<year>1<st>.csv`, saved in `<year>/<st>/`.
  - the sequence/table lookup and the table shells of each release: {docs}
- **Years**: {years} (calendar years, 1-year estimates; areas of 65,000 people or more)
- **Tables**: {tables} (each only where the release has it)
- **Download date**: {today}
- **Licence**: public domain (U.S. Government Work). Data files not versioned (large); regenerated by
  `pipeline/download_acs1_seq_timeline.py`.
- **Use**: yearly figures of the United States and its states for the timeline (QUESTIONS.md Q84); transform:
  `pipeline/transform_acs1_seq_timeline.py`.
- **Files**: {files}; SHA-256 of each one in `MANIFEST.sha256` (rebuilt from the files on disk after each run).
"""


def get(url: str) -> bytes:
    for attempt in range(5):
        r = requests.get(url, headers=HEADERS, timeout=600)
        if r.status_code != 429 or attempt == 4:   # the server rate-limits the many folder listings: wait and retry
            break
        time.sleep(30 * (attempt + 1))
    r.raise_for_status()
    return r.content


def save(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    print(path.relative_to(OUT).as_posix(), len(content), "bytes")


_ARCHIVES: dict[tuple[int, str], bytes] = {}


def archive(year: int, state: str) -> bytes:
    """The state's whole archive of the release (all sequences and the geography file), fetched once."""
    if (year, state) not in _ARCHIVES:
        content = get(f"{SF}/{year}/data/1_year_by_state/{state}_All_Geographies.zip")
        if not content.startswith(b"PK"):
            raise ValueError(f"{year} {state}: whole archive rejected too")
        _ARCHIVES.clear()
        _ARCHIVES[(year, state)] = content
    return _ARCHIVES[(year, state)]


def sequences(lookup: bytes) -> dict[str, str]:
    """table -> sequence number (first one listed), for the tables of TABLES the release has."""
    out = {}
    for row in csv.reader(io.StringIO(lookup.decode("latin-1"))):
        if len(row) > 2 and row[1] in TABLES:
            out.setdefault(row[1], row[2])
    if set(TABLES[:6]) - set(out):
        raise ValueError(f"tables not in the lookup: {sorted(set(TABLES[:6]) - set(out))}")
    return out


def main(args: list[str]) -> int:
    source_only = "--source-only" in args
    years = [] if source_only else [int(a) for a in args if not a.startswith("--")] or YEARS
    for year in years:
        out = OUT / str(year)
        lookup_rel, shells_rel = DOCS[year]
        if not (out / Path(lookup_rel).name).exists():
            save(out / Path(lookup_rel).name, get(f"{SF}/{year}/{lookup_rel}"))
        if not (out / Path(shells_rel).name).exists():
            save(out / Path(shells_rel).name, get(f"{SF}/{year}/{shells_rel}"))
        seqs = sorted({s.zfill(4) for s in sequences((out / Path(lookup_rel).name).read_bytes()).values()})
        states = sorted(set(re.findall(r'href="([A-Za-z]+)/"', get(f"{SF}/{year}/{STATES}/").decode())))
        if set(states) != set(ABBR):
            raise ValueError(f"{year}: {len(states)} state folders (52 + UnitedStates expected)")
        for state in states:
            folder = f"{SF}/{year}/{STATES}/{state}"
            ab = ABBR[state]
            geo = f"g{year}1{ab}.csv"
            if not (out / ab / geo).exists():
                content = get(f"{folder}/{geo}")
                if not content.startswith(b"ACSSF"):
                    # "Request Rejected" page of the server's firewall: same file from the state's whole archive
                    print(f"  {year} {ab} {geo}: rejected, using {state}_All_Geographies.zip")
                    with zipfile.ZipFile(io.BytesIO(archive(year, state))) as z:
                        content = z.read(next(n for n in z.namelist() if n.lower().endswith(geo)))
                save(out / ab / geo, content)
            for seq in seqs:
                name = f"e{year}1{ab}{seq}000.txt"
                if (out / ab / name).exists():
                    continue
                content = get(f"{folder}/{year}1{ab}{seq}000.zip")
                if not content.startswith(b"PK"):
                    # the server's firewall rejects a few of these URLs ("Request Rejected" page): take the same file
                    # from the state's whole archive of that release instead
                    print(f"  {year} {ab} {seq}: rejected, using {state}_All_Geographies.zip")
                    content = archive(year, state)
                with zipfile.ZipFile(io.BytesIO(content)) as z:
                    member = next(n for n in z.namelist() if n.lower().endswith(name))
                    save(out / ab / name, z.read(member))
    on_disk = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name not in ("SOURCE.md", "MANIFEST.sha256"))
    (OUT / "MANIFEST.sha256").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
                                                 f"{p.relative_to(OUT).as_posix()}\n" for p in on_disk),
                                         encoding="utf-8", newline="\n")
    per_year = {y.name: sum(1 for p in on_disk if p.relative_to(OUT).parts[0] == y.name)
                for y in sorted(OUT.iterdir()) if y.is_dir()}
    (OUT / "SOURCE.md").write_text(SOURCE_MD.format(
        sf=SF, first=YEARS[0], last=YEARS[-1], years=", ".join(map(str, YEARS)), tables=", ".join(TABLES),
        docs="; ".join(f"{y}: `{a}`, `{b}`" for y, (a, b) in DOCS.items()), today=date.today().isoformat(),
        files=", ".join(f"{n} files for {y}" for y, n in per_year.items())), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
