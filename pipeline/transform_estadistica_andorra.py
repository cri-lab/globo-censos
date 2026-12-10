"""Andorra population by parish: nationality and place of birth (Departament d'Estadística) -> common format.

Files: see data/raw/andorra/estadistica_poblacio/SOURCE.md (JSON-stat answers of the Departament's public API,
Catalan and English editions, every year).

Modes (rule 3: categories as published, gaps never estimated):
  - culture/citizenship_country division 1094 "Població per nacionalitat i parròquia": Andorrans, Espanyols, Francesos,
                               ... Altres nacionalitats (16 nationalities + the residual "other nationalities")
  - culture/country_of_birth   division 1137 "Població per parròquia i lloc de naixement": Andorra, Espanya, Portugal,
                               França, Altres
Each table is a complete partition of the parish population; there is no per-parish total in either table, so the
total is the sum of the published categories, and it must equal the parish population of division 798 "Població
per parròquia" for the same year (checked; also the sum over the parishes = the published Andorra total).
Shares are over that total. Year = the latest year present in all three tables. The variable names are shared
with the Eurostat census hub, so build_dev_geojson.py gives them the "__national" suffix (own modes).

Labels: `category` = the Catalan label as published (upper case, e.g. "ANDORRANS"); the English label of the same
series (same series code) goes to the sidecar .labels_en.json. Series labels have the form
"<TABLE>. <CATEGORY>. <PARISH>" (1094) or "<TABLE>. <PARISH>. <CATEGORY>" (1137); the parish is matched to the
ADPAR2007 catalog ignoring case and accents.

Andorra as one unit (ADADM2007, user request 2026-12-10): the sum of the seven parishes per category, checked
against the published Andorra total (division 798).

Writes data/processed/andorra_estadistica_register.csv and .labels_en.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
from transform_boundaries_andorra_parishes import BOUNDARY_VERSION, LEVEL, fold  # noqa: E402

RAW = schema.RAW_DIR / "andorra" / "estadistica_poblacio"
OUT = schema.PROCESSED_DIR / "andorra_estadistica_register.csv"
LABELS_OUT = schema.PROCESSED_DIR / "andorra_estadistica_register.labels_en.json"
SOURCE_ID = "andorra/estadistica_poblacio"
COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID = "ADADM2007", "NUTS0", "AD"  # Andorra as one unit
LAYER = "culture"
# division -> (variable, position of the parish in "<CATEGORY>. <PARISH>" (-1) or "<PARISH>. <CATEGORY>" (0))
TABLES = {1094: ("citizenship_country", -1), 1137: ("country_of_birth", 0)}
TOTALS = 798
SERIES, TIME = "SCODIEXTENDED", "TIME_PERIOD"


def load(div: int, lang: str) -> dict:
    return json.loads((RAW / f"division_{div}.{lang}.json").read_bytes().decode("utf-8-sig"))


def codes(ds: dict, dim: str) -> list[str]:
    idx = ds["dimension"][dim]["category"]["index"]
    return list(idx) if isinstance(idx, list) else sorted(idx, key=idx.get)


def series(ds: dict) -> list[tuple[str, list[str]]]:
    """[(series code, label parts after the table name)]."""
    prefix = ds["label"].strip() + "."
    out = []
    for code in codes(ds, SERIES):
        lab = " ".join(ds["dimension"][SERIES]["category"]["label"][code].split())
        if not lab.startswith(prefix):
            raise ValueError(f"{code}: label {lab!r} does not start with the table name")
        out.append((code, [p.strip() for p in lab[len(prefix):].split(". ")]))
    return out


def value(ds: dict, code: str, year: str) -> float | None:
    i = 0
    for dim, n in zip(ds["id"], ds["size"]):
        if dim == SERIES:
            pos = codes(ds, SERIES).index(code)
        elif dim == TIME:
            pos = codes(ds, TIME).index(year)
        elif n == 1:
            pos = 0
        else:
            raise ValueError(f"dimension {dim} has {n} values")
        i = i * n + pos
    v = ds["value"][i] if isinstance(ds["value"], list) else ds["value"].get(str(i))
    return None if v is None else float(v)


def sentence_case(s: str) -> str:
    """The English edition is all upper case ("OTHER NATIONALITIES"): shown in sentence case ("Other nationalities")."""
    return s[:1].upper() + s[1:].lower()


def parish_ids() -> dict:
    reg = pd.read_csv(schema.BOUNDARIES_DIR / f"{BOUNDARY_VERSION}.regions.csv", dtype=str)
    return {fold(n): rid for n, rid in zip(reg["name"], reg["region_id"])}


def transform() -> tuple[pd.DataFrame, dict, int]:
    pid = parish_ids()
    tot_ds = load(TOTALS, "ca")
    year = max(set.intersection(*(set(codes(load(d, "ca"), TIME)) for d in (*TABLES, TOTALS))), key=int)
    totals = {}
    for code, parts in series(tot_ds):
        totals[parts[0]] = value(tot_ds, code, year)
    country = totals.pop("TOTAL")
    totals = {pid[fold(p)]: v for p, v in totals.items()}
    if set(totals) != set(pid.values()) or sum(totals.values()) != country:
        raise ValueError("division 798: parishes do not add up to the Andorra total")
    rows, labels = [], {}
    for div, (variable, ppos) in TABLES.items():
        ca, en = load(div, "ca"), load(div, "en")
        en_parts = dict(series(en))
        cells: dict[str, dict[str, float]] = {}
        for code, parts in series(ca):
            if parts == ["TOTAL"]:
                continue
            if len(parts) != 2:
                raise ValueError(f"{div} {code}: unexpected label parts {parts}")
            parish, cat = (parts[1], parts[0]) if ppos == -1 else (parts[0], parts[1])
            v = value(ca, code, year)
            if v is None:
                raise ValueError(f"{div} {code}: no value for {year}")
            cells.setdefault(pid[fold(parish)], {})[cat] = v
            ep = en_parts[code]
            if len(ep) == 2:   # English labels with a missing ". " (e.g. "ENCAMP FRANCE") are skipped
                labels.setdefault(variable, {}).setdefault(cat, sentence_case(ep[0] if ppos == -1 else ep[1]))
        if set(cells) != set(totals):
            raise ValueError(f"{div}: parishes {sorted(cells)}")
        for rid, items in cells.items():
            total = sum(items.values())
            if total != totals[rid]:
                raise ValueError(f"{div} {rid}: categories add up to {total}, parish population {totals[rid]}")
            rows += [dict(region_id=rid, level=LEVEL, boundary_version=BOUNDARY_VERSION, year=int(year),
                          layer=LAYER, variable=variable, category=cat, value=v, share=v / total,
                          source_id=SOURCE_ID) for cat, v in items.items() if v > 0]
        # Andorra as one unit (ADADM2007, the Countries level; user request 2026-12-10). The tables publish no
        # national line by category, so it is the sum of the seven parishes, which must equal the published Andorra
        # total of division 798 (an exact partition of the register; nothing estimated or re-split).
        national: dict[str, float] = {}
        for items in cells.values():
            for cat, v in items.items():
                national[cat] = national.get(cat, 0) + v
        if sum(national.values()) != country:
            raise ValueError(f"{div}: parishes add up to {sum(national.values())}, Andorra total {country}")
        rows += [dict(region_id=COUNTRY_ID, level=COUNTRY_LEVEL, boundary_version=COUNTRY_VERSION, year=int(year),
                      layer=LAYER, variable=variable, category=cat, value=v, share=v / country,
                      source_id=SOURCE_ID) for cat, v in national.items() if v > 0]
        missing = {c for items in cells.values() for c in items} - set(labels.get(variable, {}))
        if missing:
            raise ValueError(f"{div}: no English label for {sorted(missing)}")
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels, int(year)


def main() -> int:
    if not (RAW / f"division_{TOTALS}.ca.json").is_file():
        print(f"Missing extracts in {RAW}; run pipeline/download_estadistica_andorra.py first")
        return 1
    df, labels, year = transform()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Andorra {year}: {df.groupby('variable')['category'].nunique().to_dict()}")
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} parishes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
