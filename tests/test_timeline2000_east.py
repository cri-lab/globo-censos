"""First step of the timeline (QUESTIONS.md Q125), central and eastern Europe: Romania 1992, Hungary 1990,
Czechia 1991, Slovenia 1991, Croatia 1991, Serbia 1991 and Bosnia and Herzegovina 1991 (Slovakia 1991 is in test_timeline_sources.py)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_czso_czechia_census1991_timeline as cz  # noqa: E402
import transform_dzs_croatia_census1991_timeline as hr  # noqa: E402
import transform_fzs_bih_census1991_timeline as ba  # noqa: E402
import transform_ins_romania_census1992_timeline as ro  # noqa: E402
import transform_ksh_hungary_census1990_timeline as hu  # noqa: E402
import transform_rzs_serbia_census1991_timeline as rs  # noqa: E402
import transform_surs_slovenia_census1991_timeline as si  # noqa: E402
import validate  # noqa: E402


def _data(module, year):
    df, labels, *rest = module.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert (d["source_id"] == module.SOURCE_ID).all() and module.SOURCE_ID.endswith("_timeline")
    assert set(d["year"]) == {year}
    for variable, cats in d.groupby("variable")["category"]:
        assert set(cats) <= set(labels[variable]), variable          # every category has an English label
    # every written partition adds up to 1
    shares = d.groupby(["region_id", "level", "variable"])["share"].sum()
    assert ((shares - 1).abs() < 1e-9).all()
    return df, d, labels, rest


def _value(d, rid, variable, category, level=None):
    m = (d["region_id"] == rid) & (d["variable"] == variable) & (d["category"] == category)
    if level:
        m &= d["level"] == level
    (v,) = d.loc[m, "value"]
    return v


def _total(d, rid, variable, level="NUTS0"):
    return d.loc[(d["region_id"] == rid) & (d["variable"] == variable) & (d["level"] == level), "value"].sum()


def _counts(d):
    return d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict()


@pytest.mark.skipif(not ro.FILE.exists(), reason="run download_ins_romania_census2002_timeline.py")
def test_romania_census1992():
    df, d, labels, _ = _data(ro, 1992)
    assert _counts(d) == {("ethnicity", "NUTS0"): 1, ("ethnicity", "NUTS3"): 42}
    assert _total(d, "RO", "ethnicity") == 22810035
    assert d.loc[d["level"] == "NUTS3", "value"].sum() == 22810035          # the counties add up to the country
    assert _value(d, "RO", "ethnicity", "Romani") == 20408542
    assert _value(d, "RO", "ethnicity", "Maghiari") == 1624959
    assert not (df["level"] == "NUTS2").any()                               # NUTS 2 is not published: not summed


@pytest.mark.skipif(not hu.have_raw(), reason="run download_ksh_hungary_census1990_timeline.py")
def test_hungary_census1990():
    df, d, labels, (left_out,) = _data(hu, 1990)
    assert _counts(d) == {("ethnicity", "NUTS0"): 1, ("ethnicity", "NUTS3"): 20, ("mother_tongue", "NUTS3"): 19}
    assert _total(d, "HU", "ethnicity") == 10374823
    assert _value(d, "HU", "ethnicity", "Magyar") == 10142072
    assert labels["ethnicity"]["Magyar"] == "Hungarian"
    # partitions that do not add up to the published population are left 'no data', never corrected
    assert {(rid, variable) for rid, variable, *_ in left_out} == {("HU", "mother_tongue"), ("HU312", "mother_tongue")}
    assert all(got != population for _, _, got, population in left_out)
    written = set(d["region_id"])
    assert {"HU213", "HU232"} <= written    # Balatonvilágos changed county: figure with a territory note (Q168)
    assert "HU312" not in set(d.loc[d["variable"] == "mother_tongue", "region_id"])


@pytest.mark.skipif(not cz.have_raw(), reason="run download_czso_czechia_census1991_timeline.py")
def test_czechia_census1991():
    df, d, labels, _ = _data(cz, 1991)
    assert _counts(d) == {("citizenship", "NUTS0"): 1, ("country_of_birth", "NUTS0"): 1, ("ethnicity", "NUTS0"): 1,
                          ("ethnicity", "NUTS2"): 1, ("ethnicity", "NUTS3"): 1, ("mother_tongue", "NUTS0"): 1,
                          ("religion", "NUTS0"): 1, ("religion", "NUTS2"): 1, ("religion", "NUTS3"): 1}
    for variable in ("citizenship", "country_of_birth", "ethnicity", "mother_tongue", "religion"):
        assert _total(d, "CZ", variable) == 10302215, variable
    assert _value(d, "CZ", "ethnicity", "česká") == 8363768
    assert _value(d, "CZ", "ethnicity", "moravská") == 1362313
    assert _value(d, "CZ", "citizenship", "Státní občanství ČR") == 10079120
    assert _value(d, "CZ", "country_of_birth", "Narození v ČR celkem") == 9594384
    assert _value(d, "CZ", "mother_tongue", "český") == 9871518
    assert _value(d, "CZ", "religion", "bez vyznání") == 4112864
    # Prague is both a NUTS 2 and a NUTS 3 region: the same published table on both
    assert _total(d, "CZ01", "ethnicity", "NUTS2") == _total(d, "CZ010", "ethnicity", "NUTS3")
    assert _total(d, "CZ01", "religion", "NUTS2") == _total(d, "CZ010", "religion", "NUTS3")


@pytest.mark.skipif(not si.have_raw(), reason="run download_surs_slovenia_census1991_timeline.py")
def test_slovenia_census1991():
    df, d, labels, (report,) = _data(si, 1991)
    assert _counts(d) == {("ethnicity", "LAU"): 168, ("ethnicity", "NUTS0"): 1, ("mother_tongue", "NUTS0"): 1,
                          ("religion", "NUTS0"): 1}
    for variable in ("ethnicity", "mother_tongue", "religion"):
        assert _total(d, "SI", variable) == 1913355, variable
    assert _value(d, "SI", "ethnicity", "Slovenci") == 1689657
    assert _value(d, "SI", "mother_tongue", "Slovenski") == 1690388
    assert _value(d, "SI", "religion", "Katoliška") == 1369873
    # the municipal table carries the 1991 census as originally published: its own total, never reconciled
    assert report["population"] == {"national": 1913355, "municipal_table": 1965986}
    assert report["sum"] == 1965986 and report["written"] == 168 and len(report["changed"]) == 24
    assert d.loc[d["level"] == "LAU", "region_id"].str.startswith("SI_").all()


@pytest.mark.skipif(not hr.have_raw(), reason="run download_dzs_croatia_census1991_timeline.py")
def test_croatia_census1991():
    df, d, labels, _ = _data(hr, 1991)
    assert _counts(d) == {("ethnicity", "NUTS0"): 1, ("mother_tongue", "NUTS0"): 1}
    assert _total(d, "HR", "ethnicity") == _total(d, "HR", "mother_tongue") == 4784265
    assert _value(d, "HR", "ethnicity", "Hrvati") == 3736356
    assert _value(d, "HR", "ethnicity", "Srbi") == 581663
    assert _value(d, "HR", "mother_tongue", "Hrvatski") == 3922725


@pytest.mark.skipif(not rs.have_raw(), reason="run download_rzs_serbia_census1991_timeline.py")
def test_serbia_census1991():
    df, d, labels, _ = _data(rs, 1991)
    assert _counts(d) == {("ethnicity", "NUTS0"): 1, ("mother_tongue", "NUTS0"): 1, ("religion", "NUTS0"): 1}
    # ethnicity includes the SORS estimates for Bujanovac and Preševo; religion and mother tongue do not
    assert _total(d, "RS", "ethnicity") == 7822795
    assert _total(d, "RS", "religion") == _total(d, "RS", "mother_tongue") == 7759571
    assert _value(d, "RS", "ethnicity", "Срби") == 6252405
    assert _value(d, "RS", "religion", "Православна") == 6347026
    assert _value(d, "RS", "mother_tongue", "Мађарски") == 348320
    assert "Хришћанска" not in set(d["category"])                           # subtotal, not a category


def test_split_cells_requires_a_unique_reading():
    # "6 876 2794)" = 6 876 279 with footnote mark 4; plain groups of thousands; "-" = none
    assert rs.split_cells(["6", "876", "2794)", "-", "12", "345"], 3, [7000000, 10, 100000]) == [[6876279, None, 12345]]
    # without column limits "1 234 567" in two cells is ambiguous
    assert len(rs.split_cells(["1", "234", "567"], 2, None)) == 2


@pytest.mark.skipif(not ba.have_raw(), reason="run download_fzs_bih_census1991_timeline.py")
def test_bosnia_census1991():
    df, d, labels, _ = _data(ba, 1991)
    assert _counts(d) == {("ethnicity", "NUTS0"): 1, ("mother_tongue", "NUTS0"): 1, ("religion", "NUTS0"): 1}
    for variable in ("ethnicity", "mother_tongue", "religion"):
        assert _total(d, "BA", variable) == 4377033, variable
    assert d.groupby("variable")["category"].nunique().to_dict() == {"ethnicity": 74, "mother_tongue": 55,
                                                                     "religion": 29}
    assert _value(d, "BA", "ethnicity", "MUSLIMANI") == 1898963
    assert _value(d, "BA", "ethnicity", "MAĐARI") == 893                    # label set in the shifted font
    assert _value(d, "BA", "mother_tongue", "BOŠNJAČKI") == 4375
    assert _value(d, "BA", "religion", "RIMOKATOLIČKA") == 593908
    assert labels["ethnicity"]["SRBI - JUGOSLOVENI"] == "Serbs - Yugoslavs"


def test_bosnia_shifted_labels():
    assert ba.decode("0$Ĉ$5,") == "MAĐARI"
    assert ba.decode("6$1'ä$ý.,") == "SANDŽAČKI"
    assert ba.decode("BOŠNJACI - MUSLIMANI") == "BOŠNJACI - MUSLIMANI"
    with pytest.raises(ValueError):
        ba.decode("0$Ĉ$5,x")
