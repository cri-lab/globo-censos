r"""Download the election-mode sources (QUESTIONS.md Q164): EU-NED national parliamentary results by NUTS region, and
the party-family reference files (ParlGov, Party Facts) used to colour the parties.

User decisions 2026-12-10 (Q164): national parliamentary elections, coloured by party family; EU-NED first; parties
without a ParlGov family (coalitions, unlinked parties) get the family of the party leading them, from the list
approved by the user (config/election_families.yaml).

Sources, all on Harvard Dataverse under CC0 1.0 (checked on every download):
- EU-NED v2.0, "The European NUTS-Level Election Dataset" (doi:10.7910/DVN/IQRYP5): `eu_ned_national_nuts2024.tab`
  (national parliamentary results by party and NUTS 2024 region) and its codebook. ~21 MB: not versioned.
- ParlGov 2024 Release (doi:10.7910/DVN/2VZ5ZC): `view_party.tab` (party families) and `codebook.md`. Versioned.
- Party Facts, Version 2023 (doi:10.7910/DVN/TJINLQ): `external-parties.csv` (links between the party ids of
  EU-NED, which uses Party Facts ids, and ParlGov). ~9 MB: not versioned. (The live Party Facts site states no
  licence, so its Dataverse edition, CC0, is used.)

Writes  data/raw/europa/euned_national/{eu_ned_national_nuts2024.tab, eu_ned_national_nuts2024_codebook.pdf, SOURCE.md}
        data/raw/world/parlgov_partyfacts/{view_party.tab, codebook.md, external-parties.csv, SOURCE.md}

Usage:
  .venv\Scripts\python.exe pipeline/download_euned_national.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

API = "https://dataverse.harvard.edu/api"
HEADERS = {"User-Agent": "census-globe-pipeline"}
EUNED_DIR = schema.RAW_DIR / "europa" / "euned_national"
REF_DIR = schema.RAW_DIR / "world" / "parlgov_partyfacts"
# (doi, {file name: file id}, target folder); original format (`format=original`) for tabular files.
DATASETS = [
    ("doi:10.7910/DVN/IQRYP5", {"eu_ned_national_nuts2024.tab": 14444453,
                                "eu_ned_national_nuts2024_codebook.pdf": 14444455}, EUNED_DIR),
    ("doi:10.7910/DVN/2VZ5ZC", {"view_party.tab": 10437089, "codebook.md": 10437085}, REF_DIR),
    ("doi:10.7910/DVN/TJINLQ", {"external-parties.csv": 7675616}, REF_DIR),
]

EUNED_MD = """# EU-NED v2.0 — national parliamentary elections by NUTS 2024 region

