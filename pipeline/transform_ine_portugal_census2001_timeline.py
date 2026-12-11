"""Portugal, INE Census 2001 definitive results (download_ine_portugal_census2001_timeline.py) -> common format, for
the timeline (QUESTIONS.md Q84).

Reads   data/raw/portugal/ine_census2001_timeline/*.xls
        data/raw/portugal/ine_census2011_timeline/0006351.meta.json (INE's place classification: which municipality
        belongs to which 2002 NUTS III / NUTS II region; checked against the 2001 tables themselves)
Writes  data/processed/portugal_ine_census2001_timeline.parquet and the .labels_en.json sidecar

Censos 2001 (reference date 12 March 2001), tables of the definitive results:
  citizenship_country  6.06 resident population by nationality (all residents)
  country_of_birth     6.07 resident population by naturalidade (country of birth; all residents)
  religion             6.48 resident population aged 15+ by answer to the religion question
`category` = INE's label as published (trailing spaces trimmed). Categories are the leaves of each table: the groups
printed beside their members (GROUPS: Estrangeira, continents, EU, "Mais de uma nacionalidade") are left out and the
leaves are checked to add up exactly to the published total of every region. Religion: the 8 religions plus
"População que não respondeu" (published, part of the total).

Geography: the 2001 tables use the NUTS of 2002 and stop at NUTS II (6.06, 6.07) or NUTS III (6.48); there is no
municipality detail for these variables. Today's regions (NUTS 2024) are unions of the 308 municipalities, which have
not changed since 1998, so a 2002 region is used only where it covers exactly the same municipalities as a 2024
region (municipality -> 2024 NUTS III through the parishes of LAU 2024, as transform_ine_portugal_census2011_timeline):
  NUTS 3: religion (6.48): Minho-Lima = Alto Minho PT111, Cávado PT112, Grande Lisboa PT1A0, Península de
          Setúbal PT1B0, Alentejo Litoral PT1C1, Baixo Alentejo PT1C2, Oeste PT1D1, Lezíria do Tejo PT1D3;
          all tables: Algarve PT150, Açores PT200, Madeira PT300 (NUTS II = NUTS III). The other NUTS III were
          redrawn in 2013/2024 -> 'no data'.
  NUTS 2: Norte PT11, Algarve PT15, Açores PT20, Madeira PT30; religion also Grande Lisboa PT1A and Península de
          Setúbal PT1B (NUTS II since 2024, each one NUTS III).
  Historic units (user decision 2026-12-10, "either it covers the whole country or nothing"): every other 2002
  region (old NUTS II Centro, Lisboa, Alentejo; the redrawn NUTS III subregions) goes, as published, on its historic
  unit PT-HIST-<INE code> (boundary version PTHIST, config/historic_units/pt.yaml, written by
  transform_boundaries_portugal_nuts2002.py from the same INE classification: the union of today's NUTS 3 regions or
  LAU 2024 parishes covering exactly its municipalities). The NUTS 2024 regions they cover get 'no data'; the web
  draws the unit instead. Units of a PTHIST level a variable uses but has no figure for get 'no data'.
  Citizenship and country of birth are published by NUTS II only (tables 6.06 / 6.07), so their NUTS 3 level has
  only the regions where NUTS II = NUTS III (Algarve, Açores, Madeira).
  NUTS 0: Portugal (national volume).
The municipalities of each 2002 NUTS III are read from INE's classification and checked against the municipality
rows printed under that region in table 6.06.1 of the 2001 regional volumes (same names, same count). Every other
region of those levels and Portugal's LAU units get 'no data'.

English labels: the English name already used for the same Portuguese category by the other INE Portugal sources in
config/categories.yaml (except untranslated entries and the typos in CONFIG_TYPOS), else EN_LABELS.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd
import xlrd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "portugal/ine_census2001_timeline"
RAW = schema.RAW_DIR / "portugal" / "ine_census2001_timeline"
CLASSIFICATION = schema.RAW_DIR / "portugal" / "ine_census2011_timeline" / "0006351.meta.json"
OUT = schema.PROCESSED_DIR / "portugal_ine_census2001_timeline.parquet"
LABELS_OUT = schema.PROCESSED_DIR / "portugal_ine_census2001_timeline.labels_en.json"
YEAR = 2001
BOUNDARY = "NUTS2024"
HIST = "PTHIST"   # historic units of the 2002 regions (config/historic_units/pt.yaml)
NATIONAL = "portugal_06_populacao.xls"
REGIONAL = ["norte.xls", "centro.xls", "lisboa.xls", "alentejo.xls", "algarve.xls", "acores.xls", "madeira.xls"]
# variable -> (layer, sheet in the regional workbooks, sheet in the national workbook)
TABLES = {"citizenship_country": ("culture", "Q606", "6.06"), "country_of_birth": ("culture", "Q607", "6.07")}
RELIGION = ("Q648", "6.48")
GROUPS = {"Estrangeira", "Europa", "Países da UE", "Outros países europeus", "África", "América", "Ásia", "Oceania",
          "Mais de uma nacionalidade"}
CATEGORIES_FILE = schema.ROOT / "config" / "categories.yaml"
# English labels of the categories that no other INE Portugal source uses (country names: usual English short names).
EN_LABELS = {
    "Portuguesa": "Portuguese", "Alemanha": "Germany", "Áustria": "Austria", "Bélgica": "Belgium",
    "Dinamarca": "Denmark", "Espanha": "Spain", "Finlândia": "Finland", "França": "France", "Grécia": "Greece",
    "Holanda": "Netherlands", "Irlanda": "Ireland", "Itália": "Italy", "Luxemburgo": "Luxembourg",
    "Reino Unido": "United Kingdom", "Suécia": "Sweden", "Bulgária": "Bulgaria", "Noruega": "Norway",
    "Rússia": "Russia", "Suiça": "Switzerland", "Outros": "Other (other European countries)",
    "África do Sul": "South Africa", "Angola": "Angola", "Cabo Verde": "Cape Verde", "Guiné Bissau": "Guinea-Bissau",
    "Moçambique": "Mozambique", "S. Tomé e Príncipe": "São Tomé and Príncipe",
    "Outros países africanos": "Other African countries", "Argentina": "Argentina", "Brasil": "Brazil",
    "Canadá": "Canada", "Estados Unidos da América": "United States", "Venezuela": "Venezuela",
    "Outros países americanos": "Other American countries", "China": "China", "Índia": "India", "Japão": "Japan",
    "Macau": "Macau", "Paquistão": "Pakistan", "Timor Leste": "Timor-Leste",
    "Outros países asiáticos": "Other Asian countries", "Austrália": "Australia",
    "Outros países da Oceania": "Other countries of Oceania", "Outros Territórios": "Other territories",
    "Portuguesa e outra": "Portuguese and other", "Outros casos": "Other cases (more than one nationality)",
    "Apátridas": "Stateless", "População que não respondeu": "No answer", "Católica": "Catholic",
    "Ortodoxa": "Orthodox", "Protestante": "Protestant", "Outra Cristã": "Other Christian", "Judaica": "Jewish",
    "Muçulmana": "Muslim", "Outra não Cristã": "Other non-Christian", "Sem Religião": "No religion",
}
# English names in config/categories.yaml that are typos of INE's English edition (not reused; reported).
CONFIG_TYPOS = {"Reino Unido", "Bulgária"}
# naturalidade: "Portuguesa" / "Estrangeira" mean born in Portugal / abroad
EN_BIRTH = {"Portuguesa": "Portugal"}


def have_raw() -> bool:
    return CLASSIFICATION.is_file() and all((RAW / f).is_file() for f in [NATIONAL] + REGIONAL)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def num(v) -> float:
    if isinstance(v, str):
        v = v.strip()
        return 0.0 if v in ("-", "", "x", "..") else float(v.replace(" ", ""))
    return float(v)


def sheet(path: Path, name: str) -> list[list]:
    s = xlrd.open_workbook(path, on_demand=True).sheet_by_name(name)
    return [s.row_values(r) for r in range(s.nrows)]


def by_category(path: Path, name: str) -> tuple[str, float, dict[str, float]]:
    """6.06 / 6.07: (region name, total, {category: both sexes}) from the 'HM' rows (label in column B, total in D)."""
    rows = [r for r in sheet(path, name) if len(r) > 3 and str(r[2]).strip() == "HM"]
    region, total = str(rows[0][1]).strip(), num(rows[0][3])
    cats = {}
    for r in rows[1:]:
        label = re.sub(r"\s+", " ", str(r[1])).strip()
        if label in cats:
            raise ValueError(f"{path.name} {name}: category {label!r} twice")
        cats[label] = num(r[3])
    return region, total, cats


def religion(path: Path, name: str) -> tuple[list[str], dict[str, tuple[float, list[float]]]]:
    """6.48: (categories, {region name: (total, values)}); columns: zone, Total, no answer, the 8 religions."""
    rows = sheet(path, name)
    (hi,) = [i for i, r in enumerate(rows) if "ZONA GEOGRÁFICA" in str(r[1])]
    head = [str(v).strip() for v in rows[hi]]
    sub = [str(v).strip() for v in rows[hi + 1]]
    if head[2] != "Total" or head[3] != "População que não respondeu" or head[4] != "Religião":
        raise ValueError(f"{path.name} {name}: header {head}")
    cats = [head[3]] + [v for v in sub[4:] if v]
    if len(cats) != 9:
        raise ValueError(f"{path.name} {name}: categories {cats}")
    out = {}
    for r in rows[hi + 2:]:
        if str(r[1]).strip() and not isinstance(r[1], float) and r[2] != "":
            vals = [num(v) for v in r[3:3 + len(cats)]]
            out[str(r[1]).strip()] = (num(r[2]), vals)
    return cats, out


def classification() -> tuple[dict[str, str], dict[str, set[str]], dict[str, str]]:
    """({2002 region name (normalised) -> code}, {2002 region code -> municipality codes}, {municipality code -> name})
    from INE's place classification (hierarchical order: NUTS II, NUTS III, municipalities, parishes)."""
    meta = json.loads(CLASSIFICATION.read_text(encoding="utf-8"))
    cats = sorted((c[k][0] for c in meta[0]["Dimensoes"]["Categoria_Dim"] for k in c if k.startswith("Dim_Num2_")),
                  key=lambda c: int(c["categ_ord"]))
    names, members, munis = {}, {}, {}
    n2 = n3 = None
    for c in cats:
        lv, cid, name = c["categ_nivel"], c["cat_id"], c["categ_dsg"].strip()
        if lv in ("3", "4"):
            if lv == "3":
                n2 = cid
            else:
                n3 = cid
            for alias in (name, name.replace("Região Autónoma", "R. Autónoma")):   # the 2001 tables abbreviate
                names.setdefault(norm(alias), cid)
        elif lv == "5":
            munis[cid] = name
            members.setdefault(n2, set()).add(cid)
            members.setdefault(n3, set()).add(cid)
    return names, members, munis


