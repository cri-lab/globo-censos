"""Ukraine 2001 census (Ukrstat, table "distribution of the population by nationality and mother tongue") ->
common format, by first-level unit (24 oblasts, the Autonomous Republic of Crimea, Kyiv city, Sevastopol).

Files: see data/raw/ukraine/ukrstat_census2001/SOURCE.md (paged HTML, 25 nationalities per page, one set of
pages per territory code `k_t`; 00 = Ukraine: a check of the 27 units and, since 2026-12-10, the line of
Ukraine as one unit, UAADM2017 at the Countries level).

Each table row is a nationality with five figures (permanent population, both sexes, total population):
  total | mother tongue: language of their nationality | Ukrainian | Russian | other language
The first row is "Total population" (all nationalities), then "including: Ukrainian", the other nationalities of
the census list, "other nationality" and "not specified". For Ukrainians the Ukrainian column is "x" (it is their
own language), and likewise Russian for Russians; "-" is zero.

Modes (rule 3: categories as published, gaps never estimated):
  - culture/ethnicity (nationality, «національність»): every nationality row with a non-zero total, labels as
    published in the English edition ("including: " dropped). Checked: the rows add up to "Total population".
  - language/mother_tongue («рідна мова»): the table cross-tabulates mother tongue by nationality, so every
    category is a published cell or a sum of published cells, never a mapping of nationalities to languages:
      "Ukrainian" = Ukrainians whose mother tongue is the language of their nationality + "Total population",
                    Ukrainian column (persons of the other nationalities with Ukrainian mother tongue);
      "Russian"   = likewise with Russians and the Russian column;
      "language of their nationality: <nationality>" = for each other nationality, its own-language cell
                    (e.g. Crimean Tatars whose mother tongue is Crimean Tatar);
      "other language" = "Total population", other-language column;
      "not stated (total minus the published mother tongues)" = the rest of the published total (persons whose
                    mother tongue was not recorded; a difference of official figures, as for Belarus, Q16 = B).
    Checked: "Total population" own-language cell = the sum of the nationalities' own-language cells, and each
    column of the territory rows adds up to the Ukraine row.
  - culture/place_of_birth (table 6.1W, "distribution of the population by place of birth"): persons born in
    the Autonomous Republic of Crimea, each oblast, Kyiv and Sevastopol (as published), each CIS country listed
    under "other countries", "other countries (total minus the listed countries)" = "other countries" minus the
    listed CIS countries (a difference of official figures, as for the mother tongue, Q16 = B), and "place of
    birth not stated": the last row, whose label the English edition leaves blank and the Ukrainian edition
    publishes as «не вказали місце народження» (checked on the Ukrainian pages for Ukraine, same figure).
    Checked: the rows add up to "Total population" and the 27 territories add up to Ukraine.
  - culture/citizenship_country (table 5.3W, "distribution of the population by citizenship and age", column
    "Total"): "citizens of Ukraine", each CIS country listed under "citizens CIS states", "citizens of other
    countries (total minus the CIS states)" = "citizens of other countries" minus "citizens CIS states", "persons
    without citizenship", and "citizenship not stated (total minus the published rows)" = the total minus the
    published rows, only where that difference is positive (17 of the 27 territories). In the other 10 territories
    the published rows exceed the total by 4 to 48 persons (at most about 0.004 % of the population; Ukrstat does
    not explain it): the figures are kept as published, shares over the total population, so their shares add up
    to slightly more than 1 (within the validator's tolerance), and the source note says so (QUESTIONS.md Q72 = A).
    Checked: the CIS countries add up to "citizens CIS states" and the 27 territories add up to Ukraine.
`category` = the English label as published by Ukrstat on its English census site (the table heading
"Rusianian" is written "Russian").

Geography: territory code (KOATUU first two digits) -> ISO 3166-2 code of data/boundaries/UAOBL2017.
Year 2001 (census day 5 December 2001).

Writes data/processed/ukraine_ukrstat_census2001.csv.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

SOURCE_ID = "ukraine/ukrstat_census2001"
RAW = schema.RAW_DIR / "ukraine" / "ukrstat_census2001"
OUT = schema.PROCESSED_DIR / "ukraine_ukrstat_census2001.csv"
BOUNDARY_VERSION = "UAOBL2017"
LEVEL = "oblast"
COUNTRY_VERSION, COUNTRY_LEVEL, COUNTRY_ID = "UAADM2017", "NUTS0", "UA"  # Ukraine as one unit
YEAR = 2001
# Ukrstat territory code (k_t) -> ISO 3166-2 (geoBoundaries shapeISO).
TERRITORY_ISO = {
    "01": "UA-43", "05": "UA-05", "07": "UA-07", "12": "UA-12", "14": "UA-14", "18": "UA-18", "21": "UA-21",
    "23": "UA-23", "26": "UA-26", "32": "UA-32", "35": "UA-35", "44": "UA-09", "46": "UA-46", "48": "UA-48",
    "51": "UA-51", "53": "UA-53", "56": "UA-56", "59": "UA-59", "61": "UA-61", "63": "UA-63", "65": "UA-65",
    "68": "UA-68", "71": "UA-71", "73": "UA-77", "74": "UA-74", "80": "UA-30", "85": "UA-40",
}
TOTAL_ROW = "Total population"
UKRAINIAN_ROW = "Ukrainian"
RUSSIAN_ROW = "Russians"
UKRAINIAN = "Ukrainian"
RUSSIAN = "Russian"
OWN_LANGUAGE = "language of their nationality: {}"
OTHER_LANGUAGE = "other language"
NOT_STATED = "not stated (total minus the published mother tongues)"


BP_TOTAL_ROW = "Total population"
BP_ABROAD_ROW = "other countries"
BP_ABROAD_REST = "other countries (total minus the listed countries)"
BP_NOT_STATED = "place of birth not stated"
BP_NOT_STATED_UK = "не вказали місце народження"


def table_rows(text: str, n_cells: int) -> list[list[str]]:
    """Cells of every table row with `n_cells` cells whose second cell is a figure."""
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, flags=re.S | re.I):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S | re.I)]
        if len(cells) == n_cells and re.fullmatch(r"[\dx-]+", cells[1]):
            out.append(cells)
    return out


def parse_birthplace(code: str, prefix: str = "birthplace") -> list[tuple[str, int]]:
    """[(row label, total)] of table 6.1W for one territory, in published order (all pages)."""
    pages = sorted(RAW.glob(f"{prefix}_{code}_p*.html"))
    if not pages:
        raise FileNotFoundError(f"no {prefix} pages for territory {code}; run pipeline/download_ukrstat_ukraine.py")
    rows, expected = [], None
    for page in pages:
        text = page.read_bytes().decode("cp1251")
        m = re.search(r"<b>\d*</b>(?:&nbsp;|\s)*(?:of|із)(?:&nbsp;|\s)*<b>(\d+)</b>", text)
        if not m:
            raise ValueError(f"{page.name}: not a table page")
        expected = int(m.group(1))
        rows += [(re.sub(r"^.*:\s*", "", c[0]) if prefix != "birthplace" else c[0], cell(c[1]))
                 for c in table_rows(text, 8)]
    if len(pages) != expected:
        raise ValueError(f"territory {code}: {len(pages)} place-of-birth pages saved, {expected} published")
    return rows


def birthplace(code: str, uk00: list[tuple[str, int]] | None = None) -> tuple[int, list[tuple[str, int]]]:
    """(total, partition) of table 6.1W for one territory."""
    rows = parse_birthplace(code)
    labels = [r[0] for r in rows]
    if labels[0] != BP_TOTAL_ROW or labels.count(BP_ABROAD_ROW) != 1 or labels[-1] != "":
        raise ValueError(f"territory {code}: unexpected place-of-birth rows {labels}")
    if uk00 is not None and (uk00[-1][0] != BP_NOT_STATED_UK or uk00[-1][1] != rows[-1][1]):
        raise ValueError(f"the blank last row does not match the Ukrainian edition: {uk00[-1]} vs {rows[-1]}")
    total = rows[0][1]
    a = labels.index(BP_ABROAD_ROW)
    domestic, countries = rows[1:a], rows[a + 1:-1]
    abroad = rows[a][1]
    rest = abroad - sum(v for _, v in countries)
    if rest < 0:
        raise ValueError(f"territory {code}: listed countries exceed 'other countries'")
    items = [*domestic, *countries, (BP_ABROAD_REST, rest), (BP_NOT_STATED, rows[-1][1])]
    if sum(v for _, v in items) != total:
        raise ValueError(f"territory {code}: place-of-birth rows do not add up to the total")
    return total, items


CZ_TOTAL_ROW = "Total population"
CZ_UKRAINE_ROW = "citizens of Ukraine"
CZ_OTHER_ROW = "citizens of other countries"
CZ_CIS_ROW = "citizens CIS states"
CZ_STATELESS_ROW = "persons without citizenship"
CZ_OTHER_REST = "citizens of other countries (total minus the CIS states)"
CZ_NOT_STATED = "citizenship not stated (total minus the published rows)"


def parse_citizenship(code: str) -> list[tuple[str, int]]:
    """[(row label, total)] of table 5.3W for one territory, in published order ("including:"/"of which:" dropped)."""
    pages = sorted(RAW.glob(f"citizenship_{code}_p*.html"))
    if not pages:
        raise FileNotFoundError(f"no citizenship pages for territory {code}; run pipeline/download_ukrstat_ukraine.py")
    rows, expected = [], None
    for page in pages:
        text = page.read_bytes().decode("cp1251")
        m = re.search(r"<b>\d*</b>(?:&nbsp;|\s)*(?:of|із|из)(?:&nbsp;|\s)*<b>(\d+)</b>", text)
        if not m:
            raise ValueError(f"{page.name}: not a table page")
        expected = int(m.group(1))
        rows += [(re.sub(r"^(including|of which):\s*", "", c[0]).replace("T otal", "Total"), cell(c[1]))
                 for c in table_rows(text, 11)]
    if len(pages) != expected:
        raise ValueError(f"territory {code}: {len(pages)} citizenship pages saved, {expected} published")
    return rows


def citizenship(code: str) -> tuple[int, list[tuple[str, int]]]:
    """(total, rows) of table 5.3W for one territory (Q72 = A: as published; "not stated" only if positive)."""
    rows = parse_citizenship(code)
    labels = [r[0] for r in rows]
    if labels[:4] != [CZ_TOTAL_ROW, CZ_UKRAINE_ROW, CZ_OTHER_ROW, CZ_CIS_ROW] or labels[-1] != CZ_STATELESS_ROW:
        raise ValueError(f"territory {code}: unexpected citizenship rows {labels}")
    d = dict(rows)
    total, countries = d[CZ_TOTAL_ROW], rows[4:-1]
    if sum(v for _, v in countries) != d[CZ_CIS_ROW]:
        raise ValueError(f"territory {code}: the CIS countries do not add up to 'citizens CIS states'")
    rest = d[CZ_OTHER_ROW] - d[CZ_CIS_ROW]
    if rest < 0:
        raise ValueError(f"territory {code}: 'citizens CIS states' exceed 'citizens of other countries'")
    items = [(CZ_UKRAINE_ROW, d[CZ_UKRAINE_ROW]), *countries, (CZ_OTHER_REST, rest),
             (CZ_STATELESS_ROW, d[CZ_STATELESS_ROW])]
    gap = total - sum(v for _, v in items)
    if gap > 0:
        items.append((CZ_NOT_STATED, gap))
    if gap < -100:
        raise ValueError(f"territory {code}: the citizenship rows exceed the total by {-gap}")
    return total, items


def cell(text: str) -> int | None:
    """Published figure: '-' = 0, 'x' = not applicable (None)."""
    if text == "x":
        return None
    if text == "-":
        return 0
    if not re.fullmatch(r"\d+", text):
        raise ValueError(f"unexpected cell {text!r}")
    return int(text)


def parse_territory(code: str) -> dict[str, list[int | None]]:
    """{row label: [total, own language, Ukrainian, Russian, other]} for one territory, in published order."""
    pages = sorted(RAW.glob(f"nationality_language_{code}_p*.html"))
    if not pages:
        raise FileNotFoundError(f"no pages for territory {code}; run pipeline/download_ukrstat_ukraine.py")
    rows: dict[str, list[int | None]] = {}
    expected = None
    for page in pages:
        text = page.read_bytes().decode("cp1251")
        m = re.search(r"Page\s*<b>\d*</b>.*?<b>(\d+)</b>", text)  # page number blank after the first page
        if not m:
            raise ValueError(f"{page.name}: not a table page")
        expected = int(m.group(1))
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, flags=re.S | re.I):
            cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                     for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S | re.I)]
            if len(cells) != 6 or not re.fullmatch(r"[\dx-]+", cells[1]):
                continue
            label = re.sub(r"^including:\s*", "", cells[0])
            if label in rows:
                raise ValueError(f"territory {code}: duplicate row {label!r}")
            rows[label] = [cell(c) for c in cells[1:]]
    if len(pages) != expected:
        raise ValueError(f"territory {code}: {len(pages)} pages saved, {expected} published")
    if next(iter(rows)) != TOTAL_ROW:
        raise ValueError(f"territory {code}: first row is not {TOTAL_ROW!r}")
    return rows


def check(code: str, rows: dict[str, list[int | None]]) -> None:
    total = rows[TOTAL_ROW]
    nats = {k: v for k, v in rows.items() if k != TOTAL_ROW}
    if sum(v[0] for v in nats.values()) != total[0]:
        raise ValueError(f"territory {code}: nationalities do not add up to the total")
    if sum(v[1] or 0 for v in nats.values()) != total[1]:
        raise ValueError(f"territory {code}: own-language cells do not add up to the total row")
    if rows[UKRAINIAN_ROW][2] is not None or rows[RUSSIAN_ROW][3] is not None:
        raise ValueError(f"territory {code}: expected 'x' in the own-language column of Ukrainians/Russians")
    if sum(total[1:]) > total[0]:
        raise ValueError(f"territory {code}: mother tongues exceed the total")


def mother_tongue(rows: dict[str, list[int | None]]) -> list[tuple[str, int]]:
    total = rows[TOTAL_ROW]
    items = [(UKRAINIAN, rows[UKRAINIAN_ROW][1] + total[2]), (RUSSIAN, rows[RUSSIAN_ROW][1] + total[3])]
    for label, v in rows.items():
        if label not in (TOTAL_ROW, UKRAINIAN_ROW, RUSSIAN_ROW) and v[1]:
            items.append((OWN_LANGUAGE.format(label), v[1]))
    items.append((OTHER_LANGUAGE, total[4]))
    listed = sum(v for _, v in items)
    items.append((NOT_STATED, total[0] - listed))
    return items


def frame(rid: str, layer: str, variable: str, items: list[tuple[str, int]], total: int,
          exact: bool = True, level: str = LEVEL, bv: str = BOUNDARY_VERSION) -> list[dict]:
    if exact and sum(v for _, v in items) != total:
        raise ValueError(f"{rid} {variable}: items do not add up to the total")
    return [{"region_id": rid, "level": level, "boundary_version": bv, "year": YEAR,
             "layer": layer, "variable": variable, "category": cat, "value": float(v),
             "share": v / total, "source_id": SOURCE_ID} for cat, v in items if v > 0]


def main() -> int:
    if not RAW.is_dir():
        print(f"Missing {RAW}; run pipeline/download_ukrstat_ukraine.py first")
        return 1
    ukraine = parse_territory("00")
    check("00", ukraine)
    bp_total, bp_ukraine = birthplace("00", parse_birthplace("00", "birthplace_uk"))
    bp_sums: dict[str, int] = {}
    cz_total_ua, cz_ukraine = citizenship("00")
    cz_sums: dict[str, int] = {}
    cz_over = []
    out, sums = [], None
    for code, rid in TERRITORY_ISO.items():
        bp_tot, bp = birthplace(code)
        if [c for c, _ in bp] != [c for c, _ in bp_ukraine]:
            raise ValueError(f"territory {code}: place-of-birth rows differ from the Ukraine table")
        for c, v in bp:
            bp_sums[c] = bp_sums.get(c, 0) + v
        out += frame(rid, "culture", "place_of_birth", bp, bp_tot)
        cz_tot, cz = citizenship(code)
        for c, v in cz:
            cz_sums[c] = cz_sums.get(c, 0) + v
        cz_sums["@total"] = cz_sums.get("@total", 0) + cz_tot
        if sum(v for _, v in cz) > cz_tot:
            cz_over.append((rid, sum(v for _, v in cz) - cz_tot))
        out += frame(rid, "culture", "citizenship_country", cz, cz_tot, exact=False)
        rows = parse_territory(code)
        check(code, rows)
        if list(rows) != list(ukraine):
            raise ValueError(f"territory {code}: rows differ from the Ukraine table")
        sums = [[(a or 0) + (b or 0) for a, b in zip(sv, rv)] for sv, rv in zip(sums, rows.values())] if sums else \
            [[c or 0 for c in v] for v in rows.values()]
        total = rows[TOTAL_ROW][0]
        nat = [(label, v[0]) for label, v in rows.items() if label != TOTAL_ROW]
        out += frame(rid, "culture", "ethnicity", nat, total)
        out += frame(rid, "language", "mother_tongue", mother_tongue(rows), total)
    if sums != [[c or 0 for c in v] for v in ukraine.values()]:
        raise ValueError("the 27 territories do not add up to the Ukraine table")
    if bp_sums != dict(bp_ukraine) or sum(bp_sums.values()) != bp_total:
        raise ValueError("place of birth: the 27 territories do not add up to the Ukraine table")
    published = [c for c in dict(cz_ukraine) if c != CZ_NOT_STATED]
    if cz_sums["@total"] != cz_total_ua or any(cz_sums.get(c, 0) != dict(cz_ukraine)[c] for c in published):
        raise ValueError("citizenship: the 27 territories do not add up to the Ukraine table")
    print("citizenship: published rows exceed the total in", cz_over)
    # Ukraine as one unit (UAADM2017, the Countries level; user request 2026-12-10): the Ukraine table as published.
    out += frame(COUNTRY_ID, "culture", "place_of_birth", bp_ukraine, bp_total, level=COUNTRY_LEVEL, bv=COUNTRY_VERSION)
    out += frame(COUNTRY_ID, "culture", "citizenship_country", cz_ukraine, cz_total_ua, exact=False,
                 level=COUNTRY_LEVEL, bv=COUNTRY_VERSION)
    ua_total = ukraine[TOTAL_ROW][0]
    out += frame(COUNTRY_ID, "culture", "ethnicity", [(label, v[0]) for label, v in ukraine.items() if label != TOTAL_ROW],
                 ua_total, level=COUNTRY_LEVEL, bv=COUNTRY_VERSION)
    out += frame(COUNTRY_ID, "language", "mother_tongue", mother_tongue(ukraine), ua_total, level=COUNTRY_LEVEL,
                 bv=COUNTRY_VERSION)
    df = pd.DataFrame(out, columns=schema.COLUMNS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Saved: {OUT} ({len(df)} rows, {df['region_id'].nunique()} regions); Ukraine total {ukraine[TOTAL_ROW][0]}")
    ns = df[df["category"] == NOT_STATED]
    print("mother tongue not stated, share min/max:", round(ns["share"].min(), 4), round(ns["share"].max(), 4))
    return 0


if __name__ == "__main__":
    sys.exit(main())
