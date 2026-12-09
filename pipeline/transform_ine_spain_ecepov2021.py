"""INE Spain ECEPOV-2021, most frequent initial language -> data/processed/espana_ine_ecepov2021.csv.

Source: data/raw/espana/ine_ecepov2021 (pipeline/download_ine_spain_ecepov2021.py; SOURCE.md there). Sample survey of
the 2021 census programme, reference date 1 January 2021.

Variable: INE's "lengua inicial más frecuente" -> `mother_tongue` (layer `language`), the project's variable for the
first language(s) learned at home (as Statistics Canada's and the Czech census's mother tongue). Each person is
counted once: the single languages, the most frequent pairs ("Castellano y catalán"...) and "Otra" add up exactly to
the published "Total" (checked, up to rounding of a few persons); shares are of that total. Categories as published (Spanish). INE's English edition
of these tables keeps the Spanish language names, so the English labels (sidecar .labels_en.json) are the plain
translations in EN_LABELS; a new category stops the transform until it is added. Only the "Total" of place of birth,
age and sex.

Levels (NUTS 2024): NUTS 0 = table 55485 (Spain); NUTS 2 = the 19 community/city tables 55528-55546, matched to their
NUTS 2 region by population (the sum of its provinces' published totals), as transform_ine_spain_ecp.py does;
NUTS 3 = the 52 province tables 55673-55724, INE province code = position (01-52), mapped to NUTS 3 with the Eurostat
LAU 2024 - NUTS 2024 correspondence, and checked against the place name in the table title. The Balearic (07) and
the two Canary provinces (35, 38) are split into island NUTS 3 units that INE does not publish: no NUTS 3 rows (the
communities ES53 / ES70 are shown there by build_dev_geojson.py, FILL_DOWN). Nothing is summed or estimated. Every
other region of the NUTS 2024 catalogue gets an explicit `no data` row at each level.

Usage:  .venv\\Scripts\\python.exe pipeline/transform_ine_spain_ecepov2021.py
"""
from __future__ import annotations

import html
import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "espana/ine_ecepov2021"
RAW = schema.RAW_DIR / "espana" / "ine_ecepov2021"
OUT = schema.PROCESSED_DIR / "espana_ine_ecepov2021.csv"
LABELS_OUT = schema.PROCESSED_DIR / "espana_ine_ecepov2021.labels_en.json"
BOUNDARY = "NUTS2024"
LAYER = "language"
VARIABLE = "mother_tongue"
YEAR = 2021
TOLERANCE = 0.5
# Survey estimates are rounded to whole persons one by one: the categories may differ from the published Total by a
# few persons (e.g. Araba: 319,386 vs 319,384). Shares are of the published Total, as INE's percentages.
REL_TOLERANCE = 1e-4
# Some provinces leave a language cell empty (survey estimate not published, e.g. Inglés in Ávila): the people of the
# empty cells are one row, the published Total minus the published cells (as the Polish census residual), never split.
SUPPRESSED = "Not published (suppressed cells: total minus published languages)"
NATIONAL = 55485
COMMUNITIES = list(range(55528, 55547))
PROVINCES = list(range(55673, 55725))
TOTALS = {"Lugar de nacimiento": "Total", "Edad": "Total", "Sexo": "Ambos Sexos"}
CATEGORY_VARIABLE = "Lengua"
EN_LABELS = {
    "Castellano": "Spanish", "Catalán": "Catalan", "Valenciano": "Valencian", "Gallego": "Galician",
    "Euskera": "Basque", "Árabe": "Arabic", "Rumano": "Romanian", "Inglés": "English", "Francés": "French",
    "Italiano": "Italian", "Alemán": "German", "Otra": "Other",
    "Castellano y catalán": "Spanish and Catalan", "Castellano y valenciano": "Spanish and Valencian",
    "Castellano y gallego": "Spanish and Galician", "Castellano y euskera": "Spanish and Basque",
    "Castellano y árabe": "Spanish and Arabic", "Castellano y rumano": "Spanish and Romanian",
    "Castellano e inglés": "Spanish and English", "Castellano y francés": "Spanish and French",
    "Castellano e italiano": "Spanish and Italian", "Castellano y alemán": "Spanish and German",
    "Castellano, inglés y francés": "Spanish, English and French", "Francés y árabe": "French and Arabic",
}


def series(table: int) -> list[dict]:
    return json.loads((RAW / f"{table}.json").read_text(encoding="utf-8"))


