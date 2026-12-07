"""Russia, 2020 census (Rosstat VPN-2020) and the federal subjects of European Russia (geoBoundaries RUS ADM1)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_russia_subjects as tbr  # noqa: E402
import transform_rosstat_vpn2020 as tr  # noqa: E402

PROCESSED = schema.PROCESSED_DIR / "russia_rosstat_vpn2020.csv"
CATALOG = schema.BOUNDARIES_DIR / "RUSUBJ2017.regions.csv"


def test_nationality_name_drops_the_list_of_self_designations():
    assert tr.nationality_name("Абазины (абаза)") == "Абазины"
    # Nested or unclosed lists, as printed in some sheets.
    assert tr.nationality_name("Грузины (турко-грузины (с языком грузинским))") == "Грузины"
    assert tr.nationality_name("Азербайджанцы (азер, азери, бакинцы, тюрк (с языком азербайджанским)") == "Азербайджанцы"
    # A parenthesis that is part of the name stays.
    assert tr.nationality_name("Якуты (саха) (есейские якуты)") == "Якуты (саха)"
    assert tr.nationality_name(tr.NOT_STATED_NAT) == tr.NOT_STATED_NAT


def test_subject_list_follows_the_ural_criterion():
    assert len(tbr.SUBJECTS) == 60
    # Ural federal district: only the subjects touching the Urals; Kurgan and Tyumen stay out.
    assert tbr.URAL_ADDITIONS <= set(tbr.SUBJECTS)
    assert not {"RU-KGN", "RU-TYU"} & set(tbr.SUBJECTS)
    # Never Siberia or the Far East.
    assert not {"RU-OMS", "RU-NVS", "RU-KYA", "RU-SA"} & set(tbr.SUBJECTS)


def test_catalog_matches_the_subject_list():
    if not CATALOG.is_file():
        pytest.skip("run pipeline/transform_boundaries_russia_subjects.py")
    cat = pd.read_csv(CATALOG, dtype=str)
    assert sorted(cat["region_id"]) == sorted(tbr.SUBJECTS)
    assert set(cat["level"]) == {"subject"} and set(cat["country"]) == {"RU"}


def test_processed_file_partitions_each_total():
    if not PROCESSED.is_file():
        pytest.skip("run pipeline/transform_rosstat_vpn2020.py")
    df = schema.coerce(schema.read_table(PROCESSED))
    assert set(df["region_id"]) == set(tbr.SUBJECTS) | {tbr.COUNTRY_ID}  # + Russia as one unit (RUADM2017)
    assert set(df["variable"]) == {"ethnicity", "mother_tongue", "citizenship_country"}
    sums = df.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    # Same base in both variables of a subject: the whole population of Table 1.
    totals = df.groupby(["region_id", "variable"])["value"].sum().unstack()
    assert (totals["ethnicity"] == totals["mother_tongue"]).all()
    assert (totals["ethnicity"] == totals["citizenship_country"]).all()
    # Citizens of Russia are the majority in every subject.
    cit = df[df["variable"] == "citizenship_country"]
    top = cit.loc[cit.groupby("region_id")["share"].idxmax(), "category"]
    assert set(top) == {tr.RUSSIAN_CITIZENS}
    # The not-stated rows are kept as categories (zero rows are not written: Chechnya publishes none).
    for var, cat in (("ethnicity", tr.NOT_STATED_NAT), ("mother_tongue", tr.NOT_STATED_LANG)):
        assert len(set(df[(df["variable"] == var) & (df["category"] == cat)]["region_id"])) >= 55
    eth = df[df["variable"] == "ethnicity"]
    assert set(eth.loc[eth["category"].str.contains(r"\(", regex=True), "category"]) <= {
        "Якуты (саха)", "Указавшие другие ответы о национальной принадлежности (не перечисленные выше)"}
