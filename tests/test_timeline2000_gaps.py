"""First step of the timeline (QUESTIONS.md Q125), second pass over the gaps: Bulgaria 1992 (religion), Montenegro
1991 and North Macedonia 1994 (ethnicity, from the statistical yearbooks), Denmark (country of birth, BEF5) and
Iceland (religion, MAN10001) at 1 January 2000, and Eurostat 1 January 2000 for Hungary, Ireland, Sweden and
Slovenia (citizenship groups) and Slovenia (country of birth)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_dst_denmark_bef5_timeline as dk  # noqa: E402
import transform_eurostat_migr_pop3ctb_y2000_timeline as eub  # noqa: E402
import transform_eurostat_migr_pop_y2000_timeline as euc  # noqa: E402
import transform_hagstofa_iceland_religion_timeline as isl  # noqa: E402
import transform_makstat_north_macedonia_census1994_timeline as mk  # noqa: E402
import transform_monstat_montenegro_census1991_timeline as me  # noqa: E402
import transform_nsi_bulgaria_census1992_timeline as bg  # noqa: E402
import validate  # noqa: E402


def _data(module):
    df, labels = module.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert (d["source_id"] == module.SOURCE_ID).all() and module.SOURCE_ID.endswith("_timeline")
    for variable, cats in d.groupby("variable")["category"]:
        assert set(cats) <= set(labels[variable]), variable          # every category has an English label
    shares = d.groupby(["region_id", "level", "variable", "year"])["share"].sum()
    assert ((shares - 1).abs() < 1e-9).all()                          # every written partition adds up to 1
    return df, d, labels


def _value(d, rid, variable, category, year=None):
    m = (d["region_id"] == rid) & (d["variable"] == variable) & (d["category"] == category)
    if year:
        m &= d["year"] == year
    (v,) = d.loc[m, "value"]
    return v


def _total(d, rid, variable, year=None):
    m = (d["region_id"] == rid) & (d["variable"] == variable)
    if year:
        m &= d["year"] == year
    return d.loc[m, "value"].sum()


def _regions(d):
    return d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict()


def _processed(stem):
    path = schema.PROCESSED_DIR / f"{stem}.parquet"
    if path.is_file():
        df = pd.read_parquet(path)
    else:
        path = path.with_suffix(".csv")
        if not path.is_file():
            pytest.skip(f"{path.name} not built")
        df = pd.read_csv(path, dtype={"region_id": str})
    return df[df["category"] != schema.NO_DATA_CATEGORY]


@pytest.mark.skipif(not bg.have_raw(), reason="run download_nsi_bulgaria_census1992_timeline.py")
def test_bulgaria_census1992_religion():
    df, d, labels = _data(bg)
    assert set(d["year"]) == {1992} and _regions(d) == {("religion", "NUTS0"): 1}
    assert _total(d, "BG", "religion") == 8487317
    assert _value(d, "BG", "religion", "Източно-православно") == 7274592
    assert _value(d, "BG", "religion", "Мюсюлманско") == 1110295
    assert _value(d, "BG", "religion", "Друго и непоказано") == 15226
    assert d["category"].nunique() == 7
    # NSI's own English names where its 2001 English edition has the wording; otherwise the Bulgarian name
    assert labels["religion"]["Източно-православно"] == "Eastern Orthodox"
    assert labels["religion"]["Юдейско"] == "Юдейско"
    # the 2001 column of the same table = the 2001 census source of the project
    table = bg.read()
    old = _processed("balgariya_nsi_census2001_timeline")
    old = old[(old["region_id"] == "BG") & (old["variable"] == "religion")]
    assert table[bg.TOTAL_ROW]["2001"] == old["value"].sum() == 7928901
    assert table["Мюсюлманско"]["2001"] == old.loc[old["category"] == "Мюсюлманско", "value"].item()


@pytest.mark.skipif(not me.have_raw(), reason="run download_monstat_montenegro_census1991_timeline.py")
def test_montenegro_census1991_ethnicity():
    df, d, labels = _data(me)
    assert set(d["year"]) == {1991}
    assert _regions(d) == {("ethnicity", "NUTS0"): 1, ("ethnicity", "NUTS2"): 1, ("ethnicity", "NUTS3"): 1}
    for rid in ("ME", "ME00", "ME000"):
        assert _total(d, rid, "ethnicity") == 615035
    assert _value(d, "ME", "ethnicity", "Crnogorci") == 380467
    assert _value(d, "ME", "ethnicity", "Muslimani") == 89614
    assert _value(d, "ME", "ethnicity", "Srbi") == 57453
    assert _value(d, "ME", "ethnicity", "Nepoznato") == 6076
    assert "Bošnjaci" not in set(d["category"])                       # "-" in 1991
    assert labels["ethnicity"]["Neizjašnjeni – neopredijeljeni"] == "Undeclared and undefined"
    counts, english, percentages = me.read()
    assert english["Crnogorci"] == "Montenegrins" and 61.86 in percentages
    assert counts["UKUPNO"] == (584310, 615035)


def test_montenegro_row_pattern():
    m = me.ROW.match("Bošnjaci                                       -           -      48184           -        5.03   Bosniaks")
    assert (m["label"], m["y1981"], m["y1991"]) == ("Bošnjaci", "-", "-")
    m = me.ROW.match("UKUPNO                                584310 615035              620145            100    100  TOTAL")
    assert (m["y1981"], m["y1991"]) == ("584310", "615035")
    assert me.ROW.match("                                                                    6168          0.74     0.99") is None


@pytest.mark.skipif(not mk.have_raw(), reason="run download_makstat_north_macedonia_census1994_timeline.py")
def test_north_macedonia_census1994_ethnicity():
    df, d, labels = _data(mk)
    assert set(d["year"]) == {1994}
    assert _regions(d) == {("ethnicity", "NUTS0"): 1, ("ethnicity", "NUTS2"): 1}
    assert _total(d, "MK", "ethnicity") == _total(d, "MK00", "ethnicity") == 1945932
    assert _value(d, "MK", "ethnicity", "Македонци") == 1295964
    assert _value(d, "MK", "ethnicity", "Албанци") == 441104
    assert _value(d, "MK", "ethnicity", "Турци") == 78019
    assert _value(d, "MK", "ethnicity", "Се изјасниле како припадници на одредени региони") == 593
    assert labels["ethnicity"]["Не се изјасниле"] == "Ethnically undeclared"
    assert labels["ethnicity"]["Македонци"] == "Macedonian"
    # the 2002 column of the same table = the groups of the 2002 census source of the project
    table, _ = mk.read()
    old = _processed("severna_makedonija_makstat_census2002_timeline")
    old = old[(old["region_id"] == "MK") & (old["variable"] == "ethnicity")].set_index("category")["value"]
    assert table[mk.TOTAL_ROW][2002] == old.sum()
    for group in ("Македонци", "Албанци", "Турци", "Роми", "Власи", "Срби", "Бошњаци"):
        assert table[group][2002] == old[group], group


def test_north_macedonia_cells():
    assert mk.cells_of("162 524               183 108    279 871    377 208        441 987     441 104  509 083") == [
        162524, 183108, 279871, 377208, 441987, 441104, 509083]
    assert mk.cells_of("24                    26         72         223            248         158      162") == [
        24, 26, 72, 223, 248, 158, 162]
    assert mk.cells_of("-                     -          -          -              3 307       3 080    3 713") == [
        0, 0, 0, 0, 3307, 3080, 3713]
    assert mk.cells_of("...                   ...        414        505            1 791       1 882    404") == [
        None, None, 414, 505, 1791, 1882, 404]
    # cells not separated by two spaces: the only split into seven numbers
    assert mk.cells_of("860 699               1 000 854  1 142 375  1 279 323  1   328 187  1  295 964  1 297 981") == [
        860699, 1000854, 1142375, 1279323, 1328187, 1295964, 1297981]
    with pytest.raises(ValueError):
        mk.cells_of("162 524 183 108 279 871 377 208 441 987 441 104 509 083")     # ambiguous: refused


@pytest.mark.skipif(not dk.have_raw(), reason="run download_dst_denmark_bef5_timeline.py")
def test_denmark_country_of_birth_2000():
    df, d, labels = _data(dk)
    assert set(d["year"]) == set(range(2000, 2026)) - {2011, 2016, 2021}   # those three come from Eurostat migr_pop3ctb
    assert _regions(d) == {("country_of_birth", "NUTS0"): 1}
    assert _total(d, "DK", "country_of_birth", 2000) == 5330020         # published total, 1 January 2000
    assert _value(d, "DK", "country_of_birth", "Denmark", 2000) == 4964157
    assert _value(d, "DK", "country_of_birth", "Greenland", 2000) == 12056
    # same population as the citizenship and country-of-origin figures of 1 January 2000 already in the project
    path = schema.PROCESSED_DIR / "danmark_dst_timeline.parquet"
    if path.is_file():
        old = pd.read_parquet(path)
        old = old[(old["year"] == 2000) & (old["region_id"] == "DK") & (old["category"] != schema.NO_DATA_CATEGORY)]
        for _, g in old.groupby("variable"):
            assert g["value"].sum() == 5330020


@pytest.mark.skipif(not isl.have_raw(), reason="run download_hagstofa_iceland_religion_timeline.py")
def test_iceland_religion_2000():
    df, d, labels = _data(isl)
    assert set(d["year"]) == set(range(2000, 2026))                       # 2000 (Q125) and every year of annual_years
    assert _regions(d) == {("religion", "NUTS0"): 1, ("religion", "NUTS2"): 1}
    assert _total(d, "IS", "religion", 2000) == _total(d, "IS00", "religion", 2000) == 279049
    assert _value(d, "IS", "religion", "The Evangelical Lutheran Church of Iceland", 2000) == 247420
    assert _value(d, "IS", "religion", "No religious organisation", 2000) == 5996
    # 1 January 2000 = the population of the citizenship figures of the same date already in the project
    old = _processed("island_hagstofa_timeline")
    old = old[(old["year"] == 2000) & (old["region_id"] == "IS") & (old["variable"] == "citizenship_country")]
    if len(old):
        assert old["value"].sum() == 279049


@pytest.mark.skipif(not euc.have_raw(), reason="run download_eurostat_migr_pop_y2000_timeline.py")
def test_eurostat_2000_citizenship_groups():
    df, d, labels = _data(euc)
    assert set(d["year"]) == {2000} and set(d["level"]) == {"NUTS0"}
    assert set(d.loc[d["variable"] == "citizenship_country", "region_id"]) == {"IT", "PT"}
    g = d[d["variable"] == "citizenship_group"]
    assert set(g["region_id"]) == {"MT", "HU", "IE", "SE", "SI"}
    assert set(g["category"]) == {"Reporting country", "Foreign country and stateless", "Unknown"}
    for geo, total, nationals, foreign in (("HU", 10043224, 9890099, 152995), ("IE", 3777565, 3657274, 120291),
                                           ("SE", 8861426, 8374251, 481951), ("SI", 1987755, 1945231, 42102)):
        assert _total(d, geo, "citizenship_group") == total
        assert _value(d, geo, "citizenship_group", "Reporting country") == nationals
        assert _value(d, geo, "citizenship_group", "Foreign country and stateless") == foreign
    assert _value(d, "SE", "citizenship_group", "Unknown") == 5224
    assert "Unknown" not in set(g.loc[g["region_id"] == "IE", "category"])
    assert euc.RESIDUAL not in set(g["category"])                      # the groups add up exactly: no residual


@pytest.mark.skipif(not eub.have_raw(), reason="run download_eurostat_migr_pop_y2000_timeline.py")
def test_eurostat_2000_slovenia_country_of_birth():
    df, d, labels = _data(eub)
    assert set(d["year"]) == {2000} and _regions(d) == {("country_of_birth", "NUTS0"): 1}
    assert set(d["region_id"]) == {"SI"}
    assert _total(d, "SI", "country_of_birth") == 1987755
    assert _value(d, "SI", "country_of_birth", "Slovenia") == 1773247
    assert _value(d, "SI", "country_of_birth", "Bosnia and Herzegovina") == 77361
    assert _value(d, "SI", "country_of_birth", eub.RESIDUAL) == 488
    assert 488 <= eub.RESIDUAL_LIMIT * 1987755
