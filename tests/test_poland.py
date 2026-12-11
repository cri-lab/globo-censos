"""Tests for the GUS Poland census 2021 transform (national-ethnic identity, language at home, religion)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import schema  # noqa: E402
import transform_gus_poland as pl  # noqa: E402

BOOKS = [pl.RAW / pl.MULTI[v]["book"] for v in pl.MULTI] + [pl.RAW / pl.REL["book"]]
needs_raw = pytest.mark.skipif(not all(p.exists() for p in BOOKS), reason="GUS workbooks missing")


def test_clean_and_indent():
    assert pl.clean("Inna niż polska\n       w tym:") == "Inna niż polska"
    assert pl.clean("Ogółem1") == "Ogółem"
    assert pl.indent("       śląska") == 7
    assert pl.GMINA_PREFIX.sub("", "gm. m-w. Nowogrodziec") == "Nowogrodziec"
    assert pl.GMINA_PREFIX.sub("", "gm. m. Bolesławiec") == "Bolesławiec"


def test_religion_partition_residual_and_leaves():
    e = [("Ogółem", 100, 1), ("Udzielający odpowiedzi na pytanie o wyznanie", 80, 2),
         ("należący do wyznania", 70, 3), ("chrześcijaństwo", 65, 4), ("A", 60, 7), ("B", 4, 7),
         ("islam", 2, 4), ("nienależący do żadnego wyznania", 10, 3),
         ("Odmawiający odpowiedzi na pytanie o wyznanie", 20, 2)]
    p = pl.religion_partition("X", e)
    assert p["items"]["A"] == 60 and p["items"]["islam"] == 2 and "chrześcijaństwo" not in p["items"]
    assert p["items"][pl.NOT_PUBLISHED_THRESHOLD] == 4       # 70 - (60 + 4 + 2)
    assert p["items"]["Nie ustalono"] == 0
    with pytest.raises(ValueError):                          # head rows that do not add up
        pl.religion_partition("X", e[:-1])


def test_multi_rows_share_of_responses():
    b = dict(major=90, items={"śląska": 30}, undet=0)
    rows = pl.multi_rows("ethnicity", b, ("PL", "NUTS0", "NUTS2024"))
    assert {r["category"]: r["share"] for r in rows} == {"Polska": 0.75, "śląska": 0.25}


def test_multi_rows_gmina_residual_below_threshold():
    # Grabów-like block: Polska 5496, "Inna niż polska" 20, nothing listed -> residual 20 in the denominator
    b = dict(major=5496, other=20, items={}, undet=0)
    rows = {r["category"]: r for r in pl.multi_rows("ethnicity", b, ("PL_X", "LAU", "LAU2024"), residual=True)}
    assert rows[pl.NOT_PUBLISHED_THRESHOLD]["value"] == 20 and rows["Polska"]["value"] == 5496
    assert rows["Polska"]["share"] == pytest.approx(5496 / 5516)
    assert abs(sum(r["share"] for r in rows.values()) - 1) < 1e-12
    # multiple response: listed items above the subtotal -> 0 (lower bound); absent subtotal -> no residual
    assert pl.below_threshold(dict(other=20, items={"śląska": 15, "niemiecka": 12})) == 0
    assert pl.below_threshold(dict(other=30, items={"śląska": 15})) == 15
    assert pl.below_threshold(dict(other=None, items={})) == 0
    # upper levels: no residual even with a subtotal
    rows = pl.multi_rows("ethnicity", b, ("PL", "NUTS0", "NUTS2024"))
    assert [r["category"] for r in rows] == ["Polska"]


@needs_raw
def test_transform_levels_and_partitions():
    df = pl.transform()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    for var in ("ethnicity", "language_at_home", "religion"):
        v = d[d["variable"] == var]
        assert v.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "NUTS2": 16, "NUTS3": 73, "LAU": 2477}  # NUTS3 = sum of gminas (Q51)
        assert ((v.groupby("region_id")["share"].sum() - 1).abs() < 1e-9).all()
        assert not set(v["region_id"]) & {"PL91", "PL92"}    # Mazowieckie spans two NUTS2 regions
    eth = d[d["variable"] == "ethnicity"].set_index(["region_id", "category"])["value"]
    assert eth[("PL", "śląska")] == 596224 and eth[("PL", "Polska")] == 37595069   # GUS TABL. 1
    g = d[(d["variable"] == "ethnicity") & (d["region_id"] == "PL_1005101190404")].set_index("category")  # Grabów
    assert g["value"].to_dict() == {"Polska": 5496, pl.NOT_PUBLISHED_THRESHOLD: 20}
    assert g.loc["Polska", "share"] == pytest.approx(5496 / 5516, abs=1e-12)
    up = d[d["level"].isin(["NUTS0", "NUTS2"]) & d["variable"].isin(list(pl.MULTI))]
    assert pl.NOT_PUBLISHED_THRESHOLD not in set(up["category"])   # country/voivodeship unchanged
    rel = d[(d["variable"] == "religion") & (d["region_id"] == "PL")].set_index("category")["value"]
    assert rel.sum() == 38036118 and pl.NOT_PUBLISHED_THRESHOLD not in rel.index


def test_nuts3_is_the_sum_of_its_gminas_and_incomplete_subregions_stay_out():
    import pandas as pd
    import transform_gus_poland as tp

    reg = pd.DataFrame({"boundary_version": ["LAU2024"] * 3, "region_id": ["PL_A", "PL_B", "PL_C"]})
    lau_to_nuts3 = {"PL_A": "PL911", "PL_B": "PL911", "PL_C": "PL912"}

    def row(rid, level, cat, v):
        return dict(region_id=rid, level=level, boundary_version="x", year=2021, layer="religion",
                    variable="religion", category=cat, value=v, share=None, source_id=tp.SOURCE_ID)

    rows = [row("PL", "NUTS0", "b", 9), row("PL", "NUTS0", "a", 9),
            row("PL_A", "LAU", "a", 3), row("PL_A", "LAU", "b", 1), row("PL_B", "LAU", "a", 4)]
    out = tp.nuts3_sums(rows, lau_to_nuts3, reg)
    assert [(r["region_id"], r["category"], r["value"]) for r in out] == [("PL911", "b", 1), ("PL911", "a", 7)]
    assert abs(sum(r["share"] for r in out) - 1) < 1e-12
