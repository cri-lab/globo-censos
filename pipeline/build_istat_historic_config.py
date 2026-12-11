r"""Writes config/historic_units/it.yaml and data/boundaries/sources/it_hist_lau2024.csv: the 2001 Italian provinces and
regions whose territory is not one of today's NUTS 2024 regions (user decision 2026-12-10, hybrid option).

The units are those istat_territory.classify finds for the 2001 census (transform_istat_census2001_timeline.geography:
ISTAT census 2001 municipalities and populations, ISTAT's list of administrative changes since 1991, Eurostat's LAU
2024 - NUTS 2024 correspondence): kind "union" -> `nuts2024` members, kind "lau" -> LAU 2024 members listed in the CSV
(columns unit_id, lau_id). The 1991 regions of transform_istat_italy_seriestoriche_timeline.py are the same as 2001's
(that script checks no municipality changed region between the two censuses), so they reuse these units.
Province names: the 3-digit rows of ISTAT's RCS file of 2002 (data/raw/italia/istat_rcs_timeline/2002/, same codes);
region names: GISCO's NUTS 2024 catalogue.

Then run:  .venv\Scripts\python.exe pipeline/build_historic_units.py it

Usage:  .venv\Scripts\python.exe pipeline/build_istat_historic_config.py
"""
from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import istat_territory as itt  # noqa: E402
import schema  # noqa: E402
import transform_istat_census2001_timeline as c01  # noqa: E402

LAU_CSV = Path("data") / "boundaries" / "sources" / "it_hist_lau2024.csv"
NAMES_YEAR = 2002


def province_names() -> dict[str, str]:
    path = schema.RAW_DIR / "italia" / "istat_rcs_timeline" / str(NAMES_YEAR) / f"Dati_RCS_cittadinanza_{NAMES_YEAR}.zip"
    with zipfile.ZipFile(path) as z:
        (member,) = z.namelist()
        df = pd.read_csv(io.BytesIO(z.read(member)), sep=";", dtype={"Codice Istat": str})
    t = df.drop_duplicates("Codice Istat")
    t = t[t["Codice Istat"].str.len() == 3]
    return dict(zip(t["Codice Istat"], t["Denominazione"]))


def main() -> int:
    munis, _ = c01.read_sections()
    geo = c01.geography(munis)
    pnames = province_names()
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    rnames = dict(zip(cat["region_id"], cat["name"]))
    lines = [
        "# Historic units of Italy (pipeline/build_historic_units.py, user decision 2026-12-10).",
        "# Written by pipeline/build_istat_historic_config.py: do not edit by hand.",
        f"version: {itt.HIST_VERSION}",
        "country: IT",
        "definition: >-",
        "  Provinces and regions of the 2001 census (and the 1991 regions, the same territory) whose territory is not one",
        "  of today's NUTS 2024 regions. Each 2001 municipality of the ISTAT census files is followed through ISTAT's list",
        "  of administrative changes since 1991 (SITUAS report 129) to the LAU 2024 units it lies in today",
        "  (pipeline/istat_territory.py); a unit is the union of the NUTS 2024 regions (old Milano, old Ascoli Piceno) or",
        "  of the LAU 2024 units (data/boundaries/sources/it_hist_lau2024.csv) its municipalities became. Transfers of a",
        "  piece of land between two existing municipalities are not followed (one between provinces since 1991:",
        "  Posada / Budoni, 2011, inside the 2001 province of Nuoro).",
        "units:",
    ]
    lau_rows = []
    for level in ("NUTS2", "NUTS3"):
        for u in geo[level]:
            if u.kind not in ("union", "lau"):
                continue
            uid = itt.hist_id(u)
            name = rnames[u.code] if level == "NUTS2" else pnames[u.code]
            lines += [f"  - id: {uid}", f"    level: {level}", f"    name: \"{name}\""]
            if u.kind == "union":
                lines.append(f"    nuts2024: [{', '.join(u.nuts)}]")
            else:
                lines.append(f"    lau2024_csv: {LAU_CSV.as_posix()}")
                lau_rows += [dict(unit_id=uid, lau_id=x) for x in u.lau]
            print(uid, level, name, u.kind, len(u.nuts or u.lau), f"{u.share:.4%}")
    itt.HIST_CONFIG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out = schema.ROOT / LAU_CSV
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(lau_rows).to_csv(out, index=False)
    print(itt.HIST_CONFIG, out, len(lau_rows), "LAU rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
