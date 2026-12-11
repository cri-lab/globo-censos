"""Germany, Zensus 2011 (reference day 9 May 2011) by area -> common format, for the timeline (QUESTIONS.md Q84).

Reads   data/raw/deutschland/zensus2011_timeline/*.zip   (download_destatis_germany_zensus2011_timeline.py)
Writes  data/processed/deutschland_zensus2011_timeline.parquet and the .labels_en.json sidecar (Parquet: about
        half a million rows with the 'no data' rows of the whole LAU 2024 catalogue, 55 MB as CSV)

Variables (categories exactly as published, German; English labels from the database's English edition):
  religion                1000A-1018 Religion (membership of a public-law religious body: Roman Catholic Church,
                          Protestant Church, "Sonstige, keine, ohne Angabe"), Zensus 2011 on the territory of
                          15 May 2022.
  citizenship_group       1000A-1020 Staatsangehörigkeit (Gruppen): Deutschland, EU27-Land (EU_2020), Sonstiges
                          Europa, Sonstige Welt, Sonstige; Zensus 2011 on the territory of 15 May 2022.
  country_of_birth_group  1000A-1014 Geburtsland (Gruppen), same groups; Zensus 2011 on the territory of 15 May 2022.
  citizenship_country     1000X-1019 Staatsangehörigkeit (Länder): every citizenship; territory of 9 May 2011.
  country_of_birth        1000X-1012 Geburtsländer: every country of birth; territory of 9 May 2011.

Levels (nothing is split or estimated):
  NUTS0  the published "Deutschland" row (it includes members of the armed forces, police and foreign service
         working abroad and their families, who are in no Land).
  NUTS3  Kreise. Territory of 15 May 2022 (1000A): every Kreis = one NUTS 3 2024 region (through the Eurostat
         LAU 2024 - NUTS 2024 correspondence, checked 1:1). Territory of 9 May 2011 (1000X): each 2011 Kreis goes
         where pipeline/build_germany_historic_units.py places the Kreise of 9 May 2011
         (data/boundaries/sources/de_hist_kreise.csv, user decision 2026-12-10, hybrid rule): on today's NUTS 3
         region when it holds the same people ('same'), or all but less than 1 % of them ('small', territory note in
         config/territory_notes/de.yaml; measured with the Gemeindeverzeichnis of 31 Dec 2010 and the populations
         of the pieces moved published in the Destatis territorial change files); otherwise on a historic unit of
         version DEHIST (the Kreise of Mecklenburg-Vorpommern before the reform of 4 Sep 2011, Göttingen and
         Osterode am Harz before 2016, Eisenach and the Wartburgkreis before 2021, the Thuringian Kreise changed by
         the 2019-2024 municipality mergers, Cochem-Zell / Rhein-Hunsrück-Kreis...). Every DEHIST NUTS 3 unit not
         used gets 'no data'.
  NUTS2  sums of their NUTS 3 regions; for the 2011-territory variables, sums of the 2011 Kreise whose people lie
         mostly in the NUTS 2 region, used when the people living in parts since moved across its boundary are
         under 1 % (data/boundaries/sources/de_hist_nuts2.csv; territory note when not 0).
  LAU    (1000A variables only) every 2022 municipality whose key still exists in LAU 2024 (8-digit AGS = the
         12-digit regional key without the Verband digits; LAU code DE_<AGS>), as in
         transform_destatis_zensus_religion.py. Municipalities merged since 2022, new merged municipalities and the
         unincorporated areas of LAU 2024 get 'no data'.
Every other region of the NUTS 2024 / LAU 2024 catalogues gets an explicit 'no data' row for each variable used at
that level.

Confidentiality: the database uses the cell-key method, so the published items of a region do not add up exactly
to its published (unperturbed) total. Each partition is checked against the total (|items - total| <= max(30,
0.5 %)); shares are of the sum of the published items, as in transform_destatis_zensus_religion.py. "-" (exactly
zero or adjusted to zero) is 0. A secret cell ("." or "/") would leave its region's total minus the published items
as "Not published (confidential)" (none occurs in the 2026-12-02 download). The subtotal "Ausland und Sonstige" of
the group tables is checked against its groups the same way.
"""
from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "deutschland/zensus2011_timeline"
RAW = schema.RAW_DIR / "deutschland" / "zensus2011_timeline"
OUT = schema.PROCESSED_DIR / "deutschland_zensus2011_timeline.parquet"   # ~0.5 M rows: Parquet, not CSV
LABELS_OUT = schema.PROCESSED_DIR / "deutschland_zensus2011_timeline.labels_en.json"
YEAR = 2011
STAG = "2011-05-09"
VERSION, LAU_VERSION, HIST_VERSION = "NUTS2024", "LAU2024", "DEHIST"
HIST_KREISE = schema.BOUNDARIES_DIR / "sources" / "de_hist_kreise.csv"   # build_germany_historic_units.py
HIST_NUTS2 = schema.BOUNDARIES_DIR / "sources" / "de_hist_nuts2.csv"
SMALL = 0.01
# variable: (layer, table, leaf variable code, regional variables (Kreise[, Gemeinden]), subtotal variable or None)
VARIABLES = {
    "religion": ("religion", "1000A-1018", "RELZG2", ("GEOLK4", "GEOGM4"), None),
    "citizenship_group": ("culture", "1000A-1020", "STAGR2", ("GEOLK4", "GEOGM4"), "STAZG1"),
    "country_of_birth_group": ("culture", "1000A-1014", "GBTLD6", ("GEOLK4", "GEOGM4"), "GBTLD3"),
    "citizenship_country": ("culture", "1000X-1019", "STALD1", ("GEOLK1",), None),
    "country_of_birth": ("culture", "1000X-1012", "GBTLD1", ("GEOLK1",), None),
}
POPULATION = ("1000A-1018", "GEOLK4")   # official 2011 population of the 2022 Kreise (matching of 2011 Kreise)
SECRET = {".", "/"}
SUBTOTAL_ABROAD = "AUSLAND"
# English labels of the religion categories as in transform_destatis_zensus_religion.py (same published categories;
# the database's English edition shortens them).
EN_RELIGION = {"Römisch-katholische Kirche (öffentlich-rechtlich)": "Roman Catholic Church (public-law)",
               "Evangelische Kirche (öffentlich-rechtlich)": "Protestant Church (public-law)",
               "Sonstige, keine, ohne Angabe": "Other, none, not stated"}
