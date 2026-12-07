"""Russia, 2002 census (Rosstat VPN-2002, Volume 4) for the timeline (QUESTIONS.md Q84)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_boundaries_russia_subjects as tbr  # noqa: E402
import transform_rosstat_russia_vpn2002_timeline as ru02  # noqa: E402

pytestmark = pytest.mark.skipif(not ru02.have_raw(), reason="run download_rosstat_russia_vpn2002_timeline.py")


@pytest.fixture(scope="module")
def result():
    return ru02.transform()


def test_partitions_and_geography(result):
    df, _ = result
    assert set(df["year"]) == {2002} and set(df["source_id"]) == {ru02.SOURCE_ID}
    assert set(df["region_id"]) == set(tbr.SUBJECTS) | {tbr.COUNTRY_ID}  # + Russia as one unit (RUADM2017)
    assert set(df["variable"]) == {"ethnicity", "citizenship_country"}
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    sums = d.groupby(["region_id", "variable"])["share"].sum()
    assert ((sums - 1).abs() < 1e-9).all()
    # Units that are not a 2002 subject on the map's boundaries are 'no data', never split or subtracted.
    nd = df[df["category"] == schema.NO_DATA_CATEGORY]
    sub = nd[nd["region_id"] != tbr.COUNTRY_ID]
    assert set(sub["region_id"]) == {"RU-ARK", "RU-MOW", "RU-MOS"} and set(d["region_id"]).isdisjoint(sub["region_id"])
    # Russia as one unit: nationality from Table 1, citizenship 'no data' (no whole-Federation table in the files).
    ru = df[df["region_id"] == tbr.COUNTRY_ID]
    assert set(ru.loc[ru["category"] == schema.NO_DATA_CATEGORY, "variable"]) == {"citizenship_country"}
    assert abs(ru.loc[ru["variable"] == "ethnicity", "share"].sum() - 1) < 1e-9
    # Same base in both variables; citizens of Russia are the majority everywhere.
    totals = d.groupby(["region_id", "variable"])["value"].sum().unstack()
    assert (totals["ethnicity"] == totals["citizenship_country"]).all()
    cit = d[d["variable"] == "citizenship_country"]
    assert set(cit.loc[cit.groupby("region_id")["share"].idxmax(), "category"]) == {ru02.RUSSIAN_CITIZENS}


def test_totals_match_the_publication(result):
    df, _ = result
    nat = ru02.nationality_blocks()
    top = min(b for b, _, _ in nat.values())
    assert sum(t for b, t, _ in nat.values() if b == top) == ru02.national_total()
    eth = df[df["variable"] == "ethnicity"].groupby("region_id")["value"].sum()
    # Perm Krai = the 2002 Perm Oblast, which already includes the Komi-Permyak AO (published inside it).
    assert eth["RU-PER"] == nat[ru02.key("Пермская область")][1] > nat[ru02.key("Коми-Пермяцкий автономный округ")][1]
    assert eth["RU-NEN"] == nat[ru02.key("Ненецкий автономный округ")][1]


def test_categories_as_published(result):
    df, labels = result
    eth = set(df.loc[df["variable"] == "ethnicity", "category"])
    assert {"Русские", ru02.OTHER_NAT, ru02.NOT_STATED_NAT} <= eth
    assert "Казаки" not in eth                     # sub-group counted inside «Русские»
    cit = df[df["variable"] == "citizenship_country"]
    assert not set(cit["category"]) & {ru02.FOREIGN, ru02.CIS, ru02.OTHER}   # group subtotals dropped
    assert (cit.loc[cit["category"] == ru02.OTHER_REST, "value"] > 0).all()
    assert labels["citizenship_country"][ru02.RUSSIAN_CITIZENS] == "Citizens of Russia"