def check_municipalities(names: dict, members: dict, munis: dict) -> None:
    """The municipalities printed under each NUTS III region in table 6.06.1 of the 2001 volumes must be those of the
    classification (same normalised names), so the 2002 regions are read correctly."""
    by_name = {}
    for code, mname in munis.items():
        for alias in (mname, re.sub(r"\s*\(.*\)$", "", mname)):   # "Lagoa (R.A.A.)": 2001 tables print "Lagoa"
            by_name.setdefault(norm(alias), set()).add(code)
    for f in REGIONAL:
        current, seen = None, {}
        for r in sheet(RAW / f, "Q606_1"):
            label = str(r[1]).strip() if len(r) > 2 else ""
            if not label or not isinstance(r[1], str) or not isinstance(r[2], float):
                continue
            key = norm(label)
            hit = by_name.get(key, set()) & (members[current] - seen[current]) if current else set()
            if len(hit) == 1:                       # a municipality of the current NUTS III region
                seen[current] |= hit
                continue
            code = names.get(key)
            if code is None:
                raise ValueError(f"{f}: {label!r} is neither a region nor a municipality of region {current}")
            children = sorted(c for c in members if len(c) == 3 and c[:2] == code) if len(code) == 2 else [code]
            current = children[0] if len(children) == 1 else None   # NUTS II made of one NUTS III: same rows
            if current:
                seen.setdefault(current, set())
        for region, got in seen.items():
            if got != members[region]:
                raise ValueError(f"{f}: region {region}: municipalities differ from INE's classification "
                                 f"({len(got)} vs {len(members[region])})")
        print(f, "regions checked:", {k: len(v) for k, v in seen.items()})


