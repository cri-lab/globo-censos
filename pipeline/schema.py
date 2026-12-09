"""Schema of the common long format (see CLAUDE.md)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
BOUNDARIES_DIR = ROOT / "data" / "boundaries"
RAW_DIR = ROOT / "data" / "raw"

COLUMNS = [
    "region_id", "level", "boundary_version", "year", "layer",
    "variable", "category", "value", "share", "source_id",
]
LAYERS = ("culture", "religion", "language", "politics")
# Explicit gap marker: one row per (region, layer, variable, year) with this
# category and empty value/share. Never estimated (rule 3).
NO_DATA_CATEGORY = "no data"
# Explicit residual for suppressed cells whose region total IS published (QUESTIONS.md Q16 = B):
# value = published total - sum of the published items (a difference of official figures, never an
# estimate of the hidden items). Shown in the panel; never paints or hatches (config/palette.yaml).
NOT_PUBLISHED_UNCERTAIN = "Not published (too uncertain)"
NOT_PUBLISHED_CONFIDENTIAL = "Not published (confidential)"
SHARE_TOLERANCE = 0.005
KEY_COLS = ["region_id", "layer", "variable", "year"]

DTYPES = {
    "region_id": "string", "level": "string", "boundary_version": "string",
    "year": "Int64", "layer": "string", "variable": "string",
    "category": "string", "value": "Float64", "share": "Float64",
    "source_id": "string",
}


def read_table(path: Path) -> pd.DataFrame:
    """Read a common-format CSV or Parquet file with the expected dtypes."""
    path = Path(path)
    if path.suffix == ".parquet":
        df = pd.read_parquet(path)
    else:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])
    return coerce(df)


def coerce(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    out = df[COLUMNS].copy()
    for col, dt in DTYPES.items():
        if dt in ("Int64", "Float64"):
            out[col] = pd.to_numeric(out[col], errors="coerce").astype(dt)
        else:
            out[col] = out[col].astype(dt)
    return out


HIDDEN_SOURCES_FILE = Path(__file__).resolve().parents[1] / "config" / "hidden_sources.yaml"


def shown_variables(path: Path = HIDDEN_SOURCES_FILE) -> dict[str, set[str]]:
    """Variables of hidden sources that are drawn after all (config/hidden_sources.yaml `shown_variables`)."""
    if not path.is_file():
        return {}
    import yaml
    raw = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("shown_variables") or {}
    return {str(k): set(v or []) for k, v in raw.items()}


def hidden_sources(path: Path = HIDDEN_SOURCES_FILE) -> set[str]:
    """Source ids kept in data/processed but not drawn on the map (config/hidden_sources.yaml, QUESTIONS.md Q77)."""
    if not path.is_file():
        return set()
    import yaml
    return set((yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("hidden_sources") or [])