# English labels of the database's English edition that are outdated, drop part of the published German label,
# use a politically loaded form the German label does not have, or are mis-capitalised: replaced by the plain
# translation of the published German label (QUESTIONS.md, see the integration notes).
EN_OVERRIDE = {
    "Nordmazedonien (bis 2019: Mazedonien)": "North Macedonia (until 2019: Macedonia)",  # en: "Macedonia, the Former Yugoslav Republic of"
    "Serbien (einschließlich Kosovo)": "Serbia (including Kosovo)",                    # en: "Serbia"
    "Taiwan": "Taiwan",                                                                # en: "Taiwan, Province of China"
    "Eswatini": "Eswatini",                                                            # en: "Swaziland"
    "Côte d'Ivoire": "Côte d'Ivoire",                                                  # en: "Côte D'Ivoire"
    "Korea, Demokratische Volksrepublik": "Korea, Democratic People's Republic of",    # en: "...People'S..."
    "Laos": "Lao People's Democratic Republic",                                        # en: "...People'S..."
}


def have_raw() -> bool:
    return all((RAW / f"{t}_{rv}.zip").is_file() and (RAW / f"{t}_GEOBL1_en.zip").is_file()
               for _, t, _, rvs, _ in VARIABLES.values() for rv in rvs) and (RAW / "SOURCE.md").is_file()


