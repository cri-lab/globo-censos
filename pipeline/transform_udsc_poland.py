"""Poland, UdSC stock of valid residence documents by citizenship and issuing voivode office -> common format.

Reads   data/raw/polska/udsc_statuses/*.json   (download_udsc_poland.py)
Writes  data/processed/polska_udsc_statuses.csv and the .labels_en.json sidecar

QUESTIONS.md Q67 (answered 2026-11-26): shown as a VARIANT of the nationality mode, with a clear label, never as the
main variable (the 2021 census stays main). Variable "residence_permit_citizenship_country": persons holding a valid
residence document (temporary residence, permanent residence, EU long-term resident, subsidiary protection, refugee
status), by citizenship. Foreign residents only and not all of them: temporary protection and the registrations of
EU citizens and their family members are not in this stock. Nationals are never derived from another source.

Reference date: the download day (live stock; SOURCE.md). Categories: the Polish country names of the UdSC dictionary
(rule 3); English names from the same dictionary.

Levels:
  NUTS0  Poland: every issuing authority, the Head of the Office (second instance) included.
  NUTS2  the voivodeships whose voivode office issued the documents, matched to NUTS 2 2024 by name. Mazowieckie is
         split into two NUTS 2 regions (PL91, PL92), which get 'no data' (a figure is never split); the voivodeship
         goes on the historic unit PL-HIST-14 (PLHIST, their union: pipeline/build_historic_units.py, 2026-12-10).
Every other region of the NUTS 2024 catalogue gets an explicit 'no data' row.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "polska/udsc_statuses"
RAW = schema.RAW_DIR / "polska" / "udsc_statuses"
OUT = schema.PROCESSED_DIR / "polska_udsc_statuses.csv"
LABELS_OUT = schema.PROCESSED_DIR / "polska_udsc_statuses.labels_en.json"
LAYER, VARIABLE = "culture", "residence_permit_citizenship_country"
# = the date in sourcekind.polska/udsc_statuses (web/src/i18n/en.json); update both after a new download
EXPECTED_DATE = "2026-11-26"
# Countries without an English name in the UdSC dictionary (obvious exonyms).
EN_MISSING = {"Hongkong": "Hong Kong", "Makau": "Macao",
              "Georgia Południowa I Sandwich Południowy": "South Georgia and the South Sandwich Islands"}


MAZOWIECKIE, HIST_VERSION = "PL-HIST-14", "PLHIST"   # the whole voivodeship (config/historic_units/pl.yaml)


def english(name: str, en) -> str:
    """English name of the dictionary, trimmed and with its capitalised function words in lower case."""
    if not isinstance(en, str) or not en.strip():
        return EN_MISSING[name]
    return re.sub(r"(?<=\s)(And|Of|The|Under|Including)\b", lambda m: m.group(1).lower(), en.strip()).replace("D'ivoire", "d'Ivoire")


def load(name: str) -> pd.DataFrame:
    return pd.DataFrame(json.loads((RAW / name).read_text(encoding="utf-8")))


def transform() -> tuple[pd.DataFrame, dict]:
    m = re.search(r"Download date / reference date\*\*: (\d{4}-\d\d-\d\d)", (RAW / "SOURCE.md").read_text(encoding="utf-8"))
    if not m or m.group(1) != EXPECTED_DATE:
        raise ValueError(f"download date {m and m.group(1)}: update EXPECTED_DATE and sourcekind.{SOURCE_ID}")
    year = int(EXPECTED_DATE[:4])
    stock = load("statuses_by_institution_country.json")
    country = load("country.json").set_index("id")
    if not set(stock["country"]) <= set(country.index):
        raise ValueError("countries missing from the dictionary")
    names = country.loc[stock["country"], "name"]
    if names.groupby(names.values).apply(lambda s: s.index.nunique()).max() > 1:
        raise ValueError("two country ids share a Polish name")
    stock = stock.assign(category=names.values)
    status_total = load("statuses_by_status.json")["total"].sum()
    if stock["total"].sum() != status_total:
        raise ValueError("institution x country stock does not add up to the status totals")

    inst = load("institution_voivodes.json")
    inst = inst[inst["id"].isin(stock["institution"])].set_index("id")["region"]
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    n2 = cat[(cat["level"] == "NUTS2") & cat["region_id"].str.startswith("PL")].set_index("name")["region_id"]
    if len(inst) != 16 or not (set(inst) - {"Mazowieckie"}) <= set(n2.index):
        raise ValueError(f"voivodeships not matched to NUTS 2: {set(inst) - set(n2.index)}")

    series = {"NUTS0": {"PL": stock.groupby("category")["total"].sum()}, "NUTS2": {}}
    for iid, region in inst.items():
        rid = n2[region] if region in n2.index else MAZOWIECKIE
        series["NUTS2"][rid] = stock[stock["institution"] == iid].groupby("category")["total"].sum()
    rows = []
    for level, by_region in series.items():
        for rid, s in by_region.items():
            s = s[s > 0].astype(float)
            bv = HIST_VERSION if rid == MAZOWIECKIE else "NUTS2024"
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                          variable=VARIABLE, category=c, value=v, share=v / s.sum(), source_id=SOURCE_ID)
                     for c, v in s.items()]
        rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=LAYER, variable=VARIABLE,
                      category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                 for rid in cat.loc[cat["level"] == level, "region_id"] if rid not in by_region]
    used = country.loc[sorted(set(stock["country"]))]
    labels = {VARIABLE: {n: english(n, e) for n, e in zip(used["name"], used["nameEN"])}}
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; regions by level", d.drop_duplicates(["level", "region_id"]).groupby("level").size().to_dict(),
          "; categories", d["category"].nunique())
    return 0


if __name__ == "__main__":
    sys.exit(main())
