"""Polish census 2021 (NSP 2021, GUS workbooks) -> common format.

Workbooks and sheets: see data/raw/polska/gus_census2021/SOURCE.md.
  ethnicity.xlsx        -> culture/ethnicity          (national-ethnic identity, 1st or 2nd declaration)
  language_at_home.xlsx -> language/language_at_home  (language used at home)
  religion.xlsx         -> religion/religion          (religious denomination)

Ethnicity and language at home are MULTIPLE-RESPONSE variables (two identities / several languages per person;
GUS footnote: "dane w kolumnach nie sumują się"). As for US ancestry (B04006) and the Canadian ethnic origin,
`value` = published count and `share` = count / sum of the published responses of the region, so shares add up
to 1. Items: the majority answer ("Polska" / "Polski"), every listed non-Polish item (the subtotal
"Inna niż polska" / "Inny niż polski" and the "w tym ..." sub-items are not items) and "Nieustalona" /
"Nieustalony" (not determined). The country lists every answer; voivodeships only those given by at least 3
persons and gminas by at least 10 (GUS footnote 1), so smaller answers are absent there (explained in the panel).
An absent undetermined row is zero; an absent subtotal "Inna niż polska" means fewer persons than the threshold.
Gminas only: the non-Polish answers below the threshold are the explicit residual
"Not published (below threshold)" = max(0, subtotal "Inna niż polska" / "Inny niż polski" - sum of the listed
non-Polish items), the same category and rule as for religion (QUESTIONS.md Q16 = B), and it enters the sum of
responses used as the share denominator (e.g. Grabów, Ogółem 5503: Polska 5496, Inna niż polska 20, nothing listed
-> Polska 5496 + residual 20). Because the variable is multiple-response (the subtotal counts persons, the items
count answers), the residual is a LOWER BOUND: where the listed items exceed the subtotal it is 0. An absent
subtotal gives no residual (its value is unknown). Country (complete list) and voivodeship rows have no residual.
Checks: total <= majority + other +
undetermined <= 2 x total, national items >= other, and the gmina totals and majority counts add up to the
voivodeship ones and those to the country.

Religion has one answer per person: denominations (leaves of "należący do wyznania"), "nienależący do żadnego
wyznania", "Odmawiający odpowiedzi na pytanie o wyznanie" and "Nie ustalono" partition the total exactly
(checked). Denominations below the publication threshold are the explicit residual
"Not published (below threshold)" = "należący do wyznania" - sum of the listed denominations (difference of
published figures, QUESTIONS.md Q16 = B; never paints). Voivodeship rows (TABL.5) are a hierarchy with the
classification level in a column: the leaves are the published categories.

`category` = Polish label as published (first line, blanks normalised, footnote digits removed). GUS publishes
no English edition, so build_categories.py marks them needs_review (QUESTIONS.md).

Geography:
  country            -> NUTS0 PL (NUTS2024)
  voivodeship (2-digit TERYT) -> NUTS2: the NUTS2 of its gminas in the official LAU 2024 -> NUTS 2024
                        correspondence (must be unique: Mazowieckie is split into PL91/PL92, which stay 'no
                        data'; the voivodeship goes on the historic unit PL-HIST-14, PLHIST = PL91 + PL92:
                        pipeline/build_historic_units.py, user decision 2026-12-10); name checked
  gmina (7-digit TERYT)-> LAU 2024: GISCO codes PL_<13 digits> carry the voivodeship in digits 5-6, the powiat in
                        10-11 and the gmina number in 12-13 (= TERYT digits 1-6); name checked
  NUTS3 subregions: not published by GUS. Sum of the gmina figures of each subregion (user decision 2026-11-25,
                        QUESTIONS.md Q57): exact for the totals and the large groups, but an answer given by fewer
                        than 10 persons in a gmina is absent there, so small dispersed groups are undercounted (religion:
                        ethnicity, language and religion: they stay in "Not published (below threshold)"). Shares are recomputed from the sums. Every
                        gmina must map to one NUTS 3 (official LAU 2024 -> NUTS 2024 table) and every subregion must
                        have all its gminas, or it stays 'no data'. The panel says so (note.gus2021_nuts3_sum).
Regions of those levels without data get 'no data' (validator coverage), as for the other LAU sources.

Writes data/processed/polska_gus_census2021.parquet (--out PATH or env GUS_POLAND_OUT to write elsewhere).
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "polska/gus_census2021"
RAW = schema.RAW_DIR / "polska" / "gus_census2021"
OUT = schema.PROCESSED_DIR / "polska_gus_census2021.parquet"
YEAR = 2021
NOT_PUBLISHED_THRESHOLD = "Not published (below threshold)"
GAP_LEVELS = {("NUTS2024", "NUTS0"), ("NUTS2024", "NUTS2"), ("NUTS2024", "NUTS3"), ("LAU2024", "LAU")}

# Multiple-response variables: workbook, (layer, variable), sheet per level, title prefix, special labels.
MULTI = {
    "ethnicity": dict(book="ethnicity.xlsx", layer="culture", title="LUDNOŚĆ {} WEDŁUG IDENTYFIKACJI NARODOWO",
                      major="Polska", other="Inna niż polska", undet="Nieustalona"),
    "language_at_home": dict(book="language_at_home.xlsx", layer="language",
                             title="LUDNOŚĆ {} WEDŁUG JĘZYKA UŻYWANEGO W DOMU",
                             major="Polski", other="Inny niż polski", undet="Nieustalony"),
}
# sheet, unit word in the title, column of the code (None = country), column of the label, column of the value
MULTI_SHEETS = {
    "country": ("TABL. 1", "POLSKI", None, 1, 2),
    "voivodeship": ("TABL. 3", "WOJEWÓDZTW", 2, 3, 4),
    "gmina": ("TABL. 5", "GMIN", 4, 5, 6),
}
TOTAL = "Ogółem"
THRESHOLD = {"country": 1, "voivodeship": 3, "gmina": 10}   # GUS footnote 1 of each table
REL = dict(book="religion.xlsx", total="Ogółem", answering="Udzielający odpowiedzi na pytanie o wyznanie",
           member="należący do wyznania", none="nienależący do żadnego wyznania",
           refused="Odmawiający odpowiedzi na pytanie o wyznanie", undet="Nie ustalono")


def clean(s) -> str:
    """First line of a label, blanks normalised, trailing footnote digit removed ("Ogółem1")."""
    first = str(s).strip().split("\n")[0]
    return re.sub(r"(?<=[^\d\s])\d$", "", " ".join(first.split()))


def indent(s) -> int:
    return len(str(s)) - len(str(s).lstrip(" "))


def number(v) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v):
        raise ValueError(f"unexpected cell value {v!r}")
    return int(v)


def sheet_rows(book: str, sheet: str) -> list[tuple]:
    wb = openpyxl.load_workbook(RAW / book, read_only=True, data_only=True)
    try:
        return [tuple(r) for r in wb[sheet].iter_rows(values_only=True)]
    finally:
        wb.close()


def check_title(rows: list[tuple], expected: str, where: str) -> None:
    title = " ".join(str(c) for c in rows[0] if c)
    if expected not in title:
        raise ValueError(f"{where}: unexpected title {title!r}")


# ---------------------------------------------------------------- multiple response (ethnicity, language)
def multi_blocks(variable: str, level: str) -> dict[str, dict]:
    """{code: {'name', 'total', 'major', 'other', 'undet', 'items': {label: value}}}; country code = 'PL'."""
    spec = MULTI[variable]
    sheet, unit, ccol, lcol, vcol = MULTI_SHEETS[level]
    rows = sheet_rows(spec["book"], sheet)
    check_title(rows, spec["title"].format(unit), f"{variable} {sheet}")
    blocks: dict[str, dict] = {}
    cur = None
    for r in rows[4:]:
        lab = r[lcol] if len(r) > lcol else None
        code = "PL" if ccol is None else r[ccol]
        if lab in (None, "") or not isinstance(r[vcol], (int, float)) or code in (None, ""):
            continue
        code, raw, v, name = str(code).strip(), str(lab), number(r[vcol]), None
        c = clean(raw)
        if c == TOTAL:
            if code in blocks:
                raise ValueError(f"{variable} {level} {code}: duplicated block")
            name = clean(r[ccol - 1]) if ccol is not None and r[ccol - 1] else code
            cur = blocks[code] = dict(name=name, total=v, major=None, other=None, undet=None, items={},
                                      indent=None)
            continue
        if cur is None or blocks.get(code) is not cur:
            raise ValueError(f"{variable} {level}: row {raw!r} outside its block ({code})")
        if c == spec["major"]:
            cur["major"] = v
        elif c == spec["other"]:
            cur["other"] = v
        elif c == spec["undet"]:
            cur["undet"] = v
        elif indent(raw) > 0:
            if c.startswith("w tym "):          # sub-item of the previous item ("w tym europejska")
                continue
            if cur["indent"] is None:
                cur["indent"] = indent(raw)
            if indent(raw) != cur["indent"]:
                raise ValueError(f"{variable} {level} {code}: unexpected indentation of {raw!r}")
            if c in cur["items"]:
                raise ValueError(f"{variable} {level} {code}: duplicated item {c!r}")
            cur["items"][c] = v
        else:
            raise ValueError(f"{variable} {level} {code}: unexpected row {raw!r}")
    for code, b in blocks.items():
        if b["major"] is None or (level == "country" and (b["other"] is None or b["undet"] is None)):
            raise ValueError(f"{variable} {level} {code}: missing majority/other/undetermined row: {b}")
        b["undet"] = b["undet"] or 0    # absent row = zero
        # absent "other" row: fewer persons than the publication threshold
        other = b["other"] if b["other"] is not None else THRESHOLD[level] - 1
        if not b["total"] <= b["major"] + other + b["undet"] <= 2 * b["total"]:
            raise ValueError(f"{variable} {level} {code}: inconsistent counts {b}")
        if level == "country" and sum(b["items"].values()) < b["other"]:
            raise ValueError(f"{variable}: national items {sum(b['items'].values())} < other {b['other']}")
    return blocks


def below_threshold(b: dict) -> int:
    """Gmina residual of non-Polish answers below the threshold: max(0, subtotal - listed items); lower bound."""
    if b.get("other") is None:
        return 0
    return max(0, b["other"] - sum(b["items"].values()))


def multi_rows(variable: str, b: dict, tgt: tuple, residual: bool = False) -> list[dict]:
    """Shares over the sum of the published responses; residual=True (gminas) adds "Not published (below threshold)"."""
    spec = MULTI[variable]
    items = {spec["major"]: b["major"], **b["items"]}
    if residual:
        if NOT_PUBLISHED_THRESHOLD in items:
            raise ValueError(f"{variable} {tgt[0]}: item named like the residual")
        items[NOT_PUBLISHED_THRESHOLD] = below_threshold(b)
    items[spec["undet"]] = b["undet"]
    denom = sum(items.values())
    rid, lvl, bv = tgt
    return [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=spec["layer"], variable=variable,
                 category=lab, value=v, share=v / denom, source_id=SOURCE_ID)
            for lab, v in items.items() if v]


# ---------------------------------------------------------------- religion (single response)
def religion_partition(code: str, entries: list[tuple[str, int, int | None]]) -> dict:
    """entries = [(label, value, classification level or None)] of one region, in sheet order."""
    heads = {REL[k].casefold(): REL[k] for k in ("total", "answering", "member", "none", "refused", "undet")}
    entries = [(heads.get(lab.casefold(), lab), v, lvl) for lab, v, lvl in entries]   # "OGÓŁEM" in TABL.2
    head = {}
    leaves: dict[str, int] = {}
    members_seen = False
    for i, (lab, v, lvl) in enumerate(entries):
        if lab in (REL["total"], REL["answering"], REL["member"], REL["none"], REL["refused"], REL["undet"]):
            head[lab] = v
            members_seen |= lab == REL["member"]
            continue
        if not members_seen or REL["none"] in head:
            raise ValueError(f"religion {code}: denomination {lab!r} outside 'należący do wyznania'")
        if lvl is not None:   # hierarchy: keep the leaves only
            nxt = entries[i + 1] if i + 1 < len(entries) else None
            if nxt is not None and nxt[2] is not None and nxt[0] not in head and nxt[0] not in (
                    REL["none"], REL["refused"], REL["undet"]) and nxt[2] > lvl:
                continue
        if lab in leaves:
            raise ValueError(f"religion {code}: duplicated denomination {lab!r}")
        leaves[lab] = v
    for k in ("none", "refused", "undet"):   # absent row = zero (the identities below check it)
        head.setdefault(REL[k], 0)
    missing = [k for k in ("total", "answering", "member") if REL[k] not in head]
    if missing:
        raise ValueError(f"religion {code}: missing rows {missing}")
    t, a, m = head[REL["total"]], head[REL["answering"]], head[REL["member"]]
    if a != m + head[REL["none"]] or t != a + head[REL["refused"]] + head[REL["undet"]]:
        raise ValueError(f"religion {code}: head rows do not add up: {head}")
    rest = m - sum(leaves.values())
    if rest < 0:
        raise ValueError(f"religion {code}: listed denominations exceed members ({rest})")
    return dict(total=t, items={**leaves, NOT_PUBLISHED_THRESHOLD: rest, REL["none"]: head[REL["none"]],
                                REL["refused"]: head[REL["refused"]], REL["undet"]: head[REL["undet"]]})


def religion_blocks(level: str) -> dict[str, dict]:
    if level == "country":
        rows = sheet_rows(REL["book"], "TABL.2")
        check_title(rows, "LUDNOŚĆ POLSKI WEDŁUG RODZAJU DEKLAROWANEJ", "religion TABL.2")
        entries = []
        for r in rows[4:]:
            labs = [c for c in r[1:4] if c not in (None, "")]
            if len(labs) != 1 or not isinstance(r[4], (int, float)):
                continue
            entries.append((clean(labs[0]), number(r[4]), None))
        return {"PL": dict(name="PL", **religion_partition("PL", entries))}
    if level == "voivodeship":
        sheet, ccol, lvlcol, labcols, vcol, title = "TABL.5", 2, 3, range(4, 10), 10, "LUDNOŚĆ WOJEWÓDZTW WEDŁUG GRUP"
    else:
        sheet, ccol, lvlcol, labcols, vcol, title = "TABL.7", 4, None, range(5, 8), 8, "LUDNOŚĆ GMIN WEDŁUG DEKLAROWANEJ"
    rows = sheet_rows(REL["book"], sheet)
    check_title(rows, title, f"religion {sheet}")
    per: dict[str, list] = {}
    names: dict[str, str] = {}
    for r in rows[4:]:
        code = r[ccol]
        if code in (None, "") or not isinstance(r[vcol], (int, float)):
            continue
        labs = [clean(c) for c in (r[j] for j in labcols) if c not in (None, "") and clean(c)]
        if len(labs) != 1:
            raise ValueError(f"religion {sheet} {code}: label cells {labs}")
        code = str(code).strip()
        if code not in per:
            names[code] = clean(r[ccol - 1])
        per.setdefault(code, []).append((labs[0], number(r[vcol]), None if lvlcol is None else int(r[lvlcol])))
    return {code: dict(name=names[code], **religion_partition(code, e)) for code, e in per.items()}


def religion_rows(b: dict, tgt: tuple) -> list[dict]:
    rid, lvl, bv = tgt
    if sum(b["items"].values()) != b["total"]:
        raise ValueError(f"religion {rid}: partition {sum(b['items'].values())} != total {b['total']}")
    return [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer="religion", variable="religion",
                 category=lab, value=v, share=v / b["total"], source_id=SOURCE_ID)
            for lab, v in b["items"].items() if v]


# ---------------------------------------------------------------- geography
def catalog() -> tuple[pd.DataFrame, dict[str, str]]:
    reg = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f"{v}.regions.csv", dtype=str, keep_default_na=False)
                     for v in ("NUTS2024", "LAU2024")])
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str, keep_default_na=False)
    return reg, dict(zip(corr.iloc[:, 0], corr.iloc[:, 1]))


# The whole voivodeship of Mazowieckie (config/historic_units/pl.yaml): NUTS 2024 splits it into PL91 and PL92.
MAZOWIECKIE, HIST_VERSION, MAZOWIECKIE_NUTS2 = "PL-HIST-14", "PLHIST", {"PL91", "PL92"}
GMINA_PREFIX = re.compile(r"^(gm\.|M\.)\s*(m\.?-w\.|m\.|w\.)?\s*")


def targets(gminas: dict[str, str], voivs: dict[str, str], reg: pd.DataFrame,
            lau_to_nuts3: dict[str, str]) -> tuple[dict, dict]:
    """({gmina TERYT: target}, {voivodeship TERYT: target}); inputs = {code: GUS name}."""
    lau = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("PL_")]
    by_key: dict[str, tuple[str, str]] = {}
    for rid, nm in zip(lau["region_id"], lau["name"]):
        d = rid[3:]
        if len(d) != 13 or not d.isdigit():
            raise ValueError(f"unexpected Polish LAU code {rid}")
        key = d[4:6] + d[9:11] + d[11:13]
        if key in by_key:
            raise ValueError(f"LAU key {key} not unique ({rid}, {by_key[key][0]})")
        by_key[key] = (rid, nm)
    gt: dict[str, tuple] = {}
    nuts2_of: dict[str, set] = {}
    bad: list[str] = []
    for code, nm in gminas.items():
        if code[:6] not in by_key:
            raise ValueError(f"gmina {code} {nm!r}: no LAU 2024 unit")
        rid, lau_nm = by_key[code[:6]]
        if GMINA_PREFIX.sub("", nm) != lau_nm:
            bad.append(f"{code} {nm!r} != LAU {rid} {lau_nm!r}")
        gt[code] = (rid, "LAU", "LAU2024")
        nuts2_of.setdefault(code[:2], set()).add(lau_to_nuts3[rid][:4])
    if bad:
        raise ValueError("gmina names differ from LAU 2024:\n" + "\n".join(bad))
    if len(gt) != len(by_key):
        raise ValueError(f"{len(gt)} gminas for {len(by_key)} Polish LAU units")
    name = {rid: n for bv, rid, n in zip(reg["boundary_version"], reg["region_id"], reg["name"]) if bv == "NUTS2024"}
    vt = {}
    for code, nm in voivs.items():
        n2 = nuts2_of.get(code, set())
        if n2 == MAZOWIECKIE_NUTS2 and nm.casefold() == "mazowieckie":
            vt[code] = (MAZOWIECKIE, "NUTS2", HIST_VERSION)
            continue
        if len(n2) != 1:
            print(f"voivodeship {code} {nm}: gminas in NUTS2 {sorted(n2)} -> not used")
            continue
        rid = n2.pop()
        if name[rid].casefold() != nm.casefold():
            raise ValueError(f"voivodeship {code} {nm!r} != NUTS2 {rid} {name[rid]!r}")
        vt[code] = (rid, "NUTS2", "NUTS2024")
    return gt, vt


def nuts3_sums(rows: list[dict], lau_to_nuts3: dict[str, str], reg: pd.DataFrame) -> list[dict]:
    """NUTS 3 rows as the sum of their gminas' published figures (Q57); category order of the country rows."""
    df = pd.DataFrame([r for r in rows if r["level"] == "LAU"])
    if df.empty:
        return []
    df["nuts3"] = df["region_id"].map(lau_to_nuts3)
    if df["nuts3"].isna().any():
        raise ValueError(f"gminas without NUTS 3: {sorted(df.loc[df['nuts3'].isna(), 'region_id'].unique())[:5]}")
    lau = reg[(reg["boundary_version"] == "LAU2024") & reg["region_id"].str.startswith("PL_")]["region_id"]
    members: dict[str, set] = {}
    for rid in lau:
        members.setdefault(lau_to_nuts3[rid], set()).add(rid)
    order = {(r["variable"], r["category"]): i for i, r in enumerate(rows) if r["level"] == "NUTS0"}
    out = []
    for (n3, variable), g in df.groupby(["nuts3", "variable"], sort=True):
        if set(g["region_id"]) != members[n3]:
            print(f"{variable} {n3}: not every gmina has data -> 'no data'")
            continue
        sums = g.groupby("category", sort=False)["value"].sum()
        sums = sums[sums > 0]
        sums = sums.loc[sorted(sums.index, key=lambda c: order.get((variable, c), len(order)))]
        denom = sums.sum()
        layer = g["layer"].iloc[0]
        out += [dict(region_id=n3, level="NUTS3", boundary_version="NUTS2024", year=YEAR, layer=layer,
                     variable=variable, category=cat, value=int(v), share=v / denom, source_id=SOURCE_ID)
                for cat, v in sums.items()]
    return out


