"""First step of the timeline (QUESTIONS.md Q125), southern Europe and microstates: Greece 1991, Cyprus 1992,
Liechtenstein 2000, Monaco 2000 and Eurostat 1 January 2000 for Italy, Portugal and Malta."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_cystat_cyprus_census1992_timeline as cy  # noqa: E402
import transform_elstat_greece_census1991_timeline as el  # noqa: E402
import transform_eurostat_migr_pop_y2000_timeline as eu  # noqa: E402
import transform_li_statistik_timeline as li  # noqa: E402
import transform_monaco_census2000_timeline as mc  # noqa: E402
import validate  # noqa: E402


def _data(module):
    df, labels = module.transform()
    assert validate.validate(df, validate.load_region_catalog()) == []
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert (d["source_id"] == module.SOURCE_ID).all() and module.SOURCE_ID.endswith("_timeline")
    for variable, cats in d.groupby("variable")["category"]:
        assert set(cats) <= set(labels[variable]), variable          # every category has an English label
    return df, d, labels


def _value(d, rid, variable, category):
    (v,) = d.loc[(d["region_id"] == rid) & (d["variable"] == variable) & (d["category"] == category), "value"]
    return v


def _total(d, rid, variable):
    return d.loc[(d["region_id"] == rid) & (d["variable"] == variable), "value"].sum()


@pytest.mark.skipif(not el.have_raw(), reason="run download_elstat_greece_census1991_timeline.py")
def test_greece_census1991():
    df, d, labels = _data(el)
    assert set(d["year"]) == {1991}
    counts = d.drop_duplicates(["variable", "level", "region_id"]).groupby(["variable", "level"]).size().to_dict()
    assert counts == {("citizenship_country", "NUTS0"): 1, ("citizenship_group", "NUTS0"): 1,
                      ("citizenship_group", "NUTS2"): 13, ("citizenship_group", "NUTS3"): 46}
    assert _total(d, "EL", "citizenship_country") == _total(d, "EL", "citizenship_group") == 10259900
    assert _value(d, "EL", "citizenship_country", "Ελληνική") == 9989024
    assert _value(d, "EL", "citizenship_country", "Αλβανική (1)") == 20556
    assert _value(d, "EL", "citizenship_group", "Ελληνική (1)") == 10092624
    assert _value(d, "EL", "citizenship_group", "Ξένη") == 166031
    # Attica = Greater Athens + the rest of the nomos; its NUTS 3 regions stay 'no data'
    assert _total(d, "EL30", "citizenship_group") == 3072922 + 450485
    gaps = df[(df["category"] == schema.NO_DATA_CATEGORY) & df["region_id"].str.startswith("EL")]
    # historic units of other censuses (EL-HIST-*, Q168) carry only the 'no data' mark in 1991
    assert {r for r in gaps["region_id"] if not r.startswith("EL-HIST-")} == {f"EL30{i}" for i in range(1, 8)}
    # two whole nomoi = one NUTS 3 region (Grevena + Kozani); Mount Athos only in the country figure
    n2 = d[(d["level"] == "NUTS2") & (d["variable"] == "citizenship_group")]["value"].sum()
    assert 10259900 - n2 == 1536
    assert labels["citizenship_country"]["Γερμανική"] == "Germany"


@pytest.mark.skipif(not cy.have_raw(), reason="run download_cystat_cyprus_census2001_timeline.py (needs pdftotext)")
def test_cyprus_census1992():
    df, d, labels = _data(cy)
    assert set(d["year"]) == {1992} and set(d["region_id"]) == {"CY"} and set(d["level"]) == {"NUTS0"}
    assert _total(d, "CY", "citizenship_group") == 602025
    assert _value(d, "CY", "citizenship_group", "Cypriots") == 576519
    assert _value(d, "CY", "citizenship_group", "Non Cypriots") == 25224
    assert _value(d, "CY", "citizenship_group", cy.RESIDUAL) == 282
    assert _total(d, "CY", "ethnicity_cypriot_citizens") == 576519
    assert _value(d, "CY", "ethnicity_cypriot_citizens", "Greek Cypriot") == 572311
    assert _value(d, "CY", "ethnicity_cypriot_citizens", "Maronite") == 2910


@pytest.mark.skipif(not li.have_raw(), reason="run download_li_census2020.py and download_li_statistik.py")
def test_liechtenstein_2000():
    df, d, labels = _data(li)
    assert set(d["year"]) == {2000}
    assert set(d["variable"]) == {"religion", "main_language", "country_of_birth_group", "citizenship_group"}
    for variable in ("religion", "main_language", "country_of_birth_group"):
        assert _total(d, "LI", variable) == 33307                     # census of 5 December 2000
    assert _total(d, "LI", "citizenship_group") == 32863              # register, 31 December 2000
    for rid in ("LI00", "LI000"):
        assert _total(d, rid, "religion") == 33307
    assert _value(d, "LI", "religion", "Römisch-katholisch") == 26122
    assert _value(d, "LI", "main_language", "Deutsch") == 29205
    assert "Norwegisch" not in set(d["category"])                     # printed "*" for 2000
    assert _value(d, "LI", "citizenship_group", "Liechtenstein") == 21543
    lau = d[d["level"] == "LAU"]
    assert set(lau["variable"]) == {"country_of_birth_group"} and lau["region_id"].nunique() == 11
    assert lau["value"].sum() == 33307
    assert _value(d, "LI_LI00001001", "country_of_birth_group", "Ausland") == 2199      # Vaduz
    assert labels["country_of_birth_group"]["Ausland"] == "Abroad"


@pytest.mark.skipif(not mc.have_raw(), reason="run download_monaco_census2000_timeline.py (needs pdftotext)")
def test_monaco_census2000():
    df, d, labels = _data(mc)
    assert len(df) == len(d) == 11 and set(d["year"]) == {2000}
    assert set(d["region_id"]) == {"MC"} and set(d["level"]) == {"country"}
    assert _total(d, "MC", "citizenship_country") == 32020
    assert _value(d, "MC", "citizenship_country", "Monégasque") == 6089
    assert _value(d, "MC", "citizenship_country", "Française") == 10229
    assert _value(d, "MC", "citizenship_country", "Autres") == 3732


def test_monaco_table_line_parser():
    assert mc.pairs("Total 6 089 19,02 10 229 31,95 32 020 100,00", "Total") == [
        (6089, "19,02"), (10229, "31,95"), (32020, "100,00")]
    with pytest.raises(ValueError):
        mc.pairs("Total 6 089 19,02 nd nd 32 020 100,00", "Total")


@pytest.mark.skipif(not eu.have_raw(), reason="run download_eurostat_migr_pop_y2000_timeline.py")
def test_eurostat_2000_italy_portugal_malta():
    df, d, labels = _data(eu)
    assert set(d["year"]) == {2000} and set(d["level"]) == {"NUTS0"}
    assert set(d.loc[d["variable"] == "citizenship_country", "region_id"]) == {"IT", "PT"}
    # Hungary, Ireland, Sweden, Slovenia: added by the second pass (tests/test_timeline2000_gaps.py)
    assert "MT" in set(d.loc[d["variable"] == "citizenship_group", "region_id"])
    assert _total(d, "IT", "citizenship_country") == 56923524
    assert _value(d, "IT", "citizenship_country", "Reporting country") == 55652971
    assert _value(d, "IT", "citizenship_country", "Morocco") == 170905
    assert eu.RESIDUAL not in set(d.loc[d["region_id"] == "IT", "category"])       # Italy adds up exactly
    assert _total(d, "PT", "citizenship_country") == 10262877
    assert _value(d, "PT", "citizenship_country", "Reporting country") == 10071979
    assert _value(d, "PT", "citizenship_country", eu.RESIDUAL) == 1995
    assert _total(d, "MT", "citizenship_group") == 388759
    assert _value(d, "MT", "citizenship_group", "Foreign country and stateless") == 8558