def read_flat(name: str) -> pd.DataFrame:
    """Count rows of a downloaded flat CSV (ZIP as saved by the download script)."""
    with zipfile.ZipFile(RAW / f"{name}.zip") as z:
        (member,) = z.namelist()
        df = pd.read_csv(io.BytesIO(z.read(member)), sep=";", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if set(df["time"]) != {STAG}:
        raise ValueError(f"{name}: reference days {sorted(set(df['time']))}")
    df = df[df["value_unit"].isin(["Anzahl", "number"])]
    return df.rename(columns={"1_variable_code": "regvar", "1_variable_attribute_code": "key",
                              "2_variable_code": "var", "2_variable_attribute_code": "code",
                              "2_variable_attribute_label": "label"})[["regvar", "key", "var", "code", "label", "value"]]


def _num(v: str) -> float | None:
    """Published count; None for a secret cell."""
    if v in SECRET:
        return None
    if v == "-":
        return 0.0
    if not v.isdigit():
        raise ValueError(f"unexpected cell {v!r}")
    return float(v)


def _tolerance(total: float) -> float:
    return max(30.0, 0.005 * total)


def partitions(df: pd.DataFrame, leaf: str, subtotal: str | None, name: str) -> dict:
    """{(regvar, key): ({category: count}, published total)} for every region of a downloaded table."""
    out = {}
    for (regvar, key), g in df.groupby(["regvar", "key"]):
        tot = g[g["code"] == ""]
        if len(tot) != 1:
            raise ValueError(f"{name} {key}: {len(tot)} total rows")
        total = _num(tot["value"].iloc[0])
        leaves = g[(g["var"] == leaf) & (g["code"] != "")]
        if leaves["label"].duplicated().any():
            raise ValueError(f"{name} {key}: duplicated categories")
        vals = {lab: _num(v) for lab, v in zip(leaves["label"], leaves["value"])}
        published = sum(v for v in vals.values() if v is not None)
        if any(v is None for v in vals.values()):
            rest = total - published
            if rest <= _tolerance(total):
                raise ValueError(f"{name} {key}: secret cells but total - items = {rest}")
            vals = {k: v for k, v in vals.items() if v is not None}
            vals[schema.NOT_PUBLISHED_CONFIDENTIAL] = rest
        elif abs(published - total) > _tolerance(total):
            raise ValueError(f"{name} {key}: items {published} != total {total}")
        if subtotal is not None:
            sub = g[(g["var"] == subtotal) & (g["code"] == SUBTOTAL_ABROAD)]
            germany = g[(g["var"] == leaf) & (g["code"] == "LAND000")]
            abroad = published - germany["value"].map(_num).sum()
            if len(sub) != 1 or len(germany) != 1 or abs(_num(sub["value"].iloc[0]) - abroad) > _tolerance(total):
                raise ValueError(f"{name} {key}: groups do not add up to '{SUBTOTAL_ABROAD}'")
        out[(regvar, key)] = ({k: v for k, v in vals.items() if v > 0}, total)
    return out


def labels_for(table: str, leaf: str, de_rows: pd.DataFrame) -> dict:
    """{German label: English label} of a table's categories, matched by category code with the English edition."""
    en = read_flat(f"{table}_GEOBL1_en")
    en = en[(en["var"] == leaf) & (en["code"] != "")].drop_duplicates("code").set_index("code")["label"]
    de = de_rows[(de_rows["var"] == leaf) & (de_rows["code"] != "")].drop_duplicates("code").set_index("code")["label"]
    missing = set(de.index) - set(en.index)
    if missing:
        raise ValueError(f"{table}: no English label for {sorted(missing)}")
    return {d: EN_OVERRIDE.get(d, en[c].strip()) for c, d in de.items()}


def kreis_to_nuts3() -> pd.Series:
    corr = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    corr = corr[corr["lau_id"].str.startswith("DE_")]
    k = corr.assign(k=corr["lau_id"].str[3:8]).drop_duplicates(["k", "nuts3"])
    if k["k"].duplicated().any() or k["nuts3"].duplicated().any():
        raise ValueError("Kreise and NUTS 3 2024 regions are not 1:1")
    return k.set_index("k")["nuts3"]


def transform() -> tuple[pd.DataFrame, dict]:
    k2n = kreis_to_nuts3()
    lau_ids = set(pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)["lau_id"])
    pop22 = partitions(read_flat("_".join(POPULATION)), VARIABLES["religion"][2], None, "_".join(POPULATION))
    pop22 = {key: total for (rv, key), (_, total) in pop22.items() if rv == POPULATION[1]}
    if set(pop22) != set(k2n.index):
        raise ValueError(f"Kreise of 2022 vs NUTS 3 2024: {sorted(set(pop22) ^ set(k2n.index))}")

    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in (f"{VERSION}.regions.csv", f"{LAU_VERSION}.regions.csv", f"{HIST_VERSION}.regions.csv")])
    hist = pd.read_csv(HIST_KREISE, dtype={"kreis": str})
    hist = hist[hist["year"] == YEAR].set_index("kreis")
    hn2 = pd.read_csv(HIST_NUTS2)
    hn2 = hn2[hn2["year"] == YEAR]
    n2_ok = set(hn2.loc[hn2["people_off"] < SMALL * hn2["people"], "nuts2"])
    rows, labels, report = [], {}, {}

    def emit(level: str, bv: str, layer: str, variable: str, series: dict) -> None:
        for rid, vals in series.items():
            tot = sum(vals.values())
            rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer,
                             variable=variable, category=c, value=v, share=v / tot, source_id=SOURCE_ID)
                        for c, v in vals.items())
        rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                         category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                    for rid in cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
                    if rid not in series)
        report.setdefault(variable, {})[level if bv != HIST_VERSION else f"{level} {bv}"] = len(series)

    for variable, (layer, table, leaf, regvars, subtotal) in VARIABLES.items():
        kreis_rv = regvars[0]
        frames = {rv: read_flat(f"{table}_{rv}") for rv in regvars}
        parts = {}
        for rv, df in frames.items():
            parts.update(partitions(df, leaf, subtotal, f"{table}_{rv}"))
        labels[variable] = EN_RELIGION if variable == "religion" else labels_for(table, leaf, frames[kreis_rv])
        unknown = {c for vals, _ in parts.values() for c in vals} - set(labels[variable]) \
            - {schema.NOT_PUBLISHED_CONFIDENTIAL}
        if unknown:
            raise ValueError(f"{variable}: categories without English label {sorted(unknown)}")
        germany = {k: v for k, v in parts.items() if k[0] == "GEODL1"}
        if list(germany) != [("GEODL1", "DG")] or any(set(df["key"][df["regvar"] == "GEODL1"]) != {"DG"}
                                                       for df in frames.values()):
            raise ValueError(f"{table}: unexpected Germany rows")
        n0 = {"DE": germany[("GEODL1", "DG")][0]}

        kreise = {key: p for (rv, key), p in parts.items() if rv == kreis_rv}
        if kreis_rv == "GEOLK4":
            if set(kreise) != set(k2n.index):
                raise ValueError(f"{table}: Kreise {sorted(set(kreise) ^ set(k2n.index))}")
            used = set(kreise)
        hist_n3: dict = {}
        if kreis_rv == "GEOLK4":
            n3 = {k2n[key]: kreise[key][0] for key in sorted(used)}
            n2_of = {k: k2n[k][:4] for k in used}
            complete_n2 = {n for n in {k2n[k][:4] for k in used} if set(k2n[k2n.str[:4] == n].index) <= used}
        else:   # 2011 territory: placed by build_germany_historic_units.py
            if set(kreise) != set(hist.index):
                raise ValueError(f"{table}: Kreise of 2011 differ from {HIST_KREISE.name}: "
                                 f"{sorted(set(kreise) ^ set(hist.index))}")
            used = set(kreise)
            n3 = {hist.at[k, "region_id"]: kreise[k][0] for k in sorted(used) if hist.at[k, "kind"] != "hist"}
            hist_n3 = {hist.at[k, "region_id"]: kreise[k][0] for k in sorted(used) if hist.at[k, "kind"] == "hist"}
            if len(n3) + len(hist_n3) != len(used):
                raise ValueError(f"{table}: two 2011 Kreise on one region")
            n2_of = {k: hist.at[k, "nuts2"] for k in used}
            complete_n2 = n2_ok
        dropped = sorted(set(k2n.values) - set(n3))
        n2: dict = {}
        for k in sorted(used):
            if n2_of[k] not in complete_n2:
                continue
            acc = n2.setdefault(n2_of[k], {})
            for c, v in kreise[k][0].items():
                acc[c] = acc.get(c, 0.0) + v

        emit("NUTS0", VERSION, layer, variable, n0)
        emit("NUTS2", VERSION, layer, variable, n2)
        emit("NUTS3", VERSION, layer, variable, n3)
        if kreis_rv != "GEOLK4":
            emit("NUTS3", HIST_VERSION, layer, variable, hist_n3)
        if len(regvars) > 1:
            gem = {key: p[0] for (rv, key), p in parts.items() if rv == regvars[1]}
            lau = {f"DE_{key[:5]}{key[9:12]}": vals for key, vals in gem.items()}
            if len(lau) != len(gem):
                raise ValueError(f"{table}: two municipalities with one AGS")
            emit("LAU", LAU_VERSION, layer, variable, {k: v for k, v in lau.items() if k in lau_ids})
        report[variable]["dropped Kreise"] = dropped
    df = schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))
    transform.report = report   # type: ignore[attr-defined]
    return df, {v: dict(sorted(lab.items())) for v, lab in labels.items()}


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(OUT, len(df), "rows")
    for variable, rep in transform.report.items():   # type: ignore[attr-defined]
        print(" ", variable, {k: v if not isinstance(v, list) else f"{len(v)}: {' '.join(v)}" for k, v in rep.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
