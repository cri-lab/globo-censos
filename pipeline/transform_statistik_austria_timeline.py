"""Austria, Statistik Austria population by detailed citizenship / country of birth and Bundesland, older years
(download_statistik_austria_timeline.py) -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/osterreich/statistik_austria_bevstand_timeline/Bev_{Staatb,Gebland}_Geschl_Bundesl_seit_2011.ods
        and eurostat_{migr_pop1ctz,migr_pop3ctb}_{de,en}.json
Writes  data/processed/osterreich_statistik_austria_timeline.parquet and the .labels_en.json sidecar

One sheet per year; the years of config/timeline.yaml that the workbooks publish (2011, 2016, 2021) are used, block
"Männer und Frauen" (both sexes), Austria (NUTS 0) and the nine Bundesländer (NUTS 2, unchanged since 1995). These
sheets are register-based counts on 31 October, not the population on 1 January of the newest year: 2011 and 2021 are
the register-based censuses (Registerzählung), 2016 the annual register-based statistics built the same way
(Abgestimmte Erwerbsstatistik); Statistik Austria applied record swapping to them for confidentiality.
A cell published as "." (no figure) is filled when it is the only gap of its row, as Austria minus the other eight
Bundesländer (a difference of published figures; 2021 country of birth, Liechtenstein in Salzburg: exactly 0, which
kept Salzburg grey before 2026-12-10). Any other gap makes its column unusable for that sheet: that region gets
'no data' for the variable and year, and the hierarchy is recovered from the other columns.

Categories: the sheets list groups of countries with detailed countries inside them, one label per row and no
indentation in the data. The hierarchy is recovered from the figures themselves: a row is a group when the rows that
follow it add up exactly to it in all ten columns (Austria and the nine Bundesländer); a group labelled "darunter"
(«of which») lists only some of its members, so its unlisted rest is the explicit residual
"<group> (sonstige)" = group - listed members (difference of published figures, never estimated). Every remaining row
is a published leaf, kept with its published name. The leaves (plus residuals) must be an exact partition of the
published total in every column, and the Bundesländer must add up to Austria for every category (checked).

English names: each published country name is matched to the German label of Eurostat's CITIZEN / C_BIRTH code list
and takes the English label of the same code (ALIASES names the code where Statistik Austria writes the country
differently); group headings are translated word for word (GROUPS_EN). A name with no match stops the transform.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "osterreich/statistik_austria_bevstand_timeline"
RAW = schema.RAW_DIR / "osterreich" / "statistik_austria_bevstand_timeline"
OUT = schema.PROCESSED_DIR / "osterreich_statistik_austria_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "osterreich_statistik_austria_timeline.labels_en.json"
LAYER = "culture"
FILES = {"citizenship_country": ("Bev_Staatb_Geschl_Bundesl_seit_2011.ods", "migr_pop1ctz"),
         "country_of_birth": ("Bev_Gebland_Geschl_Bundesl_seit_2011.ods", "migr_pop3ctb")}
BLOCK = "Männer und Frauen gesamt"
RESIDUAL = " (sonstige)"
RESIDUAL_EN = " (not listed separately)"
# Statistik Austria spelling -> Eurostat code, where the two German names differ.
ALIASES = {
    "Korea - Republik (Süd-)": "KR", "Korea, Republik (Süd-)": "KR", "Südkorea": "KR", "Kosovo": "XK",
    "Mazedonien": "MK", "Russische Föderation": "RU", "Tschechische Republik": "CZ", "Vereinigtes Königreich": "UK",
    "Vereinigtes Königreich3": "UK", "Weissrussland": "BY", "Weißrussland": "BY",
}
# Group headings and the few non-country rows, translated word for word from the published German (footnote
# markers dropped). "nicht eindeutig zuordenbar" is a row inside "Ehem. Jugoslawien (ohne Slowenien)".
GROUPS_EN = {
    "Afrika": "Africa", "Amerika": "America", "Asien": "Asia", "Lateinamerika": "Latin America",
    "Nordamerika": "North America", "Ozeanien": "Oceania",
    "EFTA-Staaten2 und Vereinigtes Königreich": "EFTA states and United Kingdom",
    "Schweiz, EWR (inkl. assoziierte Kleinstaaten)": "Switzerland, EEA (incl. associated small states)",
    "Schweiz, EWR 2": "Switzerland, EEA", "Schweiz, EWR-Staaten2": "Switzerland, EEA states",
    "Staatenlos, ungeklärt, unbekannt": "Stateless, unclear, unknown", "ungeklärt": "Unclear",
    "nicht eindeutig zuordenbar 2": "Former Yugoslavia (excluding Slovenia), not clearly attributable",
    "nicht eindeutig zuordenbar 3": "Former Yugoslavia (excluding Slovenia), not clearly attributable",
}


def norm(s: str) -> str:
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s


def key(s: str) -> str:
    return re.sub(r"[\s\-]", "", norm(s)).lower()


def num(v) -> float:
    if isinstance(v, (int, float)) and not pd.isna(v):
        return float(v)
    if str(v).strip() in ("-", "–", ""):
        return 0.0
    if str(v).strip() == ".":
        return float("nan")                       # no figure published
    raise ValueError(f"not a number: {v!r}")


def block(df: pd.DataFrame) -> tuple[list[str], np.ndarray, list[tuple[str, np.ndarray]]]:
    """(column headings, total vector, [(label, vector)]) of the both-sexes block."""
    heads = [norm(h) for h in df.iloc[1, 1:11]]
    start = next(i for i, v in df[0].items() if norm(v) == BLOCK)
    total = np.array([num(v) for v in df.iloc[start, 1:11]])
    rows = []
    for i in range(start + 1, len(df)):
        label, first = df.iat[i, 0], df.iat[i, 1]
        if pd.isna(label) or norm(label).endswith("gesamt") or (isinstance(first, str) and first.strip() and first.strip() not in ("-", "–", ".")):
            break                     # next block ("Männer gesamt" or its heading "Männer") or end of the table
        if pd.isna(first):
            continue
        rows.append((norm(label), np.array([num(v) for v in df.iloc[i, 1:11]])))
    return heads, total, [(label, fill_single_gap(vec)) for label, vec in rows]


def fill_single_gap(vec: np.ndarray) -> np.ndarray:
    """A row whose only missing cell ('.') is one Bundesland gets it as Austria minus the other eight Bundesländer.

    This is a difference of published figures of the same row, never an estimate (2021 country of birth:
    Liechtenstein in Salzburg is '.', and Austria minus the other Bundesländer is exactly 0). The partition checks in
    transform() then verify the filled column against its published total and against Austria.
    """
    gaps = np.isnan(vec)
    if gaps.sum() != 1 or gaps[0]:
        return vec
    rest = vec[0] - np.nansum(vec[1:])
    if rest < 0:
        return vec
    out = vec.copy()
    out[gaps] = rest
    return out


def parse(rows: list[tuple[str, np.ndarray]], total: np.ndarray) -> list[tuple[str, np.ndarray, str | None]]:
    """Leaves (label, vector, group of a residual or None) partitioning `total`, from the rows in published order."""
    n = len(rows)

    def seq(i: int, rem: np.ndarray, partial: bool):
        if not partial and not rem.any():
            yield [], i
            return
        if i < n:
            label, vec = rows[i]
            if (vec <= rem).all():
                after = rem - vec
                if vec.any():
                    for kids, k in seq(i + 1, vec, False):                 # group listing all its members
                        if k > i + 1:
                            for rest, j in seq(k, after, partial):
                                yield kids + rest, j
                    if "darunter" in label:                                 # group listing some of its members
                        for kids, k in seq(i + 1, vec, True):
                            if k > i + 1:
                                left = vec - sum(v for _, v, _ in kids)
                                res = [(label, left, label)] if left.any() else []
                                for rest, j in seq(k, after, partial):
                                    yield kids + res + rest, j
                for rest, j in seq(i + 1, after, partial):                  # published leaf
                    yield [(label, vec, None)] + rest, j
        if partial:
            yield [], i

    for leaves, j in seq(0, total, False):
        if j == n:
            return leaves
    raise ValueError("no partition of the published total found")


def group_name(label: str) -> str:
    return re.sub(r",?\s*darunter:?$", "", label).strip()


def eurostat_names(dataset: str) -> dict[str, str]:
    """{German country name (normalised key): English name} from Eurostat's code list."""
    lab = {}
    for lang in ("de", "en"):
        d = json.loads((RAW / f"eurostat_{dataset}_{lang}.json").read_text(encoding="utf-8"))
        dim = next(k for k in d["id"] if k in ("citizen", "c_birth"))
        lab[lang] = d["dimension"][dim]["category"]["label"]
    out = {key(de): lab["en"][code] for code, de in lab["de"].items()}
    out.update({key(name): lab["en"][code] for name, code in ALIASES.items() if code in lab["en"]})
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    years = yaml.safe_load((schema.ROOT / "config" / "timeline.yaml").read_text(encoding="utf-8"))["years"]
    nuts = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    at2 = nuts[(nuts["level"] == "NUTS2") & nuts["region_id"].str.startswith("AT")]
    by_name = {key(n): r for r, n in zip(at2["region_id"], at2["name"])}
    rows, labels, missing = [], {}, set()
    for variable, (fname, dataset) in FILES.items():
        en = eurostat_names(dataset)
        book = pd.read_excel(RAW / fname, sheet_name=None, header=None, engine="odf")
        lab = labels.setdefault(variable, {})
        for year in [y for y in years if str(y) in book]:
            heads, total, published = block(book[str(year)])
            if key(heads[0]) != key("Österreich"):
                raise ValueError(f"{fname} {year}: first column {heads[0]!r}")
            regions = ["AT"] + [by_name[key(h)] for h in heads[1:]]
            if len(set(regions)) != 10:
                raise ValueError(f"{fname} {year}: Bundesländer {heads[1:]}")
            ok = ~np.isnan(total) & ~np.isnan(np.array([v for _, v in published])).any(axis=0)
            if not ok[0]:
                raise ValueError(f"{fname} {year}: Austria column incomplete")
            if ok.all() and total[1:].sum() != total[0]:
                raise ValueError(f"{fname} {year}: Bundesländer do not add up to Austria")
            sub = [(label, vec[ok]) for label, vec in published]
            try:
                leaves = parse(sub, total[ok])
            except ValueError as e:
                raise ValueError(f"{fname} {year}: {e}") from None
            cats: dict[str, np.ndarray] = {}
            for label, vec, group in leaves:
                name = group_name(group) + RESIDUAL if group else label
                if name in cats:
                    raise ValueError(f"{fname} {year}: category {name!r} twice")
                cats[name] = vec
                if group:
                    g = group_name(group)
                    if g in GROUPS_EN:
                        lab[name] = GROUPS_EN[g] + RESIDUAL_EN
                    else:
                        missing.add(("group", g))
                elif key(label) in en:
                    lab[name] = en[key(label)]
                elif label in GROUPS_EN:
                    lab[name] = GROUPS_EN[label]
                else:
                    missing.add(("name", label))
            mat = np.array(list(cats.values()))
            used = [r for r, o in zip(regions, ok) if o]
            if (mat.sum(axis=0) != total[ok]).any() or (ok.all() and (mat[:, 1:].sum(axis=1) != mat[:, 0]).any()):
                raise ValueError(f"{fname} {year}: partition check failed")
            for col, rid in enumerate(used):
                tot = mat[:, col].sum()
                level = "NUTS0" if rid == "AT" else "NUTS2"
                rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=LAYER,
                              variable=variable, category=c, value=v[col], share=v[col] / tot, source_id=SOURCE_ID)
                         for c, v in cats.items() if v[col] > 0]
            if not ok.all():
                print(f"  {variable} {year}: no figure published for", [r for r, o in zip(regions, ok) if not o])
            regions = used
            for level in ("NUTS0", "NUTS2"):
                rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=LAYER,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in nuts.loc[nuts["level"] == level, "region_id"] if rid not in regions]
            print(variable, year, len(cats), "categories,", sum(1 for *_, g in leaves if g), "residuals")
    if missing:
        raise ValueError(f"no English name for: {sorted(missing)}")
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
