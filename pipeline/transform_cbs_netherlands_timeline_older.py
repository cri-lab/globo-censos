r"""Netherlands, CBS StatLine 1 January 2000-2021 (download_cbs_netherlands_timeline_older.py) -> common format, for
the timeline (QUESTIONS.md Q84, Q108.4, Q112.2; 2000 = the first position of the timeline, Q125).

Reads   data/raw/nederland/cbs_statline_older_timeline/*.json
Writes  <out-dir>/nederland_cbs_statline_older_timeline.{csv|parquet} (parquet when the CSV would exceed 20 MB) and
        the .labels_en.json sidecar ({variable: {Dutch category: English label}}); <out-dir> = data/processed.

Variables (layer culture), as published by CBS's discontinued regional series, and their years (SPECS "years"; only
years of config/timeline.yaml that no other Netherlands source covers for the variable):
  citizenship_country  84727NED Nationaliteit (same variable as 85644NED in nederland/cbs_statline and
                       nederland/cbs_statline_timeline; the older table lists fewer single nationalities).
                       2000, 2001, 2006, 2011, 2016, 2021 (2016 and 2021 replace the provincial 85644NED rows of
                       nederland/cbs_statline_timeline, Q112.2: same categories in every year and municipal data).
  country_of_birth     70648ned Geboorteland ("Nederland" = born in the Netherlands, as in 85458NED).
                       2000, 2001, 2006, 2011, 2016, 2021.
  country_of_origin    37713 Migratieachtergrond: CBS's migration background until 2022, the predecessor of
                       herkomstland (85458NED, nederland/cbs_statline): own country of birth for the first generation,
                       otherwise the mother's, or the father's if the mother was born in the Netherlands; "Nederlandse
                       achtergrond" = both parents born in the Netherlands. The rules differ only for persons born
                       abroad to two parents born in the Netherlands (Dutch background then, their country of birth
                       as herkomstland now). VARIABLE_ORIGIN below renames it in one place.
                       2000, 2001, 2006, 2011, 2016 (37713 ends in 2020).

Categories (rule 3): the leaves of each table's own hierarchy, names exactly as published (Dutch): the single
countries / nationalities listed under each continent plus CBS's own "Overig <continent>" rows; Oceania (nationality
only, not split) and "Staatloos / onbekend"; for country of birth and migration background also the three published
groups outside the continent lists ("(voormalig) Joegoslavië", "(voormalige) Sovjet-Unie", "(voormalige)
Nederlandse Antillen, Aruba"), which CBS leaves out of "Overig Europa" / the American countries. Checked in every
region: the leaves add up exactly to the published total. Aggregates (continents, EU, western/non-western) are not
categories. English labels: CBS's English editions with the same codes (03743eng, 03742eng, 37325eng); the
"Overig <continent>" rows, absent there, are labelled "Other " + the English continent label of the same table, and
"Canada en overig Noord-Amerika" as "Canada and other North America".

Geography: each year is published in that year's municipalities (537 in 2000, 504 in 2001, 458 in 2006, 418 in 2011, 390 in
2016, 352 in 2021; 342 in the LAU 2024 geometry). Boundary changes come from CBS's "Gebieden; overzicht vanaf 1830" (70739ned): every
municipality's notes list each merger (herindeling), border change (grenswijziging), abolition, creation and code
or name change with its date and the municipalities involved. All changes dated after 1 January of the reference
year and up to 1 January 2024 (the LAU 2024 geometry) link the municipalities involved, except the changes CBS notes
as moving no inhabitants on their date ("... met 0 inwoners"; IGNORE_EMPTY_CHANGES, QUESTIONS.md Q108.1 answered
2026-12-06); the linked groups (connected components) are therefore closed for the population: the persons of a
group's municipalities of the reference year live in its 2024 municipalities. (A change with no inhabitants on its
date may still have had a few residents in the reference year; CBS records none.) Then:
  LAU    a 2024 municipality gets data only when it is alone in its group (unchanged territory, possibly renamed or
         renumbered, or an exact union of whole older municipalities): the exact sum of the group's older
         municipalities (register counts, no rounding).
  NUTS3, NUTS2   a region of NUTS 2024 gets data when every group touching its 2024 municipalities (Eurostat LAU 2024
         - NUTS 2024 correspondence) lies wholly inside it: the exact sum of those groups. (The published province
         and COROP rows of the older years are not used: their territories changed, e.g. Vijfheerenlanden moved from
         Zuid-Holland to Utrecht in 2019.)
  NUTS0  the published national row (checked equal to the sum of the municipalities).
Every other region of the NUTS 2024 and LAU 2024 catalogues gets an explicit 'no data' row, for every year.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "nederland/cbs_statline_older_timeline"
RAW = schema.RAW_DIR / "nederland" / "cbs_statline_older_timeline"
STEM = "nederland_cbs_statline_older_timeline"
LAYER = "culture"
GEOMETRY_DATE = date(2024, 1, 1)  # LAU 2024: the 342 municipalities of 1 January 2024
MAX_CSV_BYTES = 20_000_000
VARIABLE_ORIGIN = "country_of_origin"
EXTRA_EN = {"Canada en overig Noord-Amerika": "Canada and other North America", "Overig Europa": "Other Europe"}
# True (Q108.1, 2026-12-06): changes that moved no inhabitants on their date (CBS note "... met 0 inwoners") are
# ignored. False: strict, every change links its municipalities.
IGNORE_EMPTY_CHANGES = True

# variable -> table spec. leaf_groups: CategoryGroupID of the leaves; extra: other leaf codes; continent: group ->
# continent code (for the English label of "Overig <continent>").
SPECS = {
    "citizenship_country": dict(
        table="84727NED", dim="Nationaliteit", col="Bevolking_1", total="T001059", leaf_groups={6, 7, 8, 9},
        extra={"NAT9274", "NAT9480"}, english=("03743eng", "Nationality"), years=[2000, 2001, 2006, 2011, 2016, 2021],
        continent={6: "NAT9269", 7: "NAT9270", 8: "NAT9271", 9: "NAT9272"}),
    "country_of_birth": dict(
        table="70648ned", dim="Geboorteland", col="MannenEnVrouwen_1", total="T001175", leaf_groups={4, 6, 7, 8, 9, 10},
        extra=set(), english=("03742eng", "CountryOfBirth"), years=[2000, 2001, 2006, 2011, 2016, 2021],
        continent={6: "G007933", 7: "G008519", 8: "G008520", 9: "G008524", 10: "G008531"}),
    VARIABLE_ORIGIN: dict(
        table="37713", dim="Migratieachtergrond", col="MannenEnVrouwen_1", total="T001040",
        leaf_groups={5, 7, 8, 9, 10, 11}, extra={"1012600"}, english=("37325eng", "MigrationBackground"),
        years=[2000, 2001, 2006, 2011, 2016],
        continent={7: "H007933", 8: "H008519", 9: "H008520", 10: "H008524", 11: "H008531"}),
}


def load(name: str):
    return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8"))


def title(item: dict) -> str:
    t = item["Title"].strip()
    return (item.get("Description") or t).strip() if t.endswith("...") else t


def labels(spec: dict) -> tuple[list[str], dict[str, str], dict[str, str]]:
    """(leaf codes, code -> Dutch name, code -> English label)."""
    items = load(f"{spec['table']}.{spec['dim']}")
    en_items = {it["Key"]: title(it) for it in load(".".join(spec["english"]))}
    leaves = [it["Key"] for it in items if it["CategoryGroupID"] in spec["leaf_groups"] or it["Key"] in spec["extra"]]
    nl = {it["Key"]: title(it) for it in items}
    en = {}
    group = {it["Key"]: it["CategoryGroupID"] for it in items}
    for k in leaves:
        if k in en_items:
            en[k] = en_items[k]
        elif nl[k].lower().startswith("overig") and spec["continent"][group[k]] in en_items:
            en[k] = "Other " + en_items[spec["continent"][group[k]]]
        elif nl[k] in EXTRA_EN:
            en[k] = EXTRA_EN[nl[k]]
        else:
            raise ValueError(f"{spec['table']}: no English label for {k} {nl[k]}")
    return leaves, nl, en


def counts(spec: dict, year: int, leaves: list[str]) -> dict[str, dict[str, float]]:
    """{region code (NL01, GMxxxx): {leaf: count}} for the regions with data; leaves checked against the total."""
    vals: dict[str, dict[str, float]] = {}
    rows = load(f"{spec['table']}.{year}.data")
    if {r["Perioden"] for r in rows} != {f"{year}JJ00"}:
        raise ValueError(f"{spec['table']} {year}: periods")
    for r in rows:
        reg = r["RegioS"].strip()
        if (reg == "NL01" or reg.startswith("GM")) and r[spec["col"]] is not None:
            vals.setdefault(reg, {})[r[spec["dim"]].strip()] = float(r[spec["col"]])
    out = {}
    for reg, v in vals.items():
        lv = {k: v.get(k, 0.0) for k in leaves}
        if abs(sum(lv.values()) - v[spec["total"]]) > 0.5:
            raise ValueError(f"{spec['table']} {year} {reg}: leaves {sum(lv.values())} != total {v[spec['total']]}")
        out[reg] = lv
    gm = pd.DataFrame({k: v for k, v in out.items() if k != "NL01"}).T
    if (gm.sum() - pd.Series(out["NL01"])).abs().max() > 0.5:
        raise ValueError(f"{spec['table']} {year}: municipalities do not add up to the Netherlands")
    return out


def change_links() -> list[tuple[date, str, str, int | None]]:
    """(date, municipality, other municipality, inhabitants moved or None) for every dated note of 70739ned that
    names municipality codes (the inhabitants are on the line after the code: "... 16 hectare met 0 woningen en 30
    inwoners")."""
    out = []
    for it in load("70739ned.RegioS"):
        owner = it["Key"].strip()
        if not owner.startswith("GM"):
            continue
        current = None
        lines = (it.get("Description") or "").splitlines()
        for i, line in enumerate(lines):
            m = re.search(r"per (\d\d)-(\d\d)-(\d{4})", line)
            if m:
                current = date(int(m[3]), int(m[2]), int(m[1]))
                continue
            if line.startswith("Begindatum"):
                current = None
            for code in re.findall(r"\((GM\d{4})\)", line):
                if current is None:
                    raise ValueError(f"{owner}: municipality code outside a dated note: {line!r}")
                nxt = re.search(r"(\d+) inwoner", lines[i + 1]) if i + 1 < len(lines) else None
                out.append((current, owner, code, int(nxt[1]) if nxt else None))
    return out


def groups(year: int, old: set[str], new: set[str], links) -> list[tuple[set[str], set[str]]]:
    """Territorially closed groups [(older municipalities, 2024 municipalities)] for the reference year."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    start = date(year, 1, 1)
    for d, a, b, inhabitants in links:
        if IGNORE_EMPTY_CHANGES and inhabitants == 0:
            continue
        if start < d <= GEOMETRY_DATE:
            parent[find(a)] = find(b)
    comps: dict[str, tuple[set, set]] = {}
    for code in old | new:
        o, n = comps.setdefault(find(code), (set(), set()))
        if code in old:
            o.add(code)
        if code in new:
            n.add(code)
    out = list(comps.values())
    for o, n in out:
        if not o or not n:
            raise ValueError(f"{year}: group with older {sorted(o)} and 2024 municipalities {sorted(n)}")
    return out


def lau_catalogue() -> pd.DataFrame:
    """Dutch municipalities of LAU 2024 (index GMxxxx) with their NUTS 2024 region (column nuts3)."""
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    return lau[lau["lau_id"].str.startswith("NL_")].assign(gm=lambda d: d["lau_id"].str[3:]).set_index("gm")


def year_levels(data: dict[str, dict[str, float]], year: int, lau: pd.DataFrame, links
                ) -> list[tuple[str, str, dict[str, pd.Series]]]:
    """[(level, boundary_version, {region_id: leaf counts})] for the regions with data in one year (module doc)."""
    old = {k for k in data if k.startswith("GM")}
    comps = groups(year, old, set(lau.index), links)
    frame = pd.DataFrame({k: data[k] for k in old}).T
    gsum = [frame.loc[sorted(o)].sum() for o, _n in comps]
    lau_series = {lau.loc[next(iter(n)), "lau_id"]: s for (o, n), s in zip(comps, gsum) if len(n) == 1}
    levels = [("NUTS0", "NUTS2024", {"NL": pd.Series(data["NL01"])}), ("LAU", "LAU2024", lau_series)]
    for level, width in (("NUTS3", 5), ("NUTS2", 4)):
        region_of = lau["nuts3"].str[:width]
        series: dict[str, pd.Series] = {}
        ok: dict[str, bool] = {}
        for (o, n), s in zip(comps, gsum):
            regs = set(region_of.loc[sorted(n)])
            for r in regs:
                ok[r] = ok.get(r, True) and len(regs) == 1
            if len(regs) == 1:
                r = regs.pop()
                series[r] = series.get(r, 0.0) + s
        levels.append((level, "NUTS2024", {r: s for r, s in series.items() if ok[r]}))
    return levels


def regions_with_data(variable: str) -> dict[int, set[str]]:
    """{year: region_ids with data} of one variable, all levels (used by transform_cbs_netherlands_timeline.py to
    leave out what this source already covers)."""
    spec = SPECS[variable]
    leaves, _nl, _en = labels(spec)
    lau, links = lau_catalogue(), change_links()
    return {year: {rid for _lv, _bv, series in year_levels(counts(spec, year, leaves), year, lau, links)
                   for rid in series}
            for year in spec["years"]}


def transform() -> tuple[pd.DataFrame, dict]:
    lau = lau_catalogue()
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    links = change_links()
    rows, labels_en = [], {}
    for variable, spec in SPECS.items():
        leaves, nl, en = labels(spec)
        labels_en[variable] = {}
        for year in spec["years"]:
            data = counts(spec, year, leaves)
            old = {k for k in data if k.startswith("GM")}
            levels = year_levels(data, year, lau, links)
            stats = {}
            for level, bv, series in levels:
                stats[level] = len(series)
                for rid, s in series.items():
                    s = s[s > 0]
                    tot = s.sum()
                    for code, v in s.items():
                        labels_en[variable][nl[code]] = en[code]
                        rows.append(dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                                         variable=variable, category=nl[code], value=v, share=v / tot,
                                         source_id=SOURCE_ID))
                rows += [dict(region_id=rid, level=level, boundary_version=bv, year=year, layer=LAYER,
                              variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                              source_id=SOURCE_ID)
                         for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                         if rid not in series]
            print(variable, year, f"{len(old)} municipalities;", "regions with data", stats,
                  "; Netherlands", int(sum(data["NL01"].values())))
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels_en


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, labels_en = transform()
    csv = df.to_csv(index=False).encode("utf-8")
    for stale in (args.out_dir / f"{STEM}.csv", args.out_dir / f"{STEM}.parquet"):
        stale.unlink(missing_ok=True)
    if len(csv) > MAX_CSV_BYTES:
        out = args.out_dir / f"{STEM}.parquet"
        df.to_parquet(out, index=False)
    else:
        out = args.out_dir / f"{STEM}.csv"
        out.write_bytes(csv)
    (args.out_dir / f"{STEM}.labels_en.json").write_text(
        json.dumps(labels_en, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(out, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
