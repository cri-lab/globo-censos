"""Netherlands, CBS StatLine 1 January 2000-2023 (timeline, QUESTIONS.md Q84, Q108.4, Q125): national totals, exact sums
of municipalities for the provinces and 2024 municipalities, and the boundary-change groups."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_cbs_netherlands_timeline_older as t  # noqa: E402

pytestmark = pytest.mark.skipif(not (t.RAW / "70739ned.RegioS.json").is_file(),
                                reason="CBS older timeline files not downloaded")

# Published population of the Netherlands on 1 January (NL01, total of each table; all tables of a year agree).
NATIONAL = {2000: 15_863_950, 2001: 15_987_075, 2006: 16_334_210, 2011: 16_655_799, 2016: 16_979_120, 2021: 17_475_415}
# Years per variable: every year each table publishes from 2000 (84727NED ends in 2022, 70648ned in 2023, 37713 in 2020).
YEARS = {"citizenship_country": set(range(2000, 2023)), "country_of_birth": set(range(2000, 2024)),
         "country_of_origin": set(range(2000, 2021))}
# Vijfheerenlanden (2019) moved Leerdam and Zederik from Zuid-Holland to Utrecht: before 2019 the 2024 provinces of
# Utrecht (NL35) and Zuid-Holland (NL36), when built, differ from the province rows published that year.
MOVED = {"NL35", "NL36"}


def published_national(variable: str, year: int) -> int:
    spec = t.SPECS[variable]
    rows = json.loads((t.RAW / f"{spec['table']}.{year}.data.json").read_text(encoding="utf-8"))
    return next(round(r[spec["col"]]) for r in rows if r["RegioS"].strip() == "NL01" and r[spec["dim"]] == spec["total"])


@pytest.fixture(scope="module")
def result():
    return t.transform()


def test_national_total_per_year(result):
    df, _ = result
    d = df[(df["level"] == "NUTS0") & (df["category"] != schema.NO_DATA_CATEGORY)]
    assert set(d["region_id"]) == {"NL"}
    for (variable, year), g in d.groupby(["variable", "year"]):
        assert round(g["value"].sum()) == published_national(variable, year), (variable, year)
        if year in NATIONAL:
            assert round(g["value"].sum()) == NATIONAL[year], (variable, year)
        assert abs(g["share"].sum() - 1) < 1e-9


def test_provinces_equal_published_rows(result):
    """Every NUTS 2 region built from municipality groups equals a published province row of that year, except
    Utrecht (NL35) and Zuid-Holland (NL36) before 2019 (Vijfheerenlanden, see MOVED)."""
    df, _ = result
    d = df[(df["level"] == "NUTS2") & (df["category"] != schema.NO_DATA_CATEGORY)
           & (df["variable"] == "citizenship_country")]
    assert len(d) > 0
    for year, g in d.groupby("year"):
        rows = json.loads((t.RAW / f"84727NED.{year}.data.json").read_text(encoding="utf-8"))
        published = {r["Bevolking_1"] for r in rows if r["RegioS"].startswith("PV") and r["Nationaliteit"] == "T001059"}
        for rid, gg in g.groupby("region_id"):
            assert ((round(gg["value"].sum()) in published) or (year < 2019 and rid in MOVED)
                    or (year < 2002 and rid == "NL32")), (year, rid)   # Loosdrecht (Utrecht) joined Wijdemeren in 2002


def test_years_per_variable(result):
    df, _ = result
    assert {v: set(g["year"]) for v, g in df.groupby("variable")} == YEARS


def test_nationality_categories_same_every_year(result):
    """84727NED: 2016 and 2021 use the leaves of 2001-2011 (one code list for every year)."""
    df, _ = result
    d = df[(df["variable"] == "citizenship_country") & (df["category"] != schema.NO_DATA_CATEGORY)]
    cats = {y: set(g["category"]) for y, g in d[d["level"] == "NUTS0"].groupby("year")}
    assert cats[2016] == cats[2021] == cats[2011]


def test_nationality_municipalities_recent_years(result):
    df, _ = result
    d = df[(df["variable"] == "citizenship_country") & (df["level"] == "LAU")
           & (df["category"] != schema.NO_DATA_CATEGORY)]
    n = d.groupby("year")["region_id"].nunique()
    assert n[2000] < n[2001] < n[2011] < n[2016] < n[2021] <= 342


def test_recent_provinces_equal_published_rows(result):
    """Country of birth 2016 and 2021: NUTS 2 regions built from municipality groups equal published province rows,
    except Utrecht (NL35) and Zuid-Holland (NL36) in 2016: Leerdam and Zederik were in Zuid-Holland until
    they merged into Vijfheerenlanden, Utrecht, in 2019."""
    df, _ = result
    d = df[(df["level"] == "NUTS2") & (df["category"] != schema.NO_DATA_CATEGORY)
           & (df["variable"] == "country_of_birth") & (df["year"] >= 2016)]
    assert set(d["year"]) == set(range(2016, 2024))
    for year, g in d.groupby("year"):
        rows = json.loads((t.RAW / f"70648ned.{year}.data.json").read_text(encoding="utf-8"))
        published = {r["MannenEnVrouwen_1"] for r in rows
                     if r["RegioS"].startswith("PV") and r["Geboorteland"] == "T001175"}
        assert g["region_id"].nunique() >= 10, year
        for rid, gg in g.groupby("region_id"):
            assert (round(gg["value"].sum()) in published) or (year < 2019 and rid in MOVED), (year, rid)


def test_every_region_marked_each_year(result):
    df, _ = result
    lau = df[(df["level"] == "LAU") & df["region_id"].str.startswith("NL_")]
    for (variable, year), g in lau.groupby(["variable", "year"]):
        assert g["region_id"].nunique() == 342
        with_data = g.loc[g["category"] != schema.NO_DATA_CATEGORY, "region_id"].nunique()
        assert 150 < with_data <= 342, (variable, year, with_data)  # 2023: every municipality of LAU 2024
    assert df.duplicated(["region_id", "layer", "variable", "year", "category"]).sum() == 0


def test_change_groups_are_closed():
    """Dated links parsed from 70739ned; merged municipalities form one group with their successor."""
    links = t.change_links()
    assert any(a == "GM0344" and b == "GM0347" and d.year == 2001 for d, a, b, _ in links)  # Utrecht + Vleuten-De Meern
    old = {"GM0545", "GM0707", "GM0620"}  # Leerdam, Zederik, Vianen (2011)
    comps = t.groups(2011, old | {"GM9999"}, {"GM1961", "GM9999"}, [x for x in links if x[1] in old | {"GM1961"}])
    assert any(o == old and n == {"GM1961"} for o, n in comps)  # Vijfheerenlanden (2019)
