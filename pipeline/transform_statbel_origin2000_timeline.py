"""Belgium, Statbel "Population par origine et pays de naissance, par commune" at 1 January 2000
(download_statbel_origin2000_timeline.py) -> common format, for the first step of the timeline (QUESTIONS.md Q125:
the last official figures up to 2000).

Reads   data/raw/belgique/statbel_origin2000_timeline/Origine_par_commune.xlsx (sheet "2000")
Writes  data/processed/belgique_statbel_origin2000_timeline.parquet (parquet: the LAU 'no data' rows of all Europe
        would make a large CSV) and the .labels_en.json sidecar

Population of the National Register on 1 January 2000:
  citizenship       (layer culture)  the three origin groups of the table, as published: "Belge d'origine belge",
                                     "Belge ayant une origine étrangère" (Belgian citizens whose first registered
                                     nationality, or that of a parent, is foreign) and "Non-belge". Checked to add
                                     up to the published TOTAL.
  country_of_birth  (layer culture)  "Né en Belgique" / "Né hors Belgique" of the TOTAL columns (the table has no
                                     country detail). Checked to add up to the same total.
Categories as published (French edition); English labels in the sidecar.

Levels (rows of the sheet: Belgium, regions, provinces, arrondissements and the 589 communes of 1 January 2000):
  NUTS0  "Belgique".
  NUTS2  the ten provinces and the Brussels-Capital Region. A province is the NUTS 2 unit of its communes (LAU 2024 -
         NUTS 2024 correspondence, checked to be one unit per province); the communes of every province are checked
         to add up to its row. Provinces have not changed since 1995.
  LAU    a commune whose INS code is a LAU 2024 commune: its territory is unchanged. The communes merged on
         1 January 2019 got new codes (their 2000 parts have no LAU 2024 polygon; nothing is summed), and the
         communes renumbered in 2019 with the new arrondissements of Hainaut have other codes in LAU 2024; without an
         official code correspondence in this source they stay 'no data', as do the merged ones.
  The arrondissements (NUTS 3) are not used: several were redrawn in 2019.
Every other region of the levels used gets 'no data'.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "belgique/statbel_origin2000_timeline"
RAW = schema.RAW_DIR / "belgique" / "statbel_origin2000_timeline"
FILE = RAW / "Origine_par_commune.xlsx"
OUT = schema.PROCESSED_DIR / "belgique_statbel_origin2000_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "belgique_statbel_origin2000_timeline.labels_en.json"
YEAR = 2000
LAYER = "culture"
BELGIAN, FOREIGN_ORIGIN, NON_BELGIAN = "Belge d'origine belge", "Belge ayant une origine étrangère", "Non-belge"
BORN_IN, BORN_OUT = "Né en Belgique", "Né hors Belgique"
BRUSSELS = "Région de Bruxelles-Capitale"
LABELS_EN = {
    "citizenship": {BELGIAN: "Belgian of Belgian origin", FOREIGN_ORIGIN: "Belgian of foreign origin",
                    NON_BELGIAN: "Non-Belgian"},
    "country_of_birth": {BORN_IN: "Born in Belgium", BORN_OUT: "Born outside Belgium"},
}


def have_raw() -> bool:
    return FILE.is_file()


def clean(s) -> str:
    return re.sub(r"\s+", " ", str(s).replace("’", "'")).strip()


def read(year: int = YEAR, file: Path = FILE, wb=None) -> pd.DataFrame:
    """Rows of one year's sheet: name, code, the three origin totals, born in / outside Belgium and the total.
    (Also used for the later years by transform_statbel_origin.py: every sheet has the same layout.)"""
    ws = (wb or openpyxl.load_workbook(file, read_only=True))[str(year)]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    if f"01/01/{year}" not in str(rows[0][0]):
        raise ValueError(f"sheet {year}: title {rows[0][0]!r}")
    hi = next(i for i, r in enumerate(rows) if r[0] is not None and clean(r[0]) == "Lieu de Résidence")
    groups, sub = rows[2], rows[hi - 1]
    # top heading of each block (carried to the right), and the "Total belge ayant une origine étrangère" block
    top, current = {}, None
    for c in range(2, len(groups)):
        if groups[c] is not None:
            current = clean(groups[c])
        top[c] = current
    total_foreign_origin = next(c for r in rows[3:hi - 1] for c, x in enumerate(r)
                                if x is not None and clean(x) == "Total belge ayant une origine étrangère")

    def col(block: str, part: str, start: int | None = None) -> int:
        cols = [c for c in top if top[c] == block and sub[c] is not None and clean(sub[c]) == part
                and (start is None or start <= c < start + 3)]
        if len(cols) != 1 and start is None:
            cols = cols[:1] if block != FOREIGN_ORIGIN else []
        if len(cols) != 1:
            raise ValueError(f"sheet {year}: column {block} / {part}: {cols}")
        return cols[0]

    columns = {BELGIAN: col(BELGIAN, "Total"), FOREIGN_ORIGIN: col(FOREIGN_ORIGIN, "Total", total_foreign_origin),
               NON_BELGIAN: col(NON_BELGIAN, "Total"), BORN_IN: col("TOTAL", BORN_IN), BORN_OUT: col("TOTAL", BORN_OUT),
               "total": col("TOTAL", "Total")}
    data = [[clean(r[0]), str(int(r[1])), *[float(r[c]) for c in columns.values()]]
            for r in rows[hi + 1:] if r[0] is not None and r[1] is not None]
    df = pd.DataFrame(data, columns=["name", "code", *columns])
    for parts in ([BELGIAN, FOREIGN_ORIGIN, NON_BELGIAN], [BORN_IN, BORN_OUT]):
        if (df[parts].sum(axis=1) != df["total"]).any():
            raise ValueError(f"sheet {year}: {parts} do not add up to the total")
    return df


def year_rows(year: int, df: pd.DataFrame, source_id: str, lau_ok=None, drop=frozenset()) -> list[dict]:
    """Common-format rows of one year (data and 'no data'). lau_ok: LAU ids that may be used (default: every Belgian
    LAU 2024 code present in the sheet); drop: (variable, level) pairs left out, as 'no data', in this year."""
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    lau_n3 = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str).set_index("lau_id")["nuts3"]
    be_lau = set(lau.loc[lau["region_id"].str.startswith("BE_"), "region_id"])
    value_cols = [BELGIAN, FOREIGN_ORIGIN, NON_BELGIAN, BORN_IN, BORN_OUT, "total"]

    units: list[tuple[str, str, str, pd.Series]] = []        # (region id, level, boundary version, row)
    # the sheet lists each province (the two Brabant provinces together), then its arrondissements, each followed by
    # its communes; the Brussels arrondissement (= the Brussels-Capital Region row) stands among those of Brabant
    country, brussels, groups, arrondissements = None, None, [], []
    after_province = False
    for _, r in df.iterrows():
        name = r["name"]
        if name == "Belgique":
            country = r
        elif name == BRUSSELS:
            brussels = r
        elif name.startswith("Région"):
            continue
        elif name.startswith("Province"):
            if not after_province:
                groups.append(([], []))              # (province rows, arrondissements)
            groups[-1][0].append(r)
            after_province = True
        elif name.startswith("Arrondissement"):
            arrondissements.append(dict(row=r, sum=0, nuts2=set()))
            groups[-1][1].append(arrondissements[-1])
            after_province = False
        else:                                        # commune
            rid = f"BE_{r['code']}"
            arr = arrondissements[-1]
            arr["sum"] = arr["sum"] + r[value_cols]
            if rid in be_lau:
                if lau_ok is None or rid in lau_ok:
                    units.append((rid, "LAU", "LAU2024", r))
                arr["nuts2"].add(lau_n3[rid][:4])
    if country is None or brussels is None:
        raise ValueError("Belgium or Brussels row missing")
    for arr in arrondissements:
        if (arr["sum"] != arr["row"][value_cols]).any():
            raise ValueError(f"{arr['row']['name']}: its communes do not add up to its row")
    provinces = []                                    # (row, NUTS 2 units of its communes)
    for rows_, arrs in groups:
        if len(rows_) == 1:
            provinces.append((rows_[0], arrs))
            continue
        # several provinces listed together: an arrondissement goes with those of its NUTS 2 unit, and each such
        # set of arrondissements is the province (or Brussels) whose row it adds up to
        by_unit: dict[str, list] = {}
        for arr in arrs:
            if len(arr["nuts2"]) != 1:
                raise ValueError(f"{arr['row']['name']}: NUTS 2 units {arr['nuts2']}")
            by_unit.setdefault(next(iter(arr["nuts2"])), []).append(arr)
        candidates = rows_ + [brussels]
        for unit, members in by_unit.items():
            total = sum(m["row"][value_cols] for m in members)
            hit = [c for c in candidates if (c[value_cols] == total).all()]
            if len(hit) != 1:
                raise ValueError(f"{unit}: matches {[h['name'] for h in hit]}")
            provinces.append((hit[0], members))
    if len(provinces) != 11 or len({r["name"] for r, _ in provinces}) != 11:
        raise ValueError(f"{len(provinces)} provinces (with Brussels)")
    for row, arrs in provinces:
        n2 = set().union(*(a["nuts2"] for a in arrs))
        if len(n2) != 1:
            raise ValueError(f"{row['name']}: NUTS 2 units {n2}")
        if (sum(a["row"][value_cols] for a in arrs) != row[value_cols]).any():
            raise ValueError(f"{row['name']}: its arrondissements do not add up to its row")
        units.append((next(iter(n2)), "NUTS2", "NUTS2024", row))
    if len({u[0] for u in units if u[1] == "NUTS2"}) != 11:
        raise ValueError("two provinces on one NUTS 2 unit")
    if (sum(row[value_cols] for row, _ in provinces) != country[value_cols]).any():
        raise ValueError("the provinces and Brussels do not add up to Belgium")
    units.append(("BE", "NUTS0", "NUTS2024", country))

    variables = {"citizenship": [BELGIAN, FOREIGN_ORIGIN, NON_BELGIAN], "country_of_birth": [BORN_IN, BORN_OUT]}
    rows = []
    for rid, level, bv, r in units:
        for variable, cats in variables.items():
            if (variable, level) in drop:
                continue
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER, variable=variable,
                          category=c, value=r[c], share=r[c] / r["total"], source_id=source_id)
                     for c in cats if r[c] > 0]
    reg = pd.concat([nuts[nuts["level"].isin(["NUTS0", "NUTS2"])], lau])
    for variable in variables:
        have = {u[0] for u in units if (variable, u[1]) not in drop}
        rows += [dict(region_id=rid, level=lvl, boundary_version=bv, year=year, layer=LAYER, variable=variable,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=source_id)
                 for bv, lvl, rid in zip(reg["boundary_version"], reg["level"], reg["region_id"]) if rid not in have]
    return rows


def transform() -> tuple[pd.DataFrame, dict]:
    rows = year_rows(YEAR, read(), SOURCE_ID)
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), LABELS_EN


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions by level", d.drop_duplicates(["level", "region_id"]).groupby("level").size()
          .to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
