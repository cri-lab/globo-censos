"""Bulgarian National Assembly election 2026 (Central Election Commission, CIK; Q164)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import schema  # noqa: E402
import transform_cik_bg_ns as bg  # noqa: E402


@pytest.mark.skipif(not (bg.RAW / f"votes_{bg.DATE}.txt").is_file(), reason="run download_cik_bg_ns.py")
def test_bulgaria_2026():
    df, labels, fams = bg.build()
    d = df[df["category"] != schema.NO_DATA_CATEGORY]
    assert d.groupby("level")["region_id"].nunique().to_dict() == {"NUTS0": 1, "LAU": 265}   # every municipality
    nat = d[d["region_id"] == "BG"].set_index("category")["value"]
    # National result published by the CIK (abroad included)
    assert nat["ПРОГРЕСИВНА БЪЛГАРИЯ"] == 1_444_920 and nat["ГЕРБ-СДС"] == 433_755
    assert nat["КОАЛИЦИЯ ПРОДЪЛЖАВАМЕ ПРОМЯНАТА – ДЕМОКРАТИЧНА БЪЛГАРИЯ"] == 408_846
    # Stations abroad count only for the country
    lau = d[d["level"] == "LAU"].groupby("category")["value"].sum()
    assert lau["ПРОГРЕСИВНА БЪЛГАРИЯ"] < nat["ПРОГРЕСИВНА БЪЛГАРИЯ"]
    assert d.groupby("region_id")["share"].sum().sub(1).abs().max() < 1e-9
    assert not [v for v in labels.values() if re.search("[Ѐ-ӿ]", v)]                 # English names only
    assert fams[bg.COUNTRY]["ГЕРБ-СДС"] != "Unaligned"                                 # linked to EU-NED
