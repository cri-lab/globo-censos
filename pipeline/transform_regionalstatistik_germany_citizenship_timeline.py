r"""Germany, population by citizenship (German / foreign) on 31 Dec 2000, from the Regionaldatenbank Deutschland
(table 12411-03-02-4), for the year-2000 step of the timeline (QUESTIONS.md Q125, Q141) -> common format.

Reads   data/raw/deutschland/regionalstatistik_citizenship_timeline/12411-03-02-4_2000-12-31.csv
        (download_regionalstatistik_germany_citizenship_timeline.py; checked against its SHA-256)
Writes  data/processed/deutschland_regionalstatistik_citizenship_timeline.csv and the .labels_en.json sidecar

Variable `citizenship` (layer culture): the whole resident population of the official population update
(Fortschreibung des Bevölkerungsstandes) on 31 Dec 2000, stored as year 2000 like the other German registers.
Categories as published (attribute labels of the variable "Nationalität"): "deutsch" and "ausländisch"; they add up
exactly to the published total ("Insgesamt") of every area (checked).

Geography (each figure where the database publishes it; nothing spread or summed):
  NUTS0  Deutschland -> DE.
  NUTS2  the Regierungsbezirke / statistical regions / Länder whose 3-digit code is the common prefix of every Kreis
         of one NUTS 2 2024 unit (LAU 2024 -> NUTS 2024): e.g. 091 Oberbayern = DE21, 146 Dresden = DED2, 120
         Brandenburg = DE40. The former Regierungsbezirke of Saxony (141-143) are not today's NUTS 2 units and are
         not used; the statistical regions 145-147 are.
  NUTS3  the database lists the Kreise of 31 Dec 2000 and, for Brandenburg, Saxony, Saxony-Anhalt and the Region
         Hannover, today's Kreise recomputed for 2000 (RECOMPUTED; for each Land whose Kreise are all present they
         add up to the Land, checked):
           - recomputed Kreise: on today's NUTS 3 region (5-digit AGS of LAU 2024, 1:1 with NUTS 3 2024). Saxony's
             are on the territory of its 2008 reform: where the figure differs by more than 10 people from the
             people of today's territory on 31 Dec 2000 (data/boundaries/sources/de_hist_today.csv, from the
             Gemeindeverzeichnis 2000 and the Destatis territorial change files) a territory note gives the
             difference (config/territory_notes/de_regionalstatistik.yaml; smaller differences also occur for unchanged Kreise between the database and the
             Gemeindeverzeichnis, e.g. Stuttgart 1 person);
           - every other Kreis is a Kreis of 31 Dec 2000 (its total is checked against the Gemeindeverzeichnis of
             31 Dec 2000, up to 5 people): it goes where pipeline/build_germany_historic_units.py places the Kreise
             of 2000 (data/boundaries/sources/de_hist_kreise.csv, user decision 2026-12-10, hybrid rule): today's
             NUTS 3 region when it holds the same people, or all but less than 1 % of them (territory note,
             config/territory_notes/de.yaml), else a historic unit of version DEHIST (the Kreise of
             Mecklenburg-Vorpommern before 2011, Göttingen and Osterode am Harz, the city and the Kreis of Aachen,
             Eisenach and the Wartburgkreis, the Thuringian Kreise changed by the 2019-2024 municipality mergers,
             Cochem-Zell / Rhein-Hunsrück-Kreis). The old city of Aachen has the database code 05334002 (AGS of
             2000: 05313).
Every other region of the NUTS 2024 and DEHIST catalogues at the levels used gets an explicit 'no data' row.

Usage:  .venv\Scripts\python.exe pipeline/transform_regionalstatistik_germany_citizenship_timeline.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "deutschland/regionalstatistik_citizenship_timeline"
RAW = schema.RAW_DIR / "deutschland" / "regionalstatistik_citizenship_timeline" / "12411-03-02-4_2000-12-31.csv"
RAW_SHA256 = "32eb9e88215f83ccbd86921d379b132306ff8e4438d1be6e6fd6cd1b1cd12f5a"
OUT = schema.PROCESSED_DIR / "deutschland_regionalstatistik_citizenship_timeline.csv"
LABELS_OUT = schema.PROCESSED_DIR / "deutschland_regionalstatistik_citizenship_timeline.labels_en.json"
YEAR = 2000
NUTS = "NUTS2024"
CATEGORIES = {"german": "deutsch", "foreign": "ausländisch"}
EN_LABELS = {"deutsch": "German citizenship", "ausländisch": "Foreign citizenship"}
HIST_VERSION = "DEHIST"
HIST_KREISE = schema.BOUNDARIES_DIR / "sources" / "de_hist_kreise.csv"   # build_germany_historic_units.py
HIST_TODAY = schema.BOUNDARIES_DIR / "sources" / "de_hist_today.csv"
NOTES = Path(__file__).resolve().parent.parent / "config" / "territory_notes" / "de_regionalstatistik.yaml"
RECOMPUTED_NOTES: list[tuple[str, int, int]] = []    # (NUTS 3, published - today's territory, today's territory)
# Kreise published on today's territory, recomputed for 2000 (= EXCLUDE[2000] of build_germany_historic_units.py)
# (their Kreise of 2000 in the table are not used)
RECOMPUTED = ("12", "14", "15", "03201", "03253", "03241")
DB_CODES = {"05334002": "05313"}      # database code of a Kreis of 2000 -> its AGS of 2000
GV_TOLERANCE = 5                       # database vs Gemeindeverzeichnis for the same territory (people)
NOTE_MIN = 10


def have_raw() -> bool:
    return RAW.is_file()


def read_raw() -> pd.DataFrame:
    if hashlib.sha256(RAW.read_bytes()).hexdigest() != RAW_SHA256:
        raise ValueError(f"{RAW.name}: SHA-256 differs from the retrieved file (see SOURCE.md)")
    raw = pd.read_csv(RAW, sep=";", dtype={"code": str})
    if (raw["german"] + raw["foreign"] != raw["total"]).any():
        raise ValueError("German + foreign differ from the total")
    return raw


def kreis_nuts3() -> dict[str, str]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("DE_")]
    out = dict(zip(lau["lau_id"].str[3:8], lau["nuts3"]))
    if len(set(out.values())) != len(out):
        raise ValueError("Kreise and NUTS 3 units are not 1:1")
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    RECOMPUTED_NOTES.clear()
    raw = read_raw()
    k3 = kreis_nuts3()
    kreise = raw[raw["level"] == "KREISE"].set_index("code")
    regbez = raw[raw["level"] == "REGBEZ"].set_index("code")
    laender = raw[raw["level"] == "DLAND"].set_index("code")
    units: list[tuple[str, str, pd.Series]] = [("NUTS0", "DE", raw[raw["level"] == "DINSG"].iloc[0])]
    # NUTS 2: one Regierungsbezirk / region code = the common 3-digit prefix of all the Kreise of the NUTS 2 unit
    n2_prefixes: dict[str, set[str]] = {}
    for kreis, n3 in k3.items():
        n2_prefixes.setdefault(n3[:4], set()).add(kreis[:3])
    for n2, prefixes in sorted(n2_prefixes.items()):
        if len(prefixes) == 1 and (p := next(iter(prefixes))) in regbez.index:
            units.append(("NUTS2", n2, regbez.loc[p]))
    for land, row in laender.iterrows():
        mine = [k for k in k3 if k[:2] == land]
        if land in ("12", "14", "15") and kreise.loc[mine, "total"].sum() != row["total"]:
            raise ValueError(f"Land {land}: today's Kreise add up to {kreise.loc[mine, 'total'].sum()}, "
                             f"Land {row['total']}")
    # NUTS 3: recomputed Kreise on today's regions, Kreise of 2000 where build_germany_historic_units.py puts them
    hist = pd.read_csv(HIST_KREISE, dtype={"kreis": str})
    hist = hist[hist["year"] == YEAR].set_index("kreis")
    today = pd.read_csv(HIST_TODAY, dtype={"kreis": str})
    today = today[today["year"] == YEAR].set_index("kreis")["people"]
    gv2000 = hist["people"]
    placed: dict[str, str] = {}
    hist_units = []
    for code, r in kreise.iterrows():
        if code.startswith(RECOMPUTED):
            if code not in k3:
                continue        # a Kreis of 2000 of these Länder / of Hannover (replaced by the recomputed ones)
            units.append(("NUTS3", k3[code], r))
            placed[k3[code]] = code
            diff = int(r["total"] - today[code])
            if abs(diff) > NOTE_MIN:
                RECOMPUTED_NOTES.append((k3[code], diff, int(today[code])))
            continue
        ags = DB_CODES.get(code, code)
        if ags not in hist.index:
            raise ValueError(f"{code} {r['name']}: not a Kreis of 31 Dec 2000")
        if abs(r["total"] - gv2000[ags]) > GV_TOLERANCE:
            raise ValueError(f"{code} {r['name']}: {r['total']} people, Gemeindeverzeichnis 2000 {gv2000[ags]}")
        h = hist.loc[ags]
        if h["kind"] == "hist":
            hist_units.append(("NUTS3", h["region_id"], r))
        else:
            if h["region_id"] in placed:
                raise ValueError(f"two Kreise on {h['region_id']}")
            placed[h["region_id"]] = code
            units.append(("NUTS3", h["region_id"], r))
    rows = []
    for level, rid, r in units + hist_units:
        for col, cat in CATEGORIES.items():
            rows.append(dict(region_id=rid, level=level, boundary_version=HIST_VERSION if rid.startswith("DE-HIST")
                             else NUTS, year=YEAR, layer="culture",
                             variable="citizenship", category=cat, value=float(r[col]), share=r[col] / r["total"],
                             source_id=SOURCE_ID))
    have = {(r["level"], r["region_id"]) for r in rows}
    for bv, levels in ((NUTS, ("NUTS0", "NUTS2", "NUTS3")), (HIST_VERSION, ("NUTS3",))):
        cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{bv}.regions.csv", dtype=str, keep_default_na=False)
        for level in levels:
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer="culture",
                          variable="citizenship", category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in cat.loc[cat["level"] == level, "region_id"] if (level, rid) not in have]
    df = schema.coerce(pd.DataFrame(rows)[schema.COLUMNS])
    return df, {"citizenship": dict(EN_LABELS)}


def write_notes() -> None:
    """Territory notes of the recomputed Kreise whose figure is not on exactly today's territory."""
    notes = [dict(source=SOURCE_ID, regions=[rid], **{"from": YEAR, "to": YEAR},
                  change=f"figure recomputed by the database for an earlier territory of the Kreis, with "
                         f"{abs(d):,} {'more' if d > 0 else 'fewer'} inhabitants than today's territory had then "
                         f"({100 * abs(d) / t:.2f} %)")
             for rid, d, t in sorted(RECOMPUTED_NOTES)]
    if not notes:                      # none in the 2026-12-06 file
        NOTES.unlink(missing_ok=True)
        return
    NOTES.write_text("# Territory notes of the Regionaldatenbank figures of 31 Dec 2000 (written by\n"
                     "# pipeline/transform_regionalstatistik_germany_citizenship_timeline.py).\n"
                     + yaml.safe_dump(notes, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")


def main() -> int:
    df, labels = transform()
    write_notes()
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows; with figures", d.groupby("level")["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
