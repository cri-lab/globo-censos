"""Netherlands, CBS StatLine 85644NED older years (download_cbs_netherlands_timeline.py) -> common format, for the
timeline (QUESTIONS.md Q84).

Reads   data/raw/nederland/cbs_statline_timeline/85644NED.<year>.data.json, and ../cbs_statline/ (code lists, English
        labels, newest year)
Writes  <out-dir>/nederland_cbs_statline_timeline.parquet and the .labels_en.json sidecar (<out-dir> = data/processed)

Only what nederland/cbs_statline_older_timeline (84727NED, every municipality, same variable) does not cover
(QUESTIONS.md Q112.2): a region and year with data there is left out here, so no region, mode and year has two
sources, and a year left with no region at all is not written. With the current files nothing is left: since the
older source ignores the boundary changes that moved no inhabitants (Q108.1, 2026-12-06) it also covers Groningen
(NL11) and Friesland (NL12) in 2016, the last two province rows this table added. With no data row left, main()
removes the processed files instead of writing an empty source (kept as a script in case the coverage changes).

Nationality (citizenship_country) on 1 January, same categories, residuals and checks as transform_cbs_netherlands.py,
for the Netherlands (NUTS 0) and the 12 provinces (NUTS 2 regions of NUTS 2024, one each). Municipalities are left
out of older years: CBS publishes each year in that year's municipalities, which are merged and have their borders
corrected almost every year, with no machine-readable list of the changes. Provinces whose territory changed after
1 January of a year are left out of that year ('no data'): on 1 January 2019 Leerdam and Zederik (Vijfheerenlanden)
moved from Zuid-Holland to Utrecht (CBS 70739ned), so both provinces are 'no data' for 2016.
Each province code (PVxx) is matched to its NUTS 2 region with the newest year of the base source: the published
province row must equal exactly, in every category, the sum of the province's municipalities by the Eurostat LAU 2024
- NUTS 2024 correspondence (checked; a province with no exact match stops the transform). The provinces must also
add up to the published national row in every older year.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402
import transform_cbs_netherlands as base  # noqa: E402
import transform_cbs_netherlands_timeline_older as older  # noqa: E402

SOURCE_ID = "nederland/cbs_statline_timeline"
RAW = schema.RAW_DIR / "nederland" / "cbs_statline_timeline"
STEM = "nederland_cbs_statline_timeline"
VARIABLE = "citizenship_country"
# province border changes: {date (1 January of that year): provinces whose territory changed} (CBS 70739ned)
PROVINCE_CHANGES = {2019: {"PV26", "PV28"}}   # Utrecht, Zuid-Holland: Vijfheerenlanden (Leerdam, Zederik)


def values(rows: list[dict]) -> dict[str, dict[str, float]]:
    """{region code: {category code: value}} (None values left out)."""
    out: dict[str, dict[str, float]] = {}
    for r in rows:
        if r[base.VALUE] is not None:
            out.setdefault(r["RegioS"].strip(), {})[r["Nationaliteit"].strip()] = float(r[base.VALUE])
    return out


def province_nuts2() -> dict[str, str]:
    """{PVxx: NUTS 2 code}, from the newest year: province row == sum of its municipalities, in every category."""
    vals = values(base.load("85644NED.data"))
    lau = base.municipalities()
    gm = pd.DataFrame({k: v for k, v in vals.items() if k.startswith("GM")}).T.fillna(0.0)
    n2 = gm.groupby(lau.loc[gm.index, "nuts3"].str[:4]).sum()
    out = {}
    for pv in (k for k in vals if k.startswith("PV")):
        s = pd.Series(vals[pv]).reindex(n2.columns).fillna(0.0)
        match = [code for code, row in n2.iterrows() if (row - s).abs().max() < 0.5]
        if len(match) != 1:
            raise ValueError(f"{pv}: no single exact NUTS 2 match ({match})")
        out[pv] = match[0]
    if sorted(out.values()) != sorted(n2.index):
        raise ValueError("provinces do not cover the NUTS 2 regions one to one")
    return out


def transform() -> tuple[pd.DataFrame, dict]:
    pv2 = province_nuts2()
    covered = older.regions_with_data(VARIABLE)   # {year: region_ids with data in the older source}
    nl, en = base.names(base.NAT)
    cat = pd.read_csv(schema.BOUNDARIES_DIR / "NUTS2024.regions.csv", dtype=str, keep_default_na=False)
    rows, labels = [], {}
    for path in sorted(RAW.glob("85644NED.*.data.json")):
        year = int(path.name.split(".")[1])
        raw = json.loads(path.read_text(encoding="utf-8"))
        if {r["Perioden"][:4] for r in raw} != {str(year)}:
            raise ValueError(f"{path.name}: periods")
        vals = values(raw)
        codes = {it["Key"] for it in base.load("85644NED.Nationaliteit")}
        regs = {}
        for reg, v in vals.items():
            full = {k: v.get(k, 0.0) for k in codes}
            regs[reg] = base.leaves(base.NAT, full)
        frame = pd.DataFrame(regs).T.fillna(0.0)
        provs = frame.loc[list(pv2)]
        if (provs.sum() - frame.loc["NL01"]).abs().max() > 0.5:
            raise ValueError(f"{year}: provinces do not add up to the Netherlands")
        changed = set().union(*[pvs for y, pvs in PROVINCE_CHANGES.items() if y > year])
        levels = [("NUTS0", {"NL": frame.loc["NL01"]}),
                  ("NUTS2", {pv2[p]: provs.loc[p] for p in pv2 if p.strip() not in changed})]
        levels = [(level, {r: s for r, s in series.items() if r not in covered.get(year, set())})
                  for level, series in levels]
        levels = [(level, series) for level, series in levels if series]
        print(year, "kept (not in the older source):", sorted(r for _lv, sr in levels for r in sr))
        for level, series in levels:
            for rid, s in series.items():
                s = s[s > 0]
                tot = s.sum()
                for code, v in s.items():
                    labels.setdefault(VARIABLE, {})[nl[code]] = en[code]
                    rows.append(dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year,
                                     layer=base.LAYER, variable=VARIABLE, category=nl[code], value=v, share=v / tot,
                                     source_id=SOURCE_ID))
            rows += [dict(region_id=rid, level=level, boundary_version="NUTS2024", year=year, layer=base.LAYER,
                          variable=VARIABLE, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in cat.loc[cat["level"] == level, "region_id"] if rid not in series]
        print(year, len(frame.columns), "categories; Netherlands", int(frame.loc["NL01"].sum()))
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=schema.PROCESSED_DIR)
    args = ap.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    df, labels = transform()
    out = args.out_dir / f"{STEM}.parquet"
    if (df["category"] == schema.NO_DATA_CATEGORY).all():
        for f in (out, args.out_dir / f"{STEM}.labels_en.json"):
            f.unlink(missing_ok=True)
        print("nothing left that", older.SOURCE_ID, "does not cover: no file written")
        return 0
    df.to_parquet(out, index=False)
    (args.out_dir / f"{STEM}.labels_en.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(out, len(df), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
