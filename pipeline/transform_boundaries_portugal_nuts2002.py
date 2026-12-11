"""Portugal: historic units for figures published on the NUTS of 2002 (and on the mainland as a whole), for
pipeline/build_historic_units.py (user decision 2026-12-10, "either it covers the whole country or nothing").

Reads   data/raw/portugal/ine_census2011_timeline/0006351.meta.json (INE's place classification of the 2001/2011
        censuses: which municipality belongs to which NUTS II / NUTS III region of the 2002 NUTS; the same file and
        reading as transform_ine_portugal_census2001_timeline.py, which checks it against the 2001 tables)
        data/boundaries/LAU2024.nuts2024.csv, NUTS2024.regions.csv (GISCO)
Writes  config/historic_units/pt.yaml
        data/boundaries/sources/pt_nuts2002_lau2024.csv (unit_id, lau_id)

Portugal's 308 municipalities have not changed since 1998, so every 2002 region is a union of today's municipalities,
and a municipality is the union of its LAU 2024 parishes (LAU id PT_<municipality code><parish>). Each 2002 region
that is not itself a NUTS 2024 region becomes a unit:
  - members `nuts2024` when its municipalities are exactly those of a set of NUTS 2024 NUTS 3 regions (old Centro,
    Lisboa and Alentejo NUTS 2),
  - else `lau2024_csv`: the LAU 2024 parishes of its municipalities (the old NUTS 3 subregions redrawn in 2013).
Also the unit "Continente" (NUTS 1 PT1 as a whole, drawn at NUTS 2 level), where INE's historical census series
publishes the 1991 figures for the mainland and no mainland NUTS 2 region (transform_ine_portugal_census_historical_
timeline.py).
Unit ids: PT-HIST-<INE code of the 2002 region> (e.g. PT-HIST-16 old Centro, PT-HIST-161 Baixo Vouga); PT-HIST-1
Continente.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

CLASSIFICATION = schema.RAW_DIR / "portugal" / "ine_census2011_timeline" / "0006351.meta.json"
OUT_YAML = schema.ROOT / "config" / "historic_units" / "pt.yaml"
OUT_CSV = schema.BOUNDARIES_DIR / "sources" / "pt_nuts2002_lau2024.csv"
VERSION = "PTHIST"
CONTINENTE = "PT-HIST-1"


def unit_id(code: str) -> str:
    return f"PT-HIST-{code}"


def classification() -> tuple[dict[str, str], dict[str, set[str]]]:
    """({2002 region code: official name}, {2002 region code: municipality codes}), NUTS II and NUTS III only."""
    meta = json.loads(CLASSIFICATION.read_text(encoding="utf-8"))
    cats = sorted((c[k][0] for c in meta[0]["Dimensoes"]["Categoria_Dim"] for k in c if k.startswith("Dim_Num2_")),
                  key=lambda c: int(c["categ_ord"]))
    names, members = {}, {}
    n2 = n3 = None
    for c in cats:
        lv, cid, name = c["categ_nivel"], c["cat_id"], c["categ_dsg"].strip()
        if lv == "3":
            n2, names[cid] = cid, name
        elif lv == "4":
            n3, names[cid] = cid, name
        elif lv == "5":
            members.setdefault(n2, set()).add(cid)
            members.setdefault(n3, set()).add(cid)
    return names, members


def main() -> int:
    names, members = classification()
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("PT_")].assign(muni=lambda d: d["lau_id"].str[3:7])
    m_n3 = lau.groupby("muni")["nuts3"].unique()
    if (m_n3.str.len() != 1).any() or len(m_n3) != 308:
        raise ValueError("municipalities in several NUTS 3 regions, or not 308")
    m_n3 = {m: n[0] for m, n in m_n3.items()}
    n3_munis: dict[str, set[str]] = {}
    for m, n in m_n3.items():
        n3_munis.setdefault(n, set()).add(m)
    if set().union(*members.values()) != set(m_n3):
        raise ValueError("classification and LAU 2024 municipalities differ")

    units, lau_rows = [], []
    for code in sorted(members, key=lambda c: (len(c), c)):
        ms = members[code]
        level = {2: "NUTS2", 3: "NUTS3"}[len(code)]
        n3s = sorted({m_n3[m] for m in ms})
        if not all(n3_munis[n] <= ms for n in n3s):
            exact = None
        else:
            exact = n3s
            cut = 4 if level == "NUTS2" else 5
            if len({n[:cut] for n in n3s}) == 1 and \
                    {m for m, n in m_n3.items() if n[:cut] == n3s[0][:cut]} == ms:
                continue   # the same territory as one NUTS 2024 region: the data go there, no unit needed
        unit = {"id": unit_id(code), "level": level, "name": names[code]}
        if exact:
            unit["nuts2024"] = exact
        else:
            unit["lau2024_csv"] = OUT_CSV.relative_to(schema.ROOT).as_posix()
            lau_rows += [(unit["id"], lid) for lid in sorted(lau.loc[lau["muni"].isin(ms), "lau_id"])]
        units.append(unit)
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    pt1 = nuts[(nuts["level"] == "NUTS1") & (nuts["region_id"] == "PT1")]
    if len(pt1) != 1:
        raise ValueError("NUTS 2024 PT1 (Continente) not in the catalog")
    units.insert(0, {"id": CONTINENTE, "level": "NUTS2", "name": pt1["name"].iloc[0], "nuts2024": ["PT1"]})

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(lau_rows, columns=["unit_id", "lau_id"]).to_csv(OUT_CSV, index=False)
    lines = [
        "# Historic / non-NUTS units of Portugal (pipeline/build_historic_units.py, user decision 2026-12-10).",
        "# Written by pipeline/transform_boundaries_portugal_nuts2002.py: do not edit by hand.",
        f"version: {VERSION}",
        "country: PT",
        "definition: >-",
        "  INE's place classification of the 2001/2011 censuses (data/raw/portugal/ine_census2011_timeline/",
        "  0006351.meta.json) gives the municipalities of each NUTS II / NUTS III region of the 2002 NUTS; the 308",
        "  municipalities are unchanged since 1998 and each is the union of its LAU 2024 parishes (GISCO). A 2002 region",
        "  equal to a union of NUTS 2024 NUTS 3 regions lists them; the others list their parishes",
        f"  ({OUT_CSV.relative_to(schema.ROOT).as_posix()}). PT-HIST-1 is NUTS 2024 PT1 (Continente), where INE's",
        "  historical census series publishes the 1991 mainland figures.",
        "units:",
    ]
    for u in units:
        lines.append(f"  - id: {u['id']}")
        lines.append(f"    level: {u['level']}")
        lines.append(f"    name: {json.dumps(u['name'], ensure_ascii=False)}")
        if "nuts2024" in u:
            lines.append(f"    nuts2024: [{', '.join(u['nuts2024'])}]")
        else:
            lines.append(f"    lau2024_csv: {u['lau2024_csv']}")
    OUT_YAML.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(OUT_YAML, len(units), "units;", OUT_CSV, len(lau_rows), "parishes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
