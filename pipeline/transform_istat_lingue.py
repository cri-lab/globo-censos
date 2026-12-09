r"""ISTAT language report 2024 (tables 3 and 10) -> language mode of Italy, NUTS 2 and NUTS 0.

Reads   data/raw/italia/istat_lingue2024/Tavole_Report_lingue-e-dialetti.xlsx  (download_istat_lingue.py)
Writes  data/processed/europa_istat_lingue2024.csv + .labels_en.json

- `language_at_home` (Tavola 3, "In famiglia": language usually spoken in the family), the main variable.
- `mother_tongue` (Tavola 10, "Lingua madre"), a variant.
Share = published percentage / 100; value = published thousands × 1000. Survey estimates for persons aged 6+. The
remainder to 100 % (non-response, not published) is the category "Not stated (100 % minus the published shares)",
without a count. Regions are matched to the NUTS 2024 catalog by name (the 21 NUTS 2 regions, Trentino-Alto Adige
split into its two autonomous provinces); Italy = NUTS 0 "IT"; the other NUTS 0 and NUTS 2 regions `no data`.
"""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

XLSX = schema.RAW_DIR / "italia" / "istat_lingue2024" / "Tavole_Report_lingue-e-dialetti.xlsx"
OUT = schema.PROCESSED_DIR / "europa_istat_lingue2024.csv"
SOURCE_ID = "italia/istat_lingue2024"
YEAR, BV = 2024, "NUTS2024"
REMAINDER = "Not stated (100 % minus the published shares)"
TABLES = {  # variable -> (sheet, number of categories read from the first data columns)
    "language_at_home": ("tav3", 4),
    "mother_tongue": ("tav10", 2),
}
LABELS_EN = {
    "Solo o prevalentemente italiano": "Only or mainly Italian",
    "Solo o prevalentemente dialetto": "Only or mainly dialect",
    "Sia italiano che dialetto": "Both Italian and dialect",
    "Altra lingua": "Other language",
    "Italiano": "Italian",
    REMAINDER: REMAINDER,
}
# Published row label -> catalog name, where they differ.
ALIASES = {"Bolzano/Bozen": "Provincia Autonoma di Bolzano/Bozen", "Trento": "Provincia Autonoma di Trento",
           "Italia": "Italia", "Totale": "Italia"}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).replace("’", "'")).encode("ascii", "ignore").decode()
    return " ".join(s.lower().split())


def read(sheet: str, ncat: int) -> pd.DataFrame:
    d = pd.read_excel(XLSX, sheet, header=None).dropna(how="all", axis=1)
    d = d.dropna(how="all").reset_index(drop=True)
    head = next(i for i in range(len(d)) if str(d.iat[i, 0]).strip() == "REGIONE")
    cats_row = d.iloc[head - 1, 1:1 + ncat].tolist()
    cats = [" ".join(str(c).split()) for c in cats_row]
    rows = d.iloc[head + 1:]
    rows = rows[rows.iloc[:, 1].apply(lambda v: isinstance(v, (int, float)) and not pd.isna(v))]
    out = rows.iloc[:, :1 + ncat].copy()
    out.columns = ["name"] + cats
    out["name"] = out["name"].astype(str).str.strip()
    return out


def build() -> pd.DataFrame:
    cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{BV}.regions.csv", dtype=str, keep_default_na=False)
    it = cat[cat["region_id"].str.startswith("IT") & cat["level"].isin(["NUTS0", "NUTS2"])]
    by_name = {norm(n): (r, l) for r, l, n in zip(it["region_id"], it["level"], it["name"])}
    rows = []
    for var, (sheet, ncat) in TABLES.items():
        pct, k = read(sheet, ncat), read(f"{sheet} (segue)", ncat)
        cats = list(pct.columns[1:])
        if list(k.columns[1:]) != cats:
            raise ValueError(f"{sheet}: categories differ between % and thousands")
        k = k.set_index("name")
        seen = set()
        for r in pct.itertuples(index=False):
            name = ALIASES.get(r[0], r[0])
            hit = by_name.get(norm(name))
            if hit is None or hit[0] in seen:
                continue  # macro-areas, municipality types, Trentino-Alto Adige as a whole
            seen.add(hit[0])
            rid, level = hit
            total = 0.0
            for c, p in zip(cats, r[1:]):
                v = float(k.at[r[0], c]) * 1000
                rows.append([rid, level, BV, YEAR, "language", var, c, v, float(p) / 100, SOURCE_ID])
                total += float(p)
            rest = round(100 - total, 1)
            if rest < -0.15:
                raise ValueError(f"{sheet} {r[0]}: shares add up to {total}")
            if rest > 0:
                rows.append([rid, level, BV, YEAR, "language", var, REMAINDER, None, rest / 100, SOURCE_ID])
        if len(seen) != 22:
            raise ValueError(f"{sheet}: matched {len(seen)} units, expected 21 NUTS 2 + Italy")
        # Every other NUTS 0 / NUTS 2 region of the catalog: `no data` for this variable.
        for rid, level in zip(cat["region_id"], cat["level"]):
            if level in ("NUTS0", "NUTS2") and rid not in seen:
                rows.append([rid, level, BV, YEAR, "language", var, schema.NO_DATA_CATEGORY, None, None, SOURCE_ID])
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS))


def main() -> int:
    df = build()
    df.to_csv(OUT, index=False)
    labels = {v: {c: LABELS_EN[c] for c in sorted(df.loc[df["variable"] == v, "category"].unique())
                  if c != schema.NO_DATA_CATEGORY}
              for v in TABLES}
    OUT.with_name(OUT.stem + ".labels_en.json").write_text(json.dumps(labels, indent=1, ensure_ascii=False),
                                                         encoding="utf-8")
    print(f"{OUT.name}: {len(df)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