- **Dataset**: Schraff, Dominik, Ioannis Vergioglou and Buket Buse Demirci. "EU-NED: The European NUTS-Level Election
  Dataset", version {version} (released {release}), Harvard Dataverse, https://doi.org/10.7910/DVN/IQRYP5
  (ETH Zurich, European Politics Research Group; supported by the European Commission's Joint Research Centre).
- **Files**:
{files}
- **Content**: national parliamentary election results by party for every NUTS region at the lowest level the source
  reaches (NUTS 3 in most countries; NUTS 2 for Ireland and the United Kingdom; NUTS 1 for Slovenia), 32 countries
  (EU, Norway, Switzerland, the United Kingdom, Turkey), elections 1990-2025. Columns: country, nutslevel, nuts2016,
  nuts2024, regionname, year (e.g. "2024 (June)" when a country held two elections that year), party_abbreviation,
  party_english, party_native, partyfacts_id, partyvote, electorate, totalvote, validvote.
- **Processing in the source** (codebook): results collected from the national electoral authorities (some early
  elections from the European Election Database, cross-checked with official national totals) and aggregated from
  municipalities or polling stations to NUTS 2024; where a municipality was split between successors, its votes were
  apportioned with population weights (a few historical cases, e.g. the Netherlands, Finland). Votes cast abroad are
  generally excluded. Parties below 1 % nationally and in every region are grouped as "OTHER".
- **Kind of source**: academic compilation of official election results.
- **Download date**: {date}
- **Licence**: CC0 1.0 (Dataverse record). The results file (~21 MB) is not versioned (regenerate with the download
  script); the codebook is versioned.
- **Please cite**: Schraff, Dominik, Ioannis Vergioglou and Buket Buse Demirci. 2022. The European NUTS-Level Election
  Dataset: A Tool to Map the European Electoral Geography. Party Politics. https://doi.org/10.1177/13540688221083553
- **Reproduce**: `pipeline/download_euned_national.py`, then `pipeline/transform_euned_national.py`.
"""

REF_MD = """# Party families: ParlGov 2024 and Party Facts 2023 (reference files for the election mode)

Not map data: used only to colour the parties of the election mode by family (QUESTIONS.md Q164).

- **ParlGov 2024 Release**: Döring, Holger and Philip Manow. ParlGov 2024 Release, Harvard Dataverse,
  https://doi.org/10.7910/DVN/2VZ5ZC (version {pg_version}, released {pg_release}). File `view_party.tab`: one row per
  party with its ParlGov party family (`family_name`).
- **Party Facts, Version 2023**: Bederke, Paul, Holger Döring and Sven Regel. Party Facts – Version 2023, Harvard
  Dataverse, https://doi.org/10.7910/DVN/TJINLQ (version {pf_version}, released {pf_release}). File
  `external-parties.csv`: links between the party ids of other datasets (dataset_key "parlgov" -> dataset_party_id)
  and the Party Facts id (`partyfacts_id`), which EU-NED uses.
- **Files**:
{files}
- **Download date**: {date}
- **Licence**: CC0 1.0 (both Dataverse records). `view_party.tab` and `codebook.md` are versioned;
  `external-parties.csv` (~9 MB) is not (regenerate with the download script).
- **Please cite**: Döring, H., & Regel, S. (2019). Party Facts: A database of political parties worldwide. Party
  Politics, 25(2), 97-109; Bederke, P., Döring, H., & Regel, S. Party Facts – Version 2023 (Dataverse); and the
  ParlGov 2024 Release above.
- **Reproduce**: `pipeline/download_euned_national.py`.
"""


def main() -> int:
    files: dict[Path, list[str]] = {EUNED_DIR: [], REF_DIR: []}
    meta: dict[str, tuple[str, str]] = {}
    for doi, wanted, folder in DATASETS:
        r = requests.get(f"{API}/datasets/:persistentId/", params={"persistentId": doi}, headers=HEADERS, timeout=60)
        r.raise_for_status()
        latest = r.json()["data"]["latestVersion"]
        if (latest.get("license") or {}).get("name") != "CC0 1.0":
            raise ValueError(f"{doi}: unexpected licence {latest.get('license')}")
        ids = {f["dataFile"]["filename"]: f["dataFile"]["id"] for f in latest["files"]}
        meta[doi] = (f"{latest.get('versionNumber')}.{latest.get('versionMinorNumber')}",
                     str(latest.get("releaseTime", ""))[:10])
        folder.mkdir(parents=True, exist_ok=True)
        for name, fid in wanted.items():
            if ids.get(name) != fid:
                raise ValueError(f"{doi} {name}: file id changed on Dataverse ({ids.get(name)}); update DATASETS")
            url = f"{API}/access/datafile/{fid}"
            params = {"format": "original"} if name.endswith(".tab") else None
            resp = requests.get(url, params=params, headers=HEADERS, timeout=600)
            resp.raise_for_status()
            (folder / name).write_bytes(resp.content)
            shown = url + ("?format=original" if params else "")
            files[folder].append(f"  - `{name}` ({shown}); {len(resp.content)} bytes, "
                                 f"SHA-256 {hashlib.sha256(resp.content).hexdigest()}.")
            print(f"Saved {folder / name} ({len(resp.content)} bytes)")
    today = dt.date.today().isoformat()
    v, rel = meta["doi:10.7910/DVN/IQRYP5"]
    (EUNED_DIR / "SOURCE.md").write_text(EUNED_MD.format(version=v, release=rel, files="\n".join(files[EUNED_DIR]),
                                                         date=today), encoding="utf-8")
    (pgv, pgr), (pfv, pfr) = meta["doi:10.7910/DVN/2VZ5ZC"], meta["doi:10.7910/DVN/TJINLQ"]
    (REF_DIR / "SOURCE.md").write_text(REF_MD.format(pg_version=pgv, pg_release=pgr, pf_version=pfv, pf_release=pfr,
                                                     files="\n".join(files[REF_DIR]), date=today), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
