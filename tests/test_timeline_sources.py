"""Older years for the timeline (QUESTIONS.md Q84): Sweden (SCB) and Denmark (DST)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_acs_timeline as us  # noqa: E402
import transform_dst_denmark_timeline as dk  # noqa: E402
import transform_ksh_hungary_timeline as hu  # noqa: E402
import transform_dzs_croatia_census2011_timeline as hr  # noqa: E402
import transform_ine_portugal_census2011_timeline as pt  # noqa: E402
import transform_scb_sweden_timeline as se  # noqa: E402


def _check(df, years, source_prefix):
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert sorted(d["year"].unique()) == years
    assert d["source_id"].str.startswith(source_prefix).all() and d["source_id"].str.endswith("_timeline").all()
    sums = d.groupby(["region_id", "variable", "year"])["share"].sum()
    assert ((sums - 1).abs() < 0.005).all()
    return d


@pytest.mark.skipif(not (se.RAW / "FolkmRegFlandK_2011.json").is_file(), reason="run download_scb_sweden_timeline.py")
def test_sweden():
    df, _ = se.transform()
    d = _check(df, list(range(2000, 2025)), "sverige/")     # every year; 2000: first timeline position (Q125)
    assert sorted(d.loc[d["variable"] == "foreign_swedish_background", "year"].unique()) == list(range(2002, 2025))
    cob = d[d["variable"] == "country_of_birth"]
    lau = cob[cob["level"] == "LAU"].groupby("year")["region_id"].unique()
    assert all(len(lau[y]) == 290 for y in range(2002, 2025))
    for y in (2000, 2001):
        assert len(lau[y]) == 288 and not {"SE_0330", "SE_0380"} & set(lau[y])       # Knivsta split from Uppsala 2003
        n3 = set(cob.loc[(cob["level"] == "NUTS3") & (cob["year"] == y), "region_id"])
        assert len(n3) == 21 and not {"SE121", "SE125"} & n3                       # Heby changed county in 2007
        assert {"SE-HIST-03", "SE-HIST-19"} <= n3                                  # their 2000 counties (Q168)
    se_total = cob[cob["region_id"] == "SE"].groupby("year")["value"].sum()
    j = json.loads((se.RAW / "BefolkningNy_total.json").read_text(encoding="utf-8"))   # SCB's published total
    published = dict(zip(j["dimension"]["Tid"]["category"]["index"], j["value"]))
    assert all(se_total[y] == published[str(y)] for y in se_total.index)
    assert se_total[2000] < se_total[2001] < se_total[2006] < se_total[2021]


@pytest.mark.skipif(not (dk.RAW / "dst_folk1b_timeline" / "FOLK1B_2011.csv").is_file(),
                    reason="run download_dst_denmark_timeline.py")
def test_denmark():
    df, _ = dk.transform()
    d = _check(df, [y for y in range(2000, 2026) if y != 2007], "danmark/")   # 2007: neither the old tables nor FOLK1B (from 2008)
    lau = d[d["level"] == "LAU"].groupby(["variable", "year"])["region_id"].nunique()
    assert lau.eq(99).all()                # the 98 municipalities and Christiansø (LAU 2024)
    # 1 January 2000 (Q125): discontinued tables BEF2A / BEF3, Denmark only (pre-2007 municipalities elsewhere)
    y2000 = d[d["year"] == 2000]
    assert set(y2000["region_id"]) == {"DK"} and set(y2000["variable"]) == {"citizenship_country", "country_of_origin"}
    totals = y2000.groupby("variable")["value"].sum()
    published = int((dk.RAW / "dst_folk1b_timeline" / "BEF2A_2000_total.csv").read_text(encoding="utf-8-sig")
                    .splitlines()[1].split(";")[-1])       # DST's published total, category eliminated
    assert totals["citizenship_country"] == totals["country_of_origin"] == published
    # 1 January 2001 and 2006 from the same discontinued tables, Denmark only
    for year in (2001, 2006):
        old = d[d["year"] == year]
        assert set(old["region_id"]) == {"DK"}
        t = old.groupby("variable")["value"].sum()
        pub = int((dk.RAW / "dst_folk1b_timeline" / f"BEF2A_{year}_total.csv").read_text(encoding="utf-8-sig")
                  .splitlines()[1].split(";")[-1])
        assert t["citizenship_country"] == t["country_of_origin"] == pub


import transform_bfs_switzerland_timeline as ch  # noqa: E402
import transform_ine_spain_ecp_timeline as es  # noqa: E402


@pytest.mark.skipif(not (ch.RAW / "2011").is_dir(), reason="run download_bfs_switzerland_timeline.py")
def test_switzerland():
    d = _check(ch.transform(), list(range(2010, 2025)), "switzerland/")   # every year from 2010 before the newest
    lau = d[d["level"] == "LAU"]
    counts = lau.groupby(["variable", "year"])["region_id"].nunique()
    assert counts.nunique() == 1 and counts.iloc[0] > 2000            # FSO recalculates every year on today's communes


@pytest.mark.skipif(not (es.RAW / "2011").is_dir(), reason="run download_ine_spain_ecp_timeline.py")
def test_spain():
    df, labels = es.transform()
    d = _check(df, list(range(2002, 2026)), "espana/")        # every year of config/timeline.yaml annual_years published
    es3 = d[(d["level"] == "NUTS3") & d["region_id"].str.startswith("ES")]
    assert es3.groupby(["variable", "year"])["region_id"].nunique().eq(49).all()   # as the base source: island provinces split in NUTS3 stay "no data"
    assert "UE28 sin España" in labels["country_of_birth"]           # older years publish EU-28 groups


import transform_istat_rcs_timeline as it  # noqa: E402
import transform_stat_estonia_register_timeline as ee  # noqa: E402
import transform_statfi_finland_timeline as fi  # noqa: E402


@pytest.mark.skipif(not (fi.RAW / "2001").is_dir(), reason="run download_statfi_finland_timeline.py")
def test_finland():
    d = _check(fi.transform(), list(range(2000, 2025)), "suomi/")   # 2000 (Q125) to the year before the newest (2025)
    lau = d[(d["level"] == "LAU") & (d["variable"] == "country_of_birth")]
    assert lau.groupby("year")["region_id"].nunique().nunique() == 1          # 2026 division in every year


@pytest.mark.skipif(not (ee.RAW / "2021").is_dir(), reason="run download_stat_estonia_register_timeline.py")
def test_estonia():
    df, _ = ee.transform()
    d = _check(df, list(range(2012, 2026)), "estonia/")                   # every year of annual_years published
    assert "citizenship_country" not in set(d["variable"])                 # RV066 starts in 2022
    old = d[d["year"] == 2016]                                             # closed table RV0222: whole country only
    assert set(old["variable"]) == {"ethnicity"} and set(old["region_id"]) == {"EE", "EE00"}
    assert old.loc[old["region_id"] == "EE", "value"].sum() == 1315944
    assert d[(d["level"] == "county") & (d["variable"] == "ethnicity")]["region_id"].nunique() == 15


@pytest.mark.skipif(not (it.RAW / "2021").is_dir(), reason="run download_istat_rcs_timeline.py")
def test_italy():
    df, labels = it.transform()
    d = _check(df, list(range(2002, 2025)), "italia/")   # every year of the RCS series before the newest (2025)
    n3 = d[(d["level"] == "NUTS3") & (d["variable"] == "citizenship_country")]
    y2021 = set(n3[n3["year"] == 2021]["region_id"])
    # Montecopiolo and Sassofeltrio moved from Pesaro e Urbino to Rimini in June 2021: territory note (Q168)
    assert len(y2021) == 107 and {"ITI31", "ITH59"} <= y2021
    old = set(n3[n3["year"] == 2011]["region_id"])
    assert {"ITG2D", "ITG2E", "ITG2F", "ITG2G", "ITG2H"} <= old             # ISTAT republished it on today's provinces
    assert "Serbia" in labels["citizenship_country"].values()


import transform_eurostat_migr_pop_timeline as eu  # noqa: E402
import transform_hagstofa_iceland_timeline as isl  # noqa: E402
import transform_statgl_greenland_timeline as gl  # noqa: E402


@pytest.mark.skipif(not (schema.RAW_DIR / "europa" / "eurostat_migr_pop1ctz_timeline").is_dir(),
                    reason="run download_eurostat_migr_pop_timeline.py")
def test_eurostat_national_series():
    df, _ = eu.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    sums = d.groupby(["region_id", "variable", "year"])["share"].sum()
    assert ((sums - 1).abs() < 0.005).all()
    assert "TR" not in set(d["region_id"])                                 # only Eastern Thrace is on the map
    # Never two sources for one country, variable and year: national timelines win.
    assert not set(zip(d["region_id"], d["variable"], d["year"])) & eu.taken()
    assert d[d["year"] == 2016]["region_id"].nunique() >= 15


@pytest.mark.skipif(not (gl.RAW / "BEXST8G_2011.json").is_file(), reason="run download_statgl_greenland_timeline.py")
def test_greenland():
    d = _check(gl.transform(), list(range(2005, 2026)), "greenland/")     # 2001-2004 do not add up: left out
    assert d.groupby("year")["region_id"].nunique().eq(7).all()             # 6 units + Greenland (published Total)
    gl_rows, units = d[d["region_id"] == "GL"], d[d["level"] == "kommune"]
    assert (gl_rows["boundary_version"] == "GLADM2026").all()
    assert gl_rows.groupby("year")["value"].sum().equals(units.groupby("year")["value"].sum())


@pytest.mark.skipif(not (isl.RAW / "2001").is_dir(), reason="run download_hagstofa_iceland_timeline.py")
def test_iceland():
    df, _ = isl.transform()
    d = _check(df, list(range(2000, 2026)), "island/")                   # 2000 (Q125) and every year of annual_years
    assert set(d["region_id"]) == {"IS", "IS00", "IS001", "IS002"}


import transform_statistik_austria_timeline as at  # noqa: E402


@pytest.mark.skipif(not (at.RAW / "Bev_Gebland_Geschl_Bundesl_seit_2011.ods").is_file(),
                    reason="run download_statistik_austria_timeline.py")
def test_austria():
    df, labels = at.transform()
    d = _check(df, [2011, 2016, 2021], "osterreich/")
    states = {f"AT{i}" for i in (11, 12, 13, 21, 22, 31, 32, 33, 34)}
    assert set(d["region_id"]) == {"AT"} | states
    birth21 = d[(d["variable"] == "country_of_birth") & (d["year"] == 2021)]
    assert "AT32" in set(birth21["region_id"])   # a "." cell in Salzburg's column = Austria minus the other states (0)
    assert "Österreich" in labels["citizenship_country"]


import transform_cbs_netherlands_timeline as nl  # noqa: E402


@pytest.mark.skipif(not (nl.RAW / "85644NED.2021.data.json").is_file(), reason="run download_cbs_netherlands_timeline.py")
def test_netherlands():
    df, _ = nl.transform()
    # only what nederland/cbs_statline_older_timeline does not cover (Q112.2): nothing since Q108.1 (that source also
    # covers Groningen and Friesland in 2016 once the changes without inhabitants are ignored)
    assert df.empty or (df["category"] == schema.NO_DATA_CATEGORY).all()


import transform_csp_latvia_timeline as lv  # noqa: E402


@pytest.mark.skipif(not (lv.RAW / "2021" / "IRE031.lv.json").is_file(), reason="run download_csp_latvia_timeline.py")
def test_latvia():
    df, _ = lv.transform()
    years = list(range(2012, 2026))                          # every year of annual_years the tables publish
    d = _check(df, years, "latvija/")
    assert "LVMERGE2025" not in set(d["boundary_version"])   # Madona and Varakļāni drawn separately
    eth = d[(d["variable"] == "ethnicity") & (d["level"] == "LAU")]
    assert eth.groupby("year")["region_id"].nunique().to_dict() == {y: 43 for y in years}


import transform_lsd_lithuania_register_timeline as lt  # noqa: E402


@pytest.mark.skipif(not (lt.RAW / "2021").is_dir(), reason="run download_lsd_lithuania_register_timeline.py")
def test_lithuania():
    df, _ = lt.transform()
    d = _check(df, list(range(2001, 2026)), "lietuva/")      # every year of annual_years
    assert set(d["region_id"]) == {"LT"}
    # ethnicity of 2001/2011 is the census count, not the register of 1 January: left out; the register starts in 2021
    assert sorted(d.loc[d["variable"] == "ethnicity", "year"].unique()) == list(range(2021, 2026))


import transform_nomis_ew_timeline as ew  # noqa: E402


@pytest.mark.skipif(not (ew.RAW / "2011" / "KS201EW_TYPE464.csv").is_file(), reason="run download_nomis_ew_timeline.py")
def test_england_wales_2011():
    df = ew.transform()
    d = _check(df, [2011], "uk/")
    lad = d[d["level"] == "local_authority"]
    assert lad.groupby("variable")["region_id"].nunique().eq(307).all()
    assert "E06000059" not in set(lad["region_id"])   # Dorset (2019 merger): no data
    assert d.loc[d["level"] == "ITL1", "region_id"].nunique() == 10


import transform_bfs_switzerland_se_timeline as chse  # noqa: E402


def test_switzerland_structural_survey():
    df = chse.transform()
    d = _check(df, [2016, 2021], "switzerland/")   # 2011: cantons do not add up to their major region
    assert d.loc[d["level"] == "NUTS3", "region_id"].nunique() == 26


import transform_cso_ireland_timeline as ie  # noqa: E402


@pytest.mark.skipif(not (ie.RAW / "SAP2011T2T4CTY.json").is_file(), reason="run download_cso_ireland_timeline.py")
def test_ireland():
    df = ie.transform()
    d = _check(df, [2011, 2016], "eire/")
    lau16 = d[(d["year"] == 2016) & (d["level"] == "LAU")]
    assert lau16.groupby("variable")["region_id"].nunique().eq(136).all()   # 30 LEAs not published
    assert set(d.loc[d["year"] == 2011, "level"]) == {"NUTS3", "NUTS0"}
    assert d.loc[(d["level"] == "NUTS3"), "region_id"].nunique() == 8


@pytest.mark.skipif(not (us.RAW / "2016" / "al" / "g20165al.csv").is_file(), reason="run download_acs_timeline.py")
def test_usa_acs():
    df = us.transform()
    d = _check(df, [2011, 2016, 2021], "eeuu/")
    race = d[(d["variable"] == "race_hispanic_origin") & (d["level"] == "county")]
    have = race.groupby("year")["region_id"].apply(set)
    assert {"51019", "02195", "02105", "02198"} & have[2011] == set()   # territory changed in 2013
    assert {"02158", "46102"} <= have[2011]                              # renamed in 2015, same territory
    assert not any(r.startswith("09") for y in have.index for r in have[y])   # Connecticut planning regions (2022)
    assert d.loc[d["level"] == "state", "region_id"].nunique() == 52
    assert "foreign_born_place_of_birth" not in set(d["variable"])


import transform_acs1_2006_timeline as us06  # noqa: E402


@pytest.mark.skipif(not (us06.RAW / "us" / "g20061us.txt").is_file(), reason="run download_acs1_2006_timeline.py")
def test_usa_acs_2006():
    df = us06.transform()
    d = _check(df, [2006], "eeuu/")
    assert set(df["level"]) == {"state", "nation"}                        # 1-year: only the larger counties
    nation = d[d["region_id"] == "US"]
    assert nation.groupby("variable")["value"].sum()["citizenship"] == 299398485
    birth = d[d["variable"] == "nativity_place_of_birth"]
    assert birth.loc[birth["region_id"] == "US", "category"].eq("Native").sum() == 1
    assert birth["region_id"].nunique() == 37 and "56" not in set(birth["region_id"])   # B05006 filtered out
    assert birth.groupby("region_id")["category"].size().eq(98).all()     # never a partial breakdown
    assert d.loc[d["variable"] == "language_at_home", "category"].nunique() == 12


import transform_acs1_2007_2009_timeline as us0709  # noqa: E402


@pytest.mark.skipif(not (us0709.RAW / "2009" / "us" / "g20091us.txt").is_file(),
                    reason="run download_acs1_2007_2009_timeline.py")
def test_usa_acs1_2007_2009():
    df = us0709.transform()
    d = _check(df, [2007, 2008, 2009], "eeuu/")
    assert set(df["level"]) == {"state", "nation"}                        # 1-year: only the larger counties
    nation = d[d["region_id"] == "US"]
    birth = nation[nation["variable"] == "nativity_place_of_birth"]
    native = birth[birth["category"] == "Native"].set_index("year")["share"]
    assert sorted(native.index) == [2007, 2008, 2009] and native.between(0.86, 0.89).all()
    # 2008 shells give the levels by leading spaces: same leaves as the indented 2007 shells
    anc = d[d["variable"] == "ancestry"].groupby("year")["category"].nunique()
    assert anc[2007] == anc[2008] == anc[2009] == 105
    assert d.groupby(["year", "variable", "region_id"])["share"].sum().round(3).eq(1).all()


import transform_acs1_seq_timeline as us1seq  # noqa: E402


@pytest.mark.skipif(not us1seq.have_raw(), reason="run download_acs1_seq_timeline.py")
def test_usa_acs1_seq():
    df = us1seq.transform()
    d = _check(df, us1seq.YEARS, "eeuu/")
    assert set(df["level"]) == {"state", "nation"}                        # 1-year: only the larger counties
    nation = d[d["region_id"] == "US"]
    assert set(nation["year"]) == set(us1seq.YEARS)
    # the decennial census gives race and Hispanic origin in 2010: never two sources for one year
    assert not ((d["year"] == 2010) & (d["variable"] == "race_hispanic_origin")).any()
    birth = nation[nation["variable"] == "nativity_place_of_birth"]
    assert birth.groupby("year")["category"].apply(lambda c: (c == "Native").sum()).eq(1).all()
    native = birth[birth["category"] == "Native"].set_index("year")["share"]
    assert native.between(0.85, 0.89).all()                                # 87.1 % in 2010 ... 86.3 % in 2019
    assert d.groupby(["year", "variable", "region_id"])["share"].sum().round(3).eq(1).all()


@pytest.mark.skipif(not (pt.RAW / "0006351.PT.json").is_file(), reason="run download_ine_portugal_census2011_timeline.py")
def test_portugal_census2011():
    df, labels = pt.transform()
    d = _check(df, [2011], "portugal/")
    assert set(d["level"]) == {"NUTS3", "NUTS2", "NUTS0"}                 # parishes reorganised in 2013
    assert d.loc[d["level"] == "NUTS3", "region_id"].nunique() == 26
    nat = d[(d["region_id"] == "PT") & (d["variable"] == "citizenship_country")]
    assert {"Portugal", "Dupla nacionalidade portuguesa e outra", "Outros países"} <= set(nat["category"])
    assert "Estrangeira" not in set(nat["category"])                       # group of the foreign countries
    assert set(labels) == {"religion", "citizenship_country", "country_of_birth"}


@pytest.mark.skipif(not (hr.RAW / "h01_01_04_RH.html").is_file(), reason="run download_dzs_croatia_census2011_timeline.py")
def test_croatia_census2011():
    df, labels = hr.transform()
    d = _check(df, [2011], "hrvatska/")
    assert d.groupby("variable")["region_id"].nunique().eq(22).all()      # Croatia + 21 counties
    cit = set(d.loc[d["variable"] == "citizenship", "category"])
    assert "Hrvatsko, svega" in cit and not any(c.lower().startswith("od toga") for c in cit)
    assert labels["ethnicity"]["Hrvati"] == "Croats"
    birth = d[(d["variable"] == "country_of_birth") & (d["region_id"] == "HR")].set_index("category")["value"]
    assert birth.sum() == 4284889 and birth["Rođeni u Republici Hrvatskoj, svega"] == 3692499 and len(birth) == 9


@pytest.mark.skipif(not (hu.RAW / "WBS003_EG_2001.json").is_file(), reason="run download_ksh_hungary_timeline.py")
def test_hungary():
    df, labels = hu.transform()
    d = _check(df, [2001, 2011], "magyarorszag/")
    counts = d.groupby(["year", "variable", "level"])["region_id"].nunique()
    assert counts.xs("NUTS3", level="level").eq(20).all()
    assert counts.xs("LAU", level="level").eq(3155).all()                 # today's settlements in both years
    assert set(labels) == {"religion", "ethnicity", "mother_tongue", "language_at_home"}


import transform_czso_census2011_timeline as cz  # noqa: E402


def test_czechia_census2011():
    df, labels = cz.transform()
    d = _check(df, [2011], "cesko/")
    regions = set(d["region_id"])
    counts = d.groupby("variable")["region_id"].nunique()                 # country + 7 kraje + 3 cohesion regions
    assert counts.eq(23).all()
    assert {"CZ020", "CZ032", "CZ041", "CZ042", "CZ064", "CZ071", "CZ080",
            "CZ02", "CZ03", "CZ06", "CZ07", "CZ08"} <= regions             # military areas 2016: territory notes (Q168)
    assert "CZ04" in regions                                              # change only between its own kraje
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "CZ")].set_index("category")["value"]
    assert eth["národnost česká"] == 6711624 and eth[cz.RESIDUAL_ETHNICITY] > 0
    assert labels["religion"]["náboženské vyznání Církev římskokatolická"] == "Roman Catholic Church"
    mt = d[(d["variable"] == "mother_tongue") & (d["region_id"] == "CZ")].set_index("category")["value"]
    assert mt.sum() == 10436560 and mt["český"] == 9263300 and mt["vietnamský"] == 30830     # Tab. 614, 14 kraje
    assert mt["osoby se dvěma mateřskými jazyky"] == 259877 and mt[cz.RESIDUAL_LANGUAGE] == 18514
    prague = d[(d["variable"] == "mother_tongue") & (d["region_id"] == "CZ010")]["value"].sum()
    assert prague == 1268796
    ct = d[(d["variable"] == "citizenship_country") & (d["region_id"] == "CZ")].set_index("category")["value"]
    assert ct.sum() == mt.sum()                          # the 14 kraje of Tab. 614 (Q134 = B)
    ct = d[(d["variable"] == "citizenship_country") & (d["region_id"] == "CZ04")].set_index("category")["value"]
    assert cz.EU_CITIZENSHIP not in ct.index and not set(cz.CITIZENSHIP_GROUPS) & set(ct.index)   # subtotals
    assert ct[cz.DUAL] > 0 and labels["citizenship_country"]["Slovensko"] == "Slovakia"
    pc = d[(d["variable"] == "citizenship_country") & (d["region_id"] == "CZ010")].set_index("category")["value"]
    assert pc.sum() == 1268796 and pc[cz.CZECH_CITIZENSHIP] == 1080546 and pc["Vietnam"] == 11212


import transform_nsi_bulgaria_census2011_timeline as bg  # noqa: E402


def test_bulgaria_census2011():
    df, labels = bg.transform()
    d = _check(df, [2011], "balgariya/")
    assert d.groupby("variable")["region_id"].nunique().eq(35).all()     # country + 28 districts + 6 NUTS 2
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "BG")].set_index("category")["value"]
    assert eth["Българска"] == 5664624 and "Арменска" in eth             # finer national list
    assert "BG411" in set(d["region_id"]) and "BG412" in set(d["region_id"])   # Sofia city / Sofia district
    assert labels["religion"]["Източноправославно"] == "Eastern Orthodox"


import transform_gus_poland_census2011_timeline as pl  # noqa: E402


def test_poland_census2011():
    df, labels = pl.transform()
    d = _check(df, [2011], "polska/")
    regions = d.groupby("variable")["region_id"].nunique()
    national_only = ["citizenship", "country_of_birth"]                  # Tab9 / Tab10: country only
    assert regions.drop(national_only).eq(17).all() and regions[national_only].eq(1).all()   # country + 15 voivodeships
    pl0 = d[d["region_id"] == "PL"].set_index(["variable", "category"])["value"]
    assert pl0[("citizenship", "Nieposiadający obywatelstwa polskiego")] == 57456
    assert pl0[("country_of_birth", "inny kraj")] == 674866 and pl0["country_of_birth"].sum() == 38511824
    assert not set(d["region_id"]) & {"PL91", "PL92"}                    # Mazowieckie split in NUTS 2024
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "PL22")].set_index("category")["value"]
    assert eth["śląska"] == 722143 and "Inna niż polska" not in eth      # the subtotal is not an item
    assert all(e for v in labels.values() for e in v.values())


import transform_ins_romania_census2011_timeline as ro  # noqa: E402


@pytest.mark.skipif(not all((ro.RAW / f).is_file() for f in ("sR_Tab_8.xls", ro.PLACE_FILE, ro.BIRTH_FILE, ro.CIT_FILE)), reason="run download_ins_romania_census2011_timeline.py")
def test_romania_census2011():
    df, labels = ro.transform()
    d = _check(df, [2011], "romania/")
    regions = d.groupby("variable")["region_id"].nunique()
    assert regions.pop("country_of_birth") == 1 and regions.eq(51).all()   # country + 42 counties + 8 NUTS 2
    birth = d[d["variable"] == "country_of_birth"].set_index("category")["value"]
    assert set(d.loc[d["variable"] == "country_of_birth", "region_id"]) == {"RO"} and len(birth) == 23
    assert birth.sum() == 20121641 and birth["ROMANIA"] == 19971077 and birth["REPUBLICA MOLDOVA"] == 37370
    assert labels["country_of_birth"]["REGATUL UNIT AL MARII BRITANII SI IRLANDEI DE NORD"] == "United Kingdom"
    cit = d[d["variable"] == "citizenship_country"]
    cit0 = cit[cit["region_id"] == "RO"].set_index("category")["value"]
    assert cit0.sum() == 20121641 and cit0["CETATENI ROMANI"] == 20085616 and cit0["Fara cetatenie"] == 54
    assert cit0["Republica Moldova"] == 6775 and "TOTAL" not in cit0 and "China 1" not in cit0
    assert cit[cit["region_id"] == "RO11"]["value"].sum() == 2600132       # Nord-Vest, published row
    assert cit[(cit["region_id"] == "RO111") & (cit["category"] == "Italia")]["value"].item() == 145   # Bihor
    assert labels["citizenship_country"]["S.U.A."] == "United States"
    place = d[d["variable"] == "place_of_birth"]
    ro0 = place[place["region_id"] == "RO"].set_index("category")["value"]
    assert ro0["ALTA TARA"] == 150564 == birth.sum() - birth["ROMANIA"] and ro0["LOCALITATEA DE RECENZARE"] == 13880944
    assert place[place["level"] == "NUTS3"]["value"].sum() == 20121641 == place[place["level"] == "NUTS2"]["value"].sum()
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "RO124")].set_index("category")["share"]
    assert eth.idxmax() == "Maghiari"                                    # Harghita
    assert labels["ethnicity"]["Romani"] == "Romanians" and "Romano-catolica" in labels["religion"]


import transform_rzs_serbia_census2011_timeline as rs  # noqa: E402


def test_serbia_census2011():
    df, labels = rs.transform()
    d = _check(df, [2011], "srbija/")
    assert d.groupby("variable")["region_id"].nunique().eq(30).all()     # country + 4 regions + 25 areas
    rel = d[(d["variable"] == "religion") & (d["region_id"] == "RS")].set_index("category")["value"]
    assert "Свега хришћанска" not in rel and rel["Православна"] == 6079396
    assert rel["Not published (rest of «Christian, all»)"] == 45083      # subtotal minus its four parts
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "RS124")].set_index("category")["share"]
    assert eth.idxmax() == "Мађари"                                      # North Banat
    assert all(e for v in labels.values() for e in v.values())


import transform_monstat_montenegro_census2011_timeline as me  # noqa: E402


@pytest.mark.skipif(not (me.RAW / "O17_ethnicity.xls").is_file(),
                    reason="run download_monstat_montenegro_census2011_timeline.py")
def test_montenegro_census2011():
    df, labels = me.transform()
    d = _check(df, [2011], "crna_gora/")
    assert set(d["region_id"]) == {"ME", "ME00", "ME000"}                # one region at every NUTS level
    cit = d[(d["variable"] == "citizenship") & (d["region_id"] == "ME")].set_index("category")["value"]
    assert cit.sum() == 620029 and cit["Državljani Crne Gore"] == 571130  # "of which dual" is not a category
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "ME")].set_index("category")["value"]
    assert eth["Crnogorci"] == 278865 and labels["ethnicity"]["Regionalna pripadnost"] == "Regional affiliation"


import transform_instat_albania_census2011_timeline as al  # noqa: E402


@pytest.mark.skipif(not (al.RAW / "Census_P_1112.sq.json").is_file(),
                    reason="run download_instat_albania_census2011_timeline.py")
def test_albania_census2011():
    df, labels = al.transform()
    d = _check(df, [2011], "albania/")
    assert d.groupby("variable")["region_id"].nunique().eq(13).all()     # country + 12 prefectures
    cit = d[(d["variable"] == "citizenship") & (d["region_id"] == "AL")].set_index("category")["value"]
    assert cit.sum() == 2800138 and len(cit) == 4                        # country breakdowns not used
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "AL035")].set_index("category")["share"]
    assert eth.idxmax() == "Shqiptare" and labels["ethnicity"]["Greke"] == "Greek"


import transform_kas_kosovo as kas  # noqa: E402
import transform_kas_kosovo_census2011_timeline as xk  # noqa: E402


@pytest.mark.skipif(not (kas.RAW / "census2024_05.sq.json").is_file(), reason="run download_kas_kosovo.py")
def test_kosovo_census2011():
    df, labels = xk.transform()
    d = _check(df, [2011], "kosovo/")
    munis = d[d["level"] == "municipality"].groupby("variable")["region_id"].nunique()
    assert munis.eq(33).all()                                            # 38 minus the 4 northern ones and Mitrovicë
    assert "XK_11" not in set(d["region_id"]) and "XK002" not in set(d["region_id"])
    assert d[d["level"] == "NUTS3"].groupby("variable")["region_id"].nunique().eq(6).all()
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "XK")].set_index("category")["value"]
    assert eth.sum() == 1739825 and labels["ethnicity"]["Goran"] == "Gorani"
    pob = d[(d["variable"] == "place_of_birth") & (d["region_id"] == "XK")]
    assert pob["value"].sum() == 1739825 and len(pob) == 5               # parent item "Kosovo" not counted twice


import transform_armstat_armenia_census2001_timeline as am01  # noqa: E402
import transform_armstat_armenia_census2011_timeline as am  # noqa: E402


@pytest.mark.skipif(not (am.RAW / "national_hy_6.4.pdf").is_file(),
                    reason="run download_armstat_armenia_census2011_timeline.py")
def test_armenia_census2011():
    df, labels = am.transform()
    d = _check(df, [2011], "armenia/")
    assert set(d.loc[d["variable"] != "place_of_birth", "region_id"]) == {"AM"}      # national tables only
    assert d[d["variable"] == "place_of_birth"]["region_id"].nunique() == 12          # Armenia + 11 marzes
    eth = d[(d["variable"] == "ethnicity")].set_index("category")["value"]
    assert eth.sum() == 3018854 and eth["Եզդի"] == 35308
    mt = d[d["variable"] == "mother_tongue"].set_index("category")["value"]
    assert mt["Հունարեն"] == 332 and labels["mother_tongue"]["Անգլերեն"] == "English"   # column order differs by edition
    rel = d[d["variable"] == "religion"].set_index("category")["value"]
    assert rel.sum() == 3018854 and rel["Հայ առաքելական"] == 2796519                  # "follower" subtotal not counted


import transform_geostat_georgia_census2014_timeline as ge  # noqa: E402


@pytest.mark.skipif(not ge.have_raw(), reason="run download_geostat_georgia_census2014_timeline.py")
def test_georgia_census2014():
    df, labels = ge.transform()
    _check(df, [2014], "georgia/")
    country = df[df["level"] == "NUTS0"]                                 # the published GEORGIA row
    assert set(country["boundary_version"]) == {"GEADM2024"} and set(country["region_id"]) == {"GE", "GE12", "GE48"}
    gc = country[country["category"] != schema.NO_DATA_CATEGORY]
    assert gc.groupby("variable")["value"].sum().eq(3713804).all()
    assert {"country_of_birth", "citizenship_country"} <= set(gc["variable"])   # whole country only (tables 24, 26)
    birth = gc[gc["variable"] == "country_of_birth"].set_index("category")["value"]
    assert birth["საქართველო"] == 3616881 and len(birth) == 13             # the group of foreign countries is not an item
    assert labels["citizenship_country"]["ორმაგი მოქალაქეობა"] == "Dual citizenship"
    df = df[df["level"] != "NUTS0"]
    d = _check(df, [2014], "georgia/")
    assert d.groupby("variable")["region_id"].nunique().eq(11).all()     # Abkhazia and Tskhinvali not enumerated
    assert set(df.loc[df["category"] == schema.NO_DATA_CATEGORY, "region_id"]) == {"GE12", "GE48"}
    eth = d[d["variable"] == "ethnicity"].groupby("category")["value"].sum()
    assert eth.sum() == 3713804 and eth["ქართველი"] == 3224564 and labels["ethnicity"]["აზერბაიჯანელი"] == "Azerbaijanis"
    rel = d[d["variable"] == "religion"].groupby("category")["value"].sum()
    assert rel["მართლმადიდებელი"] == 3097573 and labels["religion"]["სომხური-სამოციქულო"] == "Armenian Apostolic"


import transform_bns_moldova_census2014_timeline as md14  # noqa: E402


@pytest.mark.skipif(not md14.have_raw(), reason="run download_bns_moldova_census2014_timeline.py")
def test_moldova_census2014():
    df, labels = md14.transform()
    _check(df, [2014], "moldova/")
    country = df[df["level"] == "NUTS0"]                                 # the published "Total" rows
    assert set(country["boundary_version"]) == {"MDADM2024"} and set(country["region_id"]) == {"MD", "MD-BD", "MD-SN"}
    mc = country[(country["category"] != schema.NO_DATA_CATEGORY) & (country["variable"] == "religion")]
    assert mc["value"].sum() == 2804801
    cit = country[(country["category"] != schema.NO_DATA_CATEGORY) & (country["variable"] == "citizenship")]
    assert cit["value"].sum() == 2804801 and len(cit) == 3              # whole country only; dual citizenship is an "of which"
    df = df[df["level"] != "NUTS0"]
    d = _check(df, [2014], "moldova/")
    assert d.groupby("variable")["region_id"].nunique().eq(35).all()     # Bender and the Left Bank not enumerated
    assert set(df.loc[df["category"] == schema.NO_DATA_CATEGORY, "region_id"]) == {"MD-BD", "MD-SN"}
    rel = d[d["variable"] == "religion"].groupby("category")["value"].sum()
    assert rel.sum() == 2804801 and rel["Ortodoxă"] == 2528152
    eth = d[d["variable"] == "ethnicity"].groupby("category")["value"].sum()
    assert eth["Moldoveni"] == 2068058                                   # counts rebuilt exactly from full-precision %
    mt = d[d["variable"] == "mother_tongue"].groupby("category")["value"].sum()
    assert mt["Moldovenească"] == 1544726


import transform_cystat_cyprus_census2011_timeline as cy11  # noqa: E402


@pytest.mark.skipif(not cy11.have_raw(), reason="run download_cystat_cyprus_census2011_timeline.py")
def test_cyprus_census2011():
    df, labels = cy11.transform()
    d = _check(df, [2011], "cyprus/")
    country, d = d[d["level"] == "NUTS0"], d[d["level"] != "NUTS0"]
    # Cyprus as a whole: the published all-districts figures, and religion (published for the country only)
    assert set(country["region_id"]) == {"CY"}
    assert set(country["variable"]) == {"country_of_birth", "citizenship_country", "main_language", "religion"}
    assert country.groupby("variable")["value"].sum().eq(840407).all()
    rel = country[country["variable"] == "religion"].set_index("category")["value"]
    assert rel["CHRISTIAN ORTHODOX"] == 748610 and rel["MUSLIM"] == 15279 and len(rel) == 11
    assert d.groupby("variable")["region_id"].nunique().eq(5).all()      # government-controlled districts
    assert (df.loc[df["region_id"] == "CY_DX", "category"] == schema.NO_DATA_CATEGORY).all()
    tot = d.groupby("variable")["value"].sum()
    assert tot.eq(840407).all()
    cob = d[d["variable"] == "country_of_birth"].groupby("category")["value"].sum()
    cit = d[d["variable"] == "citizenship_country"].groupby("category")["value"].sum()
    lang = d[d["variable"] == "main_language"].groupby("category")["value"].sum()
    assert cob["CYPRUS"] == 638124 and cit["CYPRIOTS*"] == 667398 and lang["Greek"] == 679833


import transform_makstat_north_macedonia_census2002_timeline as mk02  # noqa: E402


@pytest.mark.skipif(not mk02.have_raw(), reason="run download_makstat_north_macedonia_census2002_timeline.py")
def test_north_macedonia_census2002():
    df, labels = mk02.transform()
    d = _check(df, [2002], "severna_makedonija/")
    nat = d[d["region_id"] == "MK"].groupby("variable")["value"].sum()
    assert nat.eq(2022547).all() and set(nat.index) == {"ethnicity", "mother_tongue", "religion", "citizenship"}
    assert d[(d["variable"] == "ethnicity") & (d["level"] == "LAU")]["region_id"].nunique() == 80   # Kičevo merged
    assert set(d.loc[d["variable"] != "ethnicity", "level"]) == {"NUTS0", "NUTS2"}                  # 1996 municipalities
    eth = d[(d["variable"] == "ethnicity") & (d["region_id"] == "MK")].set_index("category")["value"]
    assert eth["Македонци"] == 1297981 and eth["Албанци"] == 509083
    rel = d[(d["variable"] == "religion") & (d["region_id"] == "MK")].set_index("category")["value"]
    assert rel["православни"] == 1310184


import transform_dzs_croatia_census2001_timeline as hr01  # noqa: E402


@pytest.mark.skipif(not hr01.have_raw(), reason="run download_dzs_croatia_census2001_timeline.py")
def test_croatia_census2001():
    df, labels = hr01.transform()
    d = _check(df, [2001], "hrvatska/")
    assert d[d["level"] == "NUTS3"].groupby("variable")["region_id"].nunique().eq(21).all()   # counties
    nat = d[d["level"] == "NUTS0"]
    assert nat.groupby("variable")["value"].sum().eq(4437460).all()
    eth = nat[nat["variable"] == "ethnicity"].set_index("category")["value"]
    rel = nat[nat["variable"] == "religion"].set_index("category")["value"]
    assert eth["Hrvati"] == 3977171 and rel["Katolička crkva"] == 3897332


import transform_nsi_bulgaria_census2001_timeline as bg01  # noqa: E402


@pytest.mark.skipif(not bg01.have_raw(), reason="run download_nsi_bulgaria_census2001_timeline.py")
def test_bulgaria_census2001():
    df, labels = bg01.transform()
    d = _check(df, [2001], "balgariya/")
    assert d[d["level"] == "NUTS3"].groupby("variable")["region_id"].nunique().eq(28).all()   # oblasti
    nat = d[d["level"] == "NUTS0"]
    assert nat.groupby("variable")["value"].sum().eq(7928901).all()                          # whole population
    eth = nat[nat["variable"] == "ethnicity"].set_index("category")["value"]
    rel = nat[nat["variable"] == "religion"].set_index("category")["value"]
    assert eth["Българска"] == 6655210 and rel["Мюсюлманско"] == 966978


def _df(module):
    out = module.transform()
    return out[0] if isinstance(out, tuple) else out


def _national(d, variable):
    nat = d[(d["level"] == "NUTS0") & (d["variable"] == variable)]
    return nat.set_index("category")["value"]


import transform_nrs_scotland_census2011_timeline as sco11  # noqa: E402
import transform_nisra_ni_census2011_timeline as ni11  # noqa: E402


@pytest.mark.skipif(not sco11.have_raw(), reason="run download_nrs_scotland_census2011_timeline.py")
def test_scotland_census2011():
    _check(_df(sco11), [2011], "uk/")


@pytest.mark.skipif(not ni11.have_raw(), reason="run download_nisra_ni_census2011_timeline.py")
def test_northern_ireland_census2011():
    _check(_df(ni11), [2011], "uk/")


import transform_elstat_greece_census2011_timeline as el11  # noqa: E402


@pytest.mark.skipif(not el11.have_raw(), reason="run download_elstat_greece_census2011_timeline.py")
def test_greece_census2011():
    d = _check(_df(el11), [2011], "ellada/")
    ctz = _national(d, "citizenship_country")
    assert ctz.sum() == 10816286 and ctz["Ελλάδα(1)"] == 9904286
    nd = _df(el11)
    assert set(nd[nd["category"] == schema.NO_DATA_CATEGORY]["region_id"]) >= {"EL527"}   # Mount Athos


import transform_destatis_germany_zensus2011_timeline as de11  # noqa: E402


@pytest.mark.skipif(not de11.have_raw(), reason="run download_destatis_germany_zensus2011_timeline.py")
def test_germany_zensus2011():
    d = _check(_df(de11), [2011], "deutschland/")
    assert {"religion", "citizenship_group", "country_of_birth_group", "citizenship_country", "country_of_birth"} <= set(d["variable"])
    assert (d["level"] == "LAU").any()


import transform_rosstat_russia_vpn2010_timeline as ru10  # noqa: E402


@pytest.mark.skipif(not ru10.have_raw(), reason="run download_rosstat_russia_vpn2010_timeline.py")
def test_russia_census2010():
    df = _df(ru10)
    d = _check(df, [2010], "russia/")
    assert "RU-ARK" not in set(d["region_id"])
    assert d[d["region_id"] == "RU-MOW"].groupby("variable")["value"].sum().eq(11738547).all()


import transform_czso_czechia_census2001_timeline as cz01  # noqa: E402
import transform_gus_poland_census2002_timeline as pl02  # noqa: E402


@pytest.mark.skipif(not cz01.have_raw(), reason="run download_czso_czechia_census2001_timeline.py")
def test_czechia_census2001():
    d = _check(_df(cz01), [2001], "cesko/")
    eth, rel = _national(d, "ethnicity"), _national(d, "religion")
    assert eth.sum() == 10230060 and eth["česká"] == 9249777 and rel["Církev římskokatolická"] == 2740780


@pytest.mark.skipif(not pl02.have_raw(), reason="run download_gus_poland_census2002_timeline.py")
def test_poland_census2002():
    d = _check(_df(pl02), [2002], "polska/")
    eth, cob = _national(d, "ethnicity"), _national(d, "country_of_birth")
    assert eth.sum() == 38230080 and eth["Polska"] == 36983720 and cob["Urodzeni w Polsce"] == 36871281


import transform_ins_romania_census2002_timeline as ro02  # noqa: E402
import transform_rzs_serbia_census2002_timeline as rs02  # noqa: E402


@pytest.mark.skipif(not ro02.have_raw(), reason="run download_ins_romania_census2002_timeline.py")
def test_romania_census2002():
    eth = _national(_check(_df(ro02), [2002], "romania/"), "ethnicity")
    assert eth.sum() == 21680974 and eth["Romani"] == 19399597 and eth["Maghiari"] == 1431807


@pytest.mark.skipif(not rs02.have_raw(), reason="run download_rzs_serbia_census2002_timeline.py")
def test_serbia_census2002():
    d = _check(_df(rs02), [2002], "srbija/")
    eth = _national(d, "ethnicity")
    assert eth.sum() == 7498001 and eth["Срби"] == 6212838
    assert _national(d, "religion")["Православна"] == 6371584 and _national(d, "mother_tongue")["Српски"] == 6620699


import transform_census_us_decennial_timeline as usdec  # noqa: E402


@pytest.mark.skipif(not usdec.have_raw(), reason="run download_census_us_decennial_timeline.py")
def test_us_decennial():
    d = _check(_df(usdec), [2000, 2010], "eeuu/")
    tot = d[(d["level"] == "state") & (d["region_id"] != "72")].groupby("year")["value"].sum()   # 50 states + DC
    assert tot[2010] == 308745538 and tot[2000] == 281421906


import transform_lsd_lithuania_census_timeline as lt_cen  # noqa: E402
import transform_stat_estonia_census_timeline as ee_cen  # noqa: E402
import transform_csp_latvia_census_timeline as lv_cen  # noqa: E402


@pytest.mark.skipif(not lt_cen.have_raw(), reason="run download_lsd_lithuania_census_timeline.py")
def test_lithuania_censuses():
    d = _check(_df(lt_cen), [2001, 2011], "lietuva/")
    nat = d[(d["level"] == "NUTS0") & (d["variable"] == "ethnicity")].groupby("year")["value"].sum()
    assert nat[2001] == 3483972 and nat[2011] == 3043429
    assert d[d["level"] == "LAU"]["region_id"].nunique() == 60


@pytest.mark.skipif(not ee_cen.have_raw(), reason="run download_stat_estonia_census_timeline.py")
def test_estonia_censuses():
    d = _check(_df(ee_cen), [2000, 2011], "estonia/")
    nat = d[(d["level"] == "NUTS0") & (d["variable"] == "ethnicity")].groupby("year")["value"].sum()
    assert nat[2000] == 1370052 and nat[2011] == 1294455
    rel = d[(d["level"] == "NUTS0") & (d["variable"] == "religion")].groupby("year")["value"].sum()
    assert rel[2000] == 1121141 and rel[2011] == 1094564                  # aged 15 and over


@pytest.mark.skipif(not lv_cen.have_raw(), reason="run download_csp_latvia_census_timeline.py")
def test_latvia_censuses():
    d = _check(_df(lv_cen), [2000, 2011], "latvija/")
    nat = d[(d["level"] == "NUTS0") & (d["variable"] == "ethnicity")].groupby("year")["value"].sum()
    assert nat[2000] == 2377383 and nat[2011] == 2070371
    assert d[d["level"] == "LAU"]["region_id"].nunique() == 7              # state cities


import transform_susr_slovakia_census_timeline as sk_cen  # noqa: E402


@pytest.mark.skipif(not sk_cen.have_raw(), reason="run download_susr_slovakia_census_timeline.py")
def test_slovakia_censuses():
    d = _check(_df(sk_cen), [1991, 2001, 2011], "slovensko/")            # 1991: shown at year 2000 (Q125)
    eth = d[(d["level"] == "NUTS0") & (d["variable"] == "ethnicity")]
    tot = eth.groupby("year")["value"].sum()
    assert tot[1991] == 5274335 and tot[2001] == 5379455 and tot[2011] == 5397036
    assert d[d["year"] == 1991].groupby("variable")["region_id"].nunique().eq(13).all()   # country, 4 areas, 8 kraje
    e01 = eth[eth["year"] == 2001].set_index("category")["value"]
    assert e01["Slovenská"] == 4614854 and e01["Maďarská"] == 520528
    lau = d[d["level"] == "LAU"].groupby("year")["region_id"].nunique()
    assert 2001 not in lau and lau[2011] == 2926


import transform_ssb_norway_timeline as no_tl  # noqa: E402
import transform_surs_slovenia_timeline as si_tl  # noqa: E402


@pytest.mark.skipif(not no_tl.have_raw(), reason="run download_ssb_norway_timeline.py")
def test_norway_registers():
    d = _check(_df(no_tl), list(range(2000, 2026)), "norge/")
    y2000 = d[d["year"] == 2000]                           # first timeline position (Q125): Norway only
    assert set(y2000["region_id"]) == {"NO"}
    assert set(y2000["variable"]) == {"citizenship_country", "foreign_born_country_of_birth"}
    ctz = d[(d["variable"] == "citizenship_country") & (d["region_id"] == "NO") & (d["year"] == 2001)].set_index("category")["value"]
    assert ctz["Norway"] == 4319099
    lau = d[(d["level"] == "LAU") & (d["variable"] == "citizenship_country")].groupby("year")["region_id"].nunique()
    assert lau.to_dict() == {2016: 309, 2017: 310, 2018: 313, 2019: 313, **{y: 355 for y in range(2020, 2024)},
                             2024: 357, 2025: 357}
    oslo = d[(d["region_id"] == "NO_0301") & (d["year"] == 2016)].set_index("category")["value"]
    assert oslo["Poland"] == 15091


@pytest.mark.skipif(not si_tl.have_raw(), reason="run download_surs_slovenia_timeline.py")
def test_slovenia_foreigners():
    d = _check(_df(si_tl), [y for y in range(2011, 2026) if y not in si_tl.SKIP_YEARS], "eslovenia/")
    si11 = d[(d["region_id"] == "SI") & (d["year"] == 2011)].set_index("category")["value"]
    assert si11["Nekdanja Jugoslavija"] == 72595
    n3 = set(d[(d["level"] == "NUTS3") & (d["year"] == 2011)]["region_id"])
    assert len(n3) == 12 and not n3 & {"SI034", "SI035", "SI036", "SI041"}   # these on SI-HIST units (Q168)


import transform_czso_handbook2012_timeline as czh  # noqa: E402


@pytest.mark.skipif(not (czh.RAW / "4032130117.xls").is_file(), reason="run download_czso_handbook2012_timeline.py")
def test_czechia_mother_tongue_2001():
    d = _check(_df(czh), [2001], "cesko/")
    assert set(d["region_id"]) == {"CZ"} and set(d["variable"]) == {"mother_tongue"}
    tot = d.groupby("year")["value"].sum()
    assert tot[2001] == 10230060
    y01 = d[d["year"] == 2001].set_index("category")["value"]
    assert y01["Český"] == 9707397 and "Maďarský" not in y01.index      # not published separately in 2001
    table = dict((cz_, v) for cz_, v, _ in czh.blocks()[2011])            # 2011 block: equals Tab. 614 (below)
    assert table["Český"] == 9263300 and table["Celkem"] == 10436560


import transform_ksh_hungary_birthplace_timeline as hub  # noqa: E402


@pytest.mark.skipif(not (hub.RAW / "04_02_01_18.xls").is_file(), reason="run download_ksh_hungary_birthplace_timeline.py")
def test_hungary_birthplace_2001_2011():
    d = _check(_df(hub), [2001, 2011], "magyarorszag/")
    assert set(d["region_id"]) == {"HU"} and set(d["variable"]) == {"country_of_birth"}
    tot = d.groupby("year")["value"].sum()
    assert tot[2001] == 10198315 and tot[2011] == 9937628
    y11 = d[d["year"] == 2011].set_index("category")["value"]
    assert y11["Románia"] == 176550 and y11["Magyarország"] == 9544643 and len(y11) == 14
    assert "Külföld együtt" not in y11.index and sorted(d[d["year"] == 2001]["value"]) == [283951, 9914364]


def test_spaced_thousands():
    """Rows printed with a space as thousands separator are cut by their own arithmetic (total = sum of the rest)."""
    assert am01.spaced("40 620 5 278 31 310 230 0 3 802".split(), 6, "x") == [40620, 5278, 31310, 230, 0, 3802]
    assert am01.spaced("1 633 291 0 629 692 21".split(), 6, "x") == [1633, 291, 0, 629, 692, 21]
    with pytest.raises(ValueError):
        am01.spaced("1 633 291 0 629 692 22".split(), 6, "x")


@pytest.mark.skipif(not am01.have_raw(), reason="run download_armstat_armenia_census2001_timeline.py")
def test_armenia_census2001():
    df, labels = am01.transform()
    d = _check(df, [2001], "armenia/")
    assert set(d["region_id"]) == {"AM"} and set(d["level"]) == {"NUTS0"}
    assert d.groupby("variable")["value"].sum().to_dict() == {
        "citizenship_country": 3213011, "ethnicity": 3213011, "mother_tongue": 3213011, "place_of_birth": 3213011}
    v = d.set_index(["variable", "category"])["value"]
    assert v["ethnicity", "Armenians"] == 3145354 and v["ethnicity", "Yezed"] == 40620          # table 5.2
    assert v["mother_tongue", "Russian"] == 29563 and v["citizenship_country", "Without citizenship"] == 13951
    assert v["place_of_birth", "RA"] == 2927306 and v["place_of_birth", "Azerbaijan"] == 115689  # table 6.3
    assert labels["place_of_birth"]["RA"] == "Armenia" and labels["ethnicity"]["Yezed"] == "Yezidi"



def test_portugal_religion_1991():
    import transform_ine_portugal_census_historical_timeline as pthist
    df, labels = pthist.transform()
    d = _check(df, [1991], "portugal/")
    assert set(d["variable"]) == {"religion"}
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 3, "NUTS3": 29}
    assert set(d.loc[d["level"] == "NUTS2", "region_id"]) == {"PT20", "PT30", "PT-HIST-1"}
    assert set(d.loc[d["level"] == "NUTS3", "boundary_version"]) == {"PTDIS2024"}
    # the districts and islands add up to Portugal for every group (nothing dropped or double counted)
    units = d[d["level"] == "NUTS3"].groupby("category")["value"].sum()
    nation = d[d["level"] == "NUTS0"].set_index("category")["value"]
    assert (units.sort_index() == nation.sort_index()).all()
    assert labels["religion"]["Sem religião"].startswith("No religion, no answer or not asked")


import transform_regionalstatistik_germany_citizenship_timeline as de00  # noqa: E402


@pytest.mark.skipif(not de00.have_raw(), reason="see download_regionalstatistik_germany_citizenship_timeline.py")
def test_germany_citizenship_2000():
    df = _df(de00)
    d = _check(df, [2000], "deutschland/")
    nat = _national(d, "citizenship")
    assert nat["deutsch"] == 74991972 and nat["ausländisch"] == 7267568
    have = set(d["region_id"])
    assert {"DE21", "DED2", "DEA2"} <= have and len(have & {r for r in have if len(r) == 4}) == 38
    # today's Kreise with no figure for their present territory stay 'no data'
    nd = set(df[(df["category"] == schema.NO_DATA_CATEGORY)]["region_id"])
    assert {"DE91C", "DEA2D", "DEG0R", "DE80J", "DE80O"} <= nd and not {"DE91C", "DEG0R"} & have
    assert d[d["region_id"] == "DED42"]["value"].sum() == 417201   # Erzgebirgskreis, recomputed for 2000


import transform_istat_italy_seriestoriche_timeline as it91  # noqa: E402


@pytest.mark.skipif(not it91.have_raw(), reason="run download_istat_italy_seriestoriche_timeline.py")
def test_italy_citizenship_1991():
    df = _df(it91)
    d = _check(df, [1991], "italia/")
    assert d["region_id"].nunique() == 21 and set(d["level"]) == {"NUTS2"}
    pie = d[d["region_id"] == "ITC1"].set_index("category")["value"]
    assert pie["Stranieri residenti"] == 24709 and pie.sum() == 4302565
    nd = set(df[df["category"] == schema.NO_DATA_CATEGORY]["region_id"])
    # Marche 1991 is drawn as its historic unit (IT-HIST-ITI3); Emilia-Romagna carries its figure with a territory
    # note for the Montefeltro municipalities (Q168)
    assert "ITI3" in nd and "ITH5" not in nd and "IT-HIST-ITI3" in set(d["region_id"])


import transform_acs1_timeline as acs1  # noqa: E402


@pytest.mark.skipif(not acs1.have_raw(), reason="run download_acs1_timeline.py")
def test_acs1_yearly():
    d = _check(acs1.transform(), [2022, 2023, 2024], "eeuu/")
    assert set(d["level"]) == {"state", "nation"}                           # 1-year counties: only the large ones
    assert d.loc[d["level"] == "nation", "region_id"].eq("US").all()        # the published U.S. record
    race = d[d["variable"] == "race_hispanic_origin"]
    assert race.groupby("year")["region_id"].nunique().eq(53).all()        # 50 states, DC, Puerto Rico + US
    pr = d[(d["region_id"] == "72") & (d["variable"] == "citizenship")]
    assert set(pr["year"]) == {2022, 2023, 2024}                           # Puerto Rico from B05001PR
