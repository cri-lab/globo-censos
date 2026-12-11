"""Switzerland, Federal Population Census 2000 (FSO; download_bfs_switzerland_vz2000_timeline.py) -> common format,
for the timeline (QUESTIONS.md Q84).

Reads   data/raw/switzerland/bfs_vz2000_timeline/{religion,language,birthplace}.partNN.json and mutations.csv
Writes  data/processed/switzerland_bfs_vz2000_timeline.parquet and the .labels_en.json sidecar

Resident population at economic residence on 5 December 2000 (the census 2000 results):
  religion        (layer religion)  table px-x-4003000000_122, 18 published religions
  main_language   (layer language)  table px-x-4003000000_123, citizenship total, 36 published main languages
  citizenship     (layer culture)   table px-x-4003000000_123, main-language total, Swiss / foreign (the census
                                    tables by commune publish citizenship only as these two categories)
  country_of_birth (layer culture)  table px-x-4003000000_181, citizenship and sex totals, place of birth as the
                                    census publishes it (QUESTIONS.md Q125): born in the commune of residence, in
                                    another commune of the canton, in another canton, in Switzerland without further
                                    detail, abroad, not stated. The four Swiss categories are kept apart as published
                                    (the later STATPOP figures have "In Switzerland" / "Abroad"); the census
                                    tables give no country of birth and no country of citizenship.
Categories as published (German; the FSO publishes these tables in German and French only); English labels in the
sidecar, worded as the FSO's own English for the newer structural survey where the category is the same.
In every region the published items must add up exactly to the published total; share = value / total; zeros are not
written.

Geography (the census uses the communes of 5 December 2000; the FSO mutation list from 6 December 2000 to
31 December 2023 brings them to GISCO LAU 2024, the commune state before 1 January 2024):
  LAU    a LAU 2024 commune keeps its 2000 figures only if its territory is unchanged: its FSO number is in the
         census table and no mutation since moved territory into or out of it (renaming and a new district are
         not territorial changes). Merged communes, communes that took over or gave away territory: 'no data'
         (figures of whole communes are never split, nor summed into a merged commune).
  NUTS3  the published canton row. A canton whose territory changed (a 2000 commune ended up, wholly or in part, in
         a commune of another canton in LAU 2024) keeps its published row on today's NUTS 3 region only when the
         communes that moved hold less than 1 % of the people of every canton involved (user decision 2026-12-10,
         hybrid rule); the territory note is config/territory_notes/ch.yaml. Measured with the census's own
         population: the commune rows' total (religion table, "Religionen - Total") over the canton row's total.
         Only Clavaleyres (moved from Bern to Fribourg on 1 January 2022, inside Murten/Morat) qualifies; a bigger
         move would leave the cantons 'no data' (the script stops then so that a historic unit is made instead).
  NUTS2  sum of the published canton rows of its cantons (whole cantons, checked to keep their territory inside the
         same NUTS 2 region; checked to add up to Switzerland with the other regions).
  NUTS0  the published Switzerland row (checked against the cantons).
The canton -> NUTS 3 key comes from the unchanged communes of each canton, or for Glarus (all its communes merged
in 2011) from the communes they became (checked: one region per canton).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "switzerland/bfs_vz2000_timeline"
RAW = schema.RAW_DIR / "switzerland" / "bfs_vz2000_timeline"
OUT = schema.PROCESSED_DIR / "switzerland_bfs_vz2000_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "switzerland_bfs_vz2000_timeline.labels_en.json"
YEAR = 2000
REGION_DIM = "Kanton (-) / Bezirk (>>) / Gemeinde (......)"
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}
# variable -> (layer, table, item dimension, its total, {other dimension: value kept})
VARIABLES = {
    "religion": ("religion", "religion", "Religion", "Religionen - Total", {}),
    "main_language": ("language", "language", "Hauptsprache", "Hauptsprachen - Total",
                      {"Staatsangehörigkeit (Kategorie)": "Staatsangehörigkeit - Total"}),
    "citizenship": ("culture", "language", "Staatsangehörigkeit (Kategorie)", "Staatsangehörigkeit - Total",
                    {"Hauptsprache": "Hauptsprachen - Total"}),
    "country_of_birth": ("culture", "birthplace", "Geburtsort", "Geburtsorte - Total",
                         {"Staatsangehörigkeit (Kategorie)": "Staatsangehörigkeit - Total"}),
}
# non-region dimensions of each table with more than one value, in table order
TABLE_DIMS = {"religion": ["Religion"], "language": ["Staatsangehörigkeit (Kategorie)", "Hauptsprache"],
              "birthplace": ["Staatsangehörigkeit (Kategorie)", "Geburtsort"]}
SMALL_CHANGE = 0.01     # hybrid rule (2026-12-10): moved communes below 1 % of the people -> territory note
TERRITORIAL_STEPS = {"21", "26", "29"}   # FSO steps: 21 created, 26 territory changed, 29 abolished
LABELS_EN = {
    "religion": {
        "Evangelisch-reformierte Kirche": "Swiss Reformed Church (Protestant)",
        "Evangelisch-methodistische Kirche": "Evangelical Methodist Church",
        "Neupietistisch-evangelikale Gemeinden": "Neo-Pietist and Evangelical congregations",
        "Pfingstgemeinden": "Pentecostal congregations",
        "Neuapostolische Kirchen": "New Apostolic churches",
        "Zeugen Jehovas": "Jehovah's Witnesses",
        "Übrige protestantische Kirchen und Gemeinschaften": "Other Protestant churches and communities",
        "Römisch-katholische Kirche": "Roman Catholic Church",
        "Christkatholische Kirche": "Christian Catholic Church (Old Catholic)",
        "Christlich-orthodoxe Kirchen": "Christian Orthodox churches",
        "Andere christliche Gemeinschaften": "Other Christian communities",
        "Jüdische Glaubensgemeinschaft": "Jewish community",
        "Islamische Gemeinschaften": "Islamic communities",
        "Buddhistische Vereinigungen": "Buddhist associations",
        "Hinduistische Vereinigungen": "Hindu associations",
        "Übrige Kirchen und Religionsgemeinschaften": "Other churches and religious communities",
        "Keine Zugehörigkeit": "No religious affiliation",
        "Ohne Angabe": "Not stated",
    },
    "main_language": {
        "Deutsch": "German", "Französisch": "French", "Italienisch": "Italian", "Rätoromanisch": "Romansh",
        "Englisch": "English", "Niederländisch": "Dutch", "Spanisch": "Spanish", "Portugiesisch": "Portuguese",
        "Übrige westeuropäische Sprachen": "Other Western European languages", "Dänisch": "Danish",
        "Norwegisch": "Norwegian", "Schwedisch": "Swedish", "Finnisch": "Finnish",
        "Übrige nordeuropäische Sprachen": "Other Northern European languages",
        "Serbisch und Kroatisch": "Serbian and Croatian", "Russisch": "Russian", "Polnisch": "Polish",
        "Tschechisch": "Czech", "Slowakisch": "Slovak", "Mazedonisch": "Macedonian", "Slowenisch": "Slovenian",
        "Bulgarisch": "Bulgarian", "Uebrige slawische Sprachen": "Other Slavic languages", "Albanisch": "Albanian",
        "Türkisch": "Turkish", "Übrige osteuropäische Sprachen": "Other Eastern European languages",
        "Ungarisch": "Hungarian", "Rumänisch": "Romanian", "Griechisch": "Greek",
        "Andere europäische Sprachen": "Other European languages", "Afrikanische Sprachen": "African languages",
        "Arabisch": "Arabic", "Westasiatische Sprachen": "West Asian languages",
        "Indoarische und drawidische Sprachen": "Indo-Aryan and Dravidian languages",
        "Ostasiatische Sprachen": "East Asian languages", "Übrige Sprachangaben": "Other languages",
    },
    "citizenship": {"Schweizer": "Swiss", "Ausländer": "Foreign"},
    "country_of_birth": {
        "Gleiche Gemeinde, gleicher Kanton": "In Switzerland: commune of residence",
        "Andere Gemeinde, gleicher Kanton": "In Switzerland: another commune of the same canton",
        "Andere Gemeinde, anderer Kanton": "In Switzerland: another canton",
        "In der Schweiz, ohne weitere Angabe": "In Switzerland, not further specified",
        "Im Ausland": "Abroad",
        "Ohne Angabe": "Not stated",
    },
}


def read(name: str) -> dict[str, dict[tuple[str, ...], float]]:
    """{region label: {(label of each non-region dimension, in table order): value}} from all parts."""
    out: dict[str, dict] = {}
    parts = sorted(RAW.glob(f"{name}.part*.json"))
    if not parts:
        raise FileNotFoundError(f"{RAW}/{name}.part*.json")
    for p in parts:
        d = json.loads(p.read_text(encoding="utf-8"))
        ids, size = d["id"], d["size"]
        cats = [d["dimension"][k]["category"] for k in ids]
        codes = [sorted(c["index"], key=c["index"].get) if isinstance(c["index"], dict) else c["index"] for c in cats]
        labels = [[c["label"][x] for x in cs] for c, cs in zip(cats, codes)]
        ri = ids.index(REGION_DIM)
        others = [i for i in range(len(ids)) if i != ri and size[i] > 1]
        vals = d["value"]
        idx = [0] * len(ids)
        for flat in range(len(vals)):
            rem = flat
            for i in range(len(ids) - 1, -1, -1):
                idx[i] = rem % size[i]
                rem //= size[i]
            if vals[flat] is None:
                raise ValueError(f"{p.name}: empty cell {[labels[i][idx[i]] for i in range(len(ids))]}")
            key = tuple(labels[i][idx[i]] for i in others)
            out.setdefault(labels[ri][idx[ri]], {})[key] = float(vals[flat])
    return out


def destinations(numbers: set[str]) -> tuple[dict[str, set[str]], set[str]]:
    """({2000 commune: FSO numbers of the communes before 1 January 2024 that hold any of its territory},
    FSO numbers of every commune touched by a territorial mutation)."""
    m = pd.read_csv(RAW / "mutations.csv", dtype=str)
    m["date"] = pd.to_datetime(m["MutationDate"], format="%d.%m.%Y")
    m = m.sort_values(["date", "MutationNumber"], kind="stable")
    dest = {n: {n} for n in numbers}
    touched: set[str] = set()
    for _, mut in m.groupby(["date", "MutationNumber"], sort=False):
        if not (set(mut["InitialStep"]) | set(mut["TerminalStep"])) & TERRITORIAL_STEPS:
            continue          # renaming or new district only
        touched |= set(mut["InitialCode"]) | set(mut["TerminalCode"])
        moves = list(zip(mut["InitialCode"], mut["TerminalCode"]))
        abolished = set(mut["InitialCode"]) - set(mut["TerminalCode"])   # abolished or renumbered
        for d in dest.values():
            d |= {t for i, t in moves if i in d}
        for d in dest.values():
            d -= abolished
    return dest, touched


def parse_regions(data: dict) -> tuple[str, dict[str, str], dict[str, str], dict[str, str]]:
    """(Switzerland label, {canton label: canton label}, {commune label: FSO number}, {commune label: canton label})."""
    swiss, cantons, communes, canton_of = None, {}, {}, {}
    current = None
    for label in data:
        if label == "Schweiz":
            swiss = label
        elif label.startswith("- "):
            current = label
            cantons[label] = label
        elif label.startswith(">>"):
            continue
        else:
            mt = re.match(r"^\.{6}(\d{4}) (.+)$", label)
            if not mt:
                raise ValueError(f"unexpected region label {label!r}")
            communes[label] = str(int(mt.group(1)))
            canton_of[label] = current
    if swiss is None or len(cantons) != 26:
        raise ValueError(f"regions: Switzerland {swiss!r}, {len(cantons)} cantons")
    return swiss, cantons, communes, canton_of


def transform() -> tuple[pd.DataFrame, dict]:
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.regions.csv", dtype=str, keep_default_na=False)
    reg = pd.concat([nuts, lau])
    lau_n3 = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str).set_index("lau_id")["nuts3"]
    n3_n2 = {r: r[:4] for r in nuts.loc[(nuts["level"] == "NUTS3") & nuts["region_id"].str.startswith("CH"),
                                         "region_id"]}
    ch_lau = {rid[5:].lstrip("0"): rid for rid in lau.loc[lau["region_id"].str.startswith("CH_CH"), "region_id"]}

    tables = {name: read(name) for name in {v[1] for v in VARIABLES.values()}}
    swiss, cantons, communes, canton_of = parse_regions(tables["religion"])
    if any(parse_regions(tables[name])[2] != communes for name in tables):
        raise ValueError("the tables list different communes")
    numbers = set(communes.values())
    dest, touched = destinations(numbers)
    lost = sorted(set().union(*dest.values()) - set(ch_lau))
    if lost:
        raise ValueError(f"mutations end in communes not in LAU 2024: {lost[:10]}")
    unchanged = {n for n in numbers if n not in touched and n in ch_lau}
    # canton -> NUTS 3 from its unchanged communes; a canton is changed if any of its territory left its NUTS 3
    canton_n3: dict[str, set[str]] = {}
    fallback: dict[str, set[str]] = {}
    for label, n in communes.items():
        if n in unchanged:
            canton_n3.setdefault(canton_of[label], set()).add(lau_n3[ch_lau[n]])
    for label, n in communes.items():     # Glarus: all its communes merged in 2011, take where they ended up
        if canton_of[label] not in canton_n3 or canton_of[label] in fallback:
            fallback.setdefault(canton_of[label], set()).update(lau_n3[ch_lau[d]] for d in dest[n])
    canton_n3.update(fallback)
    if any(len(s) != 1 for s in canton_n3.values()) or len(canton_n3) != 26:
        raise ValueError(f"cantons are not single NUTS 3 regions: {canton_n3}")
    canton_n3 = {k: next(iter(s)) for k, s in canton_n3.items()}
    changed_n3 = set()
    moved: dict[str, float] = {}            # NUTS 3 region -> people of the 2000 communes that moved in or out
    pop = tables["religion"]
    pop_total = {label: sum(v for k, v in pop[label].items() if k == ("Religionen - Total",)) for label in pop}
    n3_canton = {v: k for k, v in canton_n3.items()}
    for label, n in communes.items():
        ends = {lau_n3[ch_lau[d]] for d in dest[n]}
        if ends != {canton_n3[canton_of[label]]}:
            changed_n3 |= ends | {canton_n3[canton_of[label]]}
            for r in ends | {canton_n3[canton_of[label]]}:
                moved[r] = moved.get(r, 0.0) + pop_total[label]
            if {n3_n2[e] for e in ends} != {n3_n2[canton_n3[canton_of[label]]]}:
                raise ValueError(f"commune {label!r} moved to another NUTS 2 region")
    print("cantons with changed territory:", sorted(changed_n3))
    for r in sorted(changed_n3):
        share = moved[r] / pop_total[n3_canton[r]]
        print(f"  {r}: moved communes hold {moved[r]:.0f} people = {share:.4%} of the canton")
        if share >= SMALL_CHANGE:
            raise ValueError(f"{r}: territorial change not small ({share:.2%}); needs a historic unit")
    changed_n3 = set()                       # all small: the canton rows go on today's regions (territory note)

    rows, labels = [], {}
    for variable, (layer, table, dim, total, fixed) in VARIABLES.items():
        data = tables[table]
        some = next(iter(data.values()))
        dims = len(next(iter(some)))
        # position of the item dimension in the key: the table's non-region dimensions in order
        meta_order = TABLE_DIMS[table]
        pos = meta_order.index(dim)
        if dims != len(meta_order):
            raise ValueError(f"{table}: {dims} dimensions")

        def series(label: str) -> pd.Series:
            s = {k[pos]: v for k, v in data[label].items()
                 if all(k[meta_order.index(od)] == ov for od, ov in fixed.items())}
            return pd.Series(s)

        frame = pd.DataFrame({label: series(label) for label in data}).T
        items = [c for c in frame.columns if c != total]
        if (frame[items].sum(axis=1) != frame[total]).any():
            raise ValueError(f"{variable}: items do not add up to the total")
        comm = frame.loc[list(communes)]
        cant = frame.loc[list(cantons)]
        by_canton = comm[items].groupby([canton_of[c] for c in comm.index]).sum()
        if (by_canton.sort_index() != cant[items].sort_index()).any().any() or (cant[items].sum() != frame.loc[swiss, items]).any():
            raise ValueError(f"{variable}: communes / cantons do not add up")
        units = []
        for label, n in communes.items():
            if n in unchanged:
                units.append((ch_lau[n], "LAU", "LAU2024", frame.loc[label, items]))
        for label in cantons:
            if canton_n3[label] not in changed_n3:
                units.append((canton_n3[label], "NUTS3", "NUTS2024", frame.loc[label, items]))
        n2 = cant[items].groupby([n3_n2[canton_n3[c]] for c in cant.index]).sum()
        units += [(rid, "NUTS2", "NUTS2024", s) for rid, s in n2.iterrows()]
        units.append(("CH", "NUTS0", "NUTS2024", frame.loc[swiss, items]))
        for rid, level, bv, s in units:
            s = s[s > 0]
            tot = s.sum()
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                          category=c, value=v, share=v / tot, source_id=SOURCE_ID) for c, v in s.items()]
        missing = [c for c in items if c not in LABELS_EN[variable]]
        if missing:
            raise ValueError(f"{variable}: no English label for {missing}")
        labels[variable] = {c: LABELS_EN[variable][c] for c in items}
        print(variable, len(items), "categories; Switzerland", int(frame.loc[swiss, total]),
              "; communes with data", sum(1 for u in units if u[1] == "LAU"))
    have = {(r["variable"], r["region_id"]) for r in rows}
    gaps = [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                 category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
            for variable, (layer, *_) in VARIABLES.items()
            for bv, lvl, rid in zip(reg["boundary_version"], reg["level"], reg["region_id"])
            if (bv, lvl) in GAP_LEVELS and (variable, rid) not in have]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS)), labels


def have_raw() -> bool:
    return (RAW / "mutations.csv").is_file() and all(any(RAW.glob(f"{t}.part*.json")) for t in TABLE_DIMS)


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