def cells(table: int) -> tuple[dict[str, float], dict[str, str]]:
    """({Spanish category: value} over the totals of place of birth, age and sex, incl. "Total"; {Spanish: English})."""
    values, labels, suppressed = {}, {}, []
    for s in series(table):
        md = {m["T3_Variable"]: m for m in s["MetaData"]}
        if set(md) != set(TOTALS) | {CATEGORY_VARIABLE}:
            raise ValueError(f"table {table}: unexpected dimensions {sorted(md)}")
        if any(md[k]["Nombre"] != v for k, v in TOTALS.items()):
            continue
        (d,) = s["Data"]
        if d["Valor"] is None:
            suppressed.append(md[CATEGORY_VARIABLE]["Nombre"])   # empty cell: figure not published (small sample)
            continue
        cat = md[CATEGORY_VARIABLE]
        values[cat["Nombre"]] = float(d["Valor"])
        if cat["Nombre"] != "Total":
            if cat["Nombre"] not in EN_LABELS:
                raise ValueError(f"table {table}: new category {cat['Nombre']!r}: add it to EN_LABELS")
            labels[cat["Nombre"]] = EN_LABELS[cat["Nombre"]]
    if "Total" not in values:
        raise ValueError(f"table {table}: no Total")
    listed = sum(v for k, v in values.items() if k != "Total")
    gap = values["Total"] - listed
    if suppressed and gap > max(TOLERANCE, REL_TOLERANCE * values["Total"]):
        # the suppressed languages are kept together as published total minus the published cells, never estimated
        values[SUPPRESSED] = gap
        labels[SUPPRESSED] = SUPPRESSED
        listed += gap
    if abs(listed - values["Total"]) > max(TOLERANCE, REL_TOLERANCE * values["Total"]):
        raise ValueError(f"table {table}: categories {listed} != Total {values['Total']}")
    return values, labels


def titles() -> dict[int, str]:
    """{table id: place name} from the saved INEbase index pages (text before the first ". ")."""
    out = {}
    for page in RAW.glob("index_*.html"):
        text = page.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'data-tabla="1-(\d+)" class="[^"]*">([^<]*)</a>', text):
            out[int(m.group(1))] = html.unescape(m.group(2)).split(". ")[0]
    return out


def fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if c.isalnum())


def geography() -> tuple[dict[str, str], dict[str, str], pd.DataFrame]:
    """(province code -> NUTS 3 where the province is one NUTS 3 unit, province code -> NUTS 2, NUTS 2024 catalogue)."""
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("ES_")].copy()
    lau["prov"] = lau["lau_id"].str[3:5]
    per = lau.groupby("prov")["nuts3"].unique()
    prov_nuts3 = {p: n[0] for p, n in per.items() if len(n) == 1}
    prov_nuts2 = dict(zip(lau["prov"], lau["nuts3"].str[:4]))
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    return prov_nuts3, prov_nuts2, nuts[nuts["boundary_version"] == BOUNDARY]


def rows_of(rid: str, level: str, values: dict[str, float]) -> list[dict]:
    total = values["Total"]
    return [dict(region_id=rid, level=level, boundary_version=BOUNDARY, year=YEAR, layer=LAYER, variable=VARIABLE,
                 category=cat, value=v, share=v / total, source_id=SOURCE_ID)
            for cat, v in values.items() if cat != "Total" and v > 0]


def transform() -> tuple[pd.DataFrame, dict]:
    prov_nuts3, prov_nuts2, nuts = geography()
    names = dict(zip(nuts["region_id"], nuts["name"]))
    title = titles()
    labels: dict[str, str] = {}
    rows: list[dict] = []

    nat, lab = cells(NATIONAL)
    labels.update(lab)
    rows += rows_of("ES", "NUTS0", nat)

    prov_total: dict[str, float] = {}
    for i, table in enumerate(PROVINCES):
        code = f"{i + 1:02d}"
        values, lab = cells(table)
        labels.update(lab)
        prov_total[code] = values["Total"]
        rid = prov_nuts3.get(code)
        if rid is None:
            continue  # island provinces: several NUTS 3 units
        place = title.get(table, "")
        first = fold(re.split(r"[ ,/]", place)[0]) if place else ""
        if place and first not in fold(names.get(rid, "")):
            raise ValueError(f"table {table} ({place}) does not match NUTS 3 {rid} ({names.get(rid)})")
        rows += rows_of(rid, "NUTS3", values)
    if abs(sum(prov_total.values()) - nat["Total"]) > TOLERANCE * len(prov_total):
        raise ValueError(f"provinces {sum(prov_total.values())} != Spain {nat['Total']}")

    nuts2_pop: dict[str, float] = {}
    for code, pop in prov_total.items():
        nuts2_pop[prov_nuts2[code]] = nuts2_pop.get(prov_nuts2[code], 0.0) + pop
    used = set()
    for table in COMMUNITIES:
        values, lab = cells(table)
        labels.update(lab)
        hit = [n for n, p in nuts2_pop.items() if abs(p - values["Total"]) <= TOLERANCE * 10]
        if len(hit) != 1 or hit[0] in used:
            raise ValueError(f"table {table} ({title.get(table)}, {values['Total']}) matches NUTS 2 {hit}")
        used.add(hit[0])
        rows += rows_of(hit[0], "NUTS2", values)

    covered = {(r["level"], r["region_id"]) for r in rows}
    for lv in ("NUTS0", "NUTS2", "NUTS3"):
        rows += [dict(region_id=rid, level=lv, boundary_version=BOUNDARY, year=YEAR, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in nuts.loc[nuts["level"] == lv, "region_id"] if (lv, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), {VARIABLE: dict(sorted(labels.items()))}


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    data = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(f"{OUT.name}: {len(df)} rows, {data['region_id'].nunique()} regions with data "
          f"({data.groupby('level')['region_id'].nunique().to_dict()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