def transform() -> pd.DataFrame:
    reg, lau_to_nuts3 = catalog()
    rows = []
    country = ("PL", "NUTS0", "NUTS2024")
    for variable in MULTI:
        nat, voi, gmi = (multi_blocks(variable, lv) for lv in ("country", "voivodeship", "gmina"))
        gt, vt = targets({c: b["name"] for c, b in gmi.items()}, {c: b["name"] for c, b in voi.items()},
                         reg, lau_to_nuts3)
        for key in ("total", "major", "undet"):
            if sum(b[key] for b in voi.values()) != nat["PL"][key]:
                raise ValueError(f"{variable}: voivodeships do not add up to the country ({key})")
            for vc, vb in voi.items():
                if sum(b[key] for c, b in gmi.items() if c[:2] == vc) != vb[key]:
                    raise ValueError(f"{variable}: gminas of {vc} do not add up ({key})")
        rows += multi_rows(variable, nat["PL"], country)
        rows += [r for c, b in voi.items() if c in vt for r in multi_rows(variable, b, vt[c])]
        rows += [r for c, b in gmi.items() for r in multi_rows(variable, b, gt[c], residual=True)]
    nat, voi, gmi = (religion_blocks(lv) for lv in ("country", "voivodeship", "gmina"))
    gt, vt = targets({c: b["name"] for c, b in gmi.items()}, {c: b["name"] for c, b in voi.items()},
                     reg, lau_to_nuts3)
    if sum(b["total"] for b in voi.values()) != nat["PL"]["total"]:
        raise ValueError("religion: voivodeships do not add up to the country")
    for key in ("nienależący do żadnego wyznania", "Odmawiający odpowiedzi na pytanie o wyznanie", "Nie ustalono"):
        if sum(b["items"][key] for b in gmi.values()) != nat["PL"]["items"][key]:
            raise ValueError(f"religion: gminas do not add up to the country ({key})")
    if nat["PL"]["items"][NOT_PUBLISHED_THRESHOLD]:
        raise ValueError("religion: the national list should be complete")
    rows += religion_rows(nat["PL"], country)
    rows += [r for c, b in voi.items() if c in vt for r in religion_rows(b, vt[c])]
    rows += [r for c, b in gmi.items() for r in religion_rows(b, gt[c])]
    rows += nuts3_sums(rows, lau_to_nuts3, reg)

    covered = {(r["variable"], r["region_id"]) for r in rows}
    gaps = []
    for layer, variable in [(MULTI[v]["layer"], v) for v in MULTI] + [("religion", "religion")]:
        for (bv, lvl), g in reg.groupby(["boundary_version", "level"]):
            if (bv, lvl) in GAP_LEVELS:
                gaps += [dict(region_id=rid, level=lvl, boundary_version=bv, year=YEAR, layer=layer,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in g["region_id"] if (variable, rid) not in covered]
    return schema.coerce(pd.DataFrame(rows + gaps, columns=schema.COLUMNS))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path(os.environ.get("GUS_POLAND_OUT") or OUT),
                    help="output Parquet (default: data/processed/polska_gus_census2021.parquet)")
    out = ap.parse_args(argv).out
    df = transform()
    df.to_parquet(out, index=False)
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(out, len(df), "rows;", d.groupby("variable")["category"].nunique().to_dict())
    print("regions with data:", d.groupby(["variable", "level"])["region_id"].nunique().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