def nuts2024() -> tuple[dict[str, str], pd.DataFrame]:
    lau = pd.read_csv(schema.BOUNDARIES_DIR / "LAU2024.nuts2024.csv", dtype=str)
    lau = lau[lau["lau_id"].str.startswith("PT_")]
    groups = lau.groupby(lau["lau_id"].str[3:7])["nuts3"].unique()
    if (groups.str.len() != 1).any() or len(groups) != 308:
        raise ValueError("municipalities in several NUTS 3 regions, or not 308")
    cat = pd.concat([pd.read_csv(schema.BOUNDARIES_DIR / f, dtype=str, keep_default_na=False)
                     for f in ("NUTS2024.regions.csv", "LAU2024.regions.csv")])
    return {m: n[0] for m, n in groups.items()}, cat


def match(members: set[str], m_n3: dict[str, str], level: str) -> str | None:
    """2024 region (NUTS2 / NUTS3) covering exactly these municipalities, else None."""
    cut = 4 if level == "NUTS2" else 5
    target = {m_n3[m][:cut] for m in members}
    if len(target) != 1:
        return None
    (rid,) = target
    full = {m for m, n in m_n3.items() if n[:cut] == rid}
    return rid if full == members else None


def known_english() -> dict[str, str]:
    if not CATEGORIES_FILE.is_file():
        return {}
    cfg = yaml.safe_load(CATEGORIES_FILE.read_text(encoding="utf-8")) or {}
    out = {}
    for sid, variables in cfg.items():
        if sid.startswith("portugal/") and sid != SOURCE_ID:
            for entries in (variables or {}).values():
                for e in entries or []:
                    if e.get("en") and e.get("original") and e["en"] != e["original"]:   # skip untranslated
                        out.setdefault(e["original"], e["en"])
    return {k: v for k, v in out.items() if k not in CONFIG_TYPOS}


def transform() -> tuple[pd.DataFrame, dict]:
    names, members, munis = classification()
    check_municipalities(names, members, munis)
    m_n3, cat = nuts2024()
    if set(munis) != set(m_n3):
        raise ValueError("classification and LAU 2024 municipalities differ")
    known = known_english()
    rows, labels = [], {}

    hist_cat = pd.read_csv(schema.BOUNDARIES_DIR / f"{HIST}.regions.csv", dtype=str, keep_default_na=False)

    def emit(level: str, rid: str, layer: str, variable: str, cats: dict[str, float], bv: str = BOUNDARY) -> None:
        s = {k: v for k, v in cats.items() if v > 0}
        tot = sum(s.values())
        rows.extend(dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer,
                         variable=variable, category=k, value=float(v), share=v / tot, source_id=SOURCE_ID)
                    for k, v in s.items())

    emitted = set()

    def place(code: str, layer: str, variable: str, cats: dict[str, float]) -> None:
        """Write a 2002 region at every 2024 level whose region covers exactly the same municipalities (e.g. Algarve
        = NUTS 2 PT15 and NUTS 3 PT150; Grande Lisboa = NUTS 3 PT1A0 and NUTS 2 PT1A). A region matching no 2024
        region of its own level goes on its historic unit (PTHIST)."""
        own = "NUTS2" if len(code) == 2 else "NUTS3"
        for level in ("NUTS2", "NUTS3"):
            rid = match(members[code], m_n3, level)
            bv = BOUNDARY
            if rid is None and level == own:
                rid, bv = f"PT-HIST-{code}", HIST
                if not ((hist_cat["region_id"] == rid) & (hist_cat["level"] == level)).any():
                    raise ValueError(f"{code}: no historic unit {rid} at {level} in {HIST}.regions.csv")
            if rid and (variable, rid) not in emitted:
                emitted.add((variable, rid))
                emit(level, rid, layer, variable, cats, bv)

    def leaves(where: str, total: float, cats: dict[str, float]) -> dict[str, float]:
        out = {k: v for k, v in cats.items() if k not in GROUPS}
        if abs(sum(out.values()) - total) > 0:
            raise ValueError(f"{where}: categories add up to {sum(out.values())}, total {total}")
        return out

    for variable, (layer, rsheet, nsheet) in TABLES.items():
        region, total, cats = by_category(RAW / NATIONAL, nsheet)
        if region != "Portugal":
            raise ValueError(f"{variable}: national table starts with {region}")
        nat = leaves(f"{variable} Portugal", total, cats)
        emit("NUTS0", "PT", layer, variable, nat)
        regions_sum = dict.fromkeys(nat, 0.0)
        for f in REGIONAL:
            region, total, cats = by_category(RAW / f, rsheet)
            code = names.get(norm(region)) or names.get(norm(region.replace("R. A.", "Região Autónoma")))
            if code is None or len(code) != 2:
                raise ValueError(f"{f}: region {region!r} not in the classification")
            lv = leaves(f"{variable} {region}", total, cats)
            if set(lv) != set(nat):
                raise ValueError(f"{variable} {region}: categories differ from Portugal's")
            for k, v in lv.items():
                regions_sum[k] += v
            place(code, layer, variable, lv)
        if regions_sum != nat:
            raise ValueError(f"{variable}: regions do not add up to Portugal")
        tr = EN_BIRTH if variable == "country_of_birth" else {}
        labels[variable] = {k: tr.get(k) or known.get(k) or EN_LABELS[k] for k in nat}

    rcats, nat_rel = religion(RAW / NATIONAL, RELIGION[1])
    total, vals = nat_rel["Portugal"]
    if sum(vals) != total:
        raise ValueError("religion: Portugal does not add up")
    emit("NUTS0", "PT", "religion", "religion", dict(zip(rcats, vals)))
    for f in REGIONAL:
        cats_f, table = religion(RAW / f, RELIGION[0])
        if cats_f != rcats:
            raise ValueError(f"{f}: religion categories {cats_f}")
        for region, (total, vals) in table.items():
            if sum(vals) != total:
                raise ValueError(f"religion {f} {region}: categories do not add up to the total")
            code = names.get(norm(region)) or names.get(norm(region.replace("R. A.", "Região Autónoma")))
            if code is None:
                raise ValueError(f"religion {f}: region {region!r} not in the classification")
            if len(code) == 2 and code in nat_rel_codes(names, nat_rel):
                if nat_rel[next(k for k in nat_rel if names.get(norm(k)) == code)][1] != vals:
                    raise ValueError(f"religion {region}: regional and national volumes differ")
            place(code, "religion", "religion", dict(zip(rcats, vals)))
    labels["religion"] = {k: known.get(k) or EN_LABELS[k] for k in rcats}

    have = {(r["variable"], r["level"], r["region_id"]) for r in rows}
    for variable, layer in (("citizenship_country", "culture"), ("country_of_birth", "culture"),
                            ("religion", "religion")):
        for level, bv in (("NUTS0", BOUNDARY), ("NUTS2", BOUNDARY), ("NUTS3", BOUNDARY), ("LAU", "LAU2024")):
            ids = cat.loc[(cat["boundary_version"] == bv) & (cat["level"] == level), "region_id"]
            rows += [dict(region_id=rid, level=level, boundary_version=bv, year=YEAR, layer=layer, variable=variable,
                          category=schema.NO_DATA_CATEGORY, value=None, share=None, source_id=SOURCE_ID)
                     for rid in ids if (variable, level, rid) not in have]
        for level in sorted({r["level"] for r in rows if r["variable"] == variable and r["boundary_version"] == HIST}):
            ids = hist_cat.loc[hist_cat["level"] == level, "region_id"]
            rows += [dict(region_id=rid, level=level, boundary_version=HIST, year=YEAR, layer=layer,
                          variable=variable, category=schema.NO_DATA_CATEGORY, value=None, share=None,
                          source_id=SOURCE_ID)
                     for rid in ids if (variable, level, rid) not in have]
    return schema.coerce(pd.DataFrame(rows, columns=schema.COLUMNS)), labels


def nat_rel_codes(names: dict, nat_rel: dict) -> set[str]:
    return {names.get(norm(k)) for k in nat_rel} - {None}


def main() -> int:
    df, labels = transform()
    df.to_parquet(OUT, index=False)
    LABELS_OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    print(OUT, len(df), "rows;", d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"])
          .size().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
