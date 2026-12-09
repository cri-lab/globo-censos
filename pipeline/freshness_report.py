r"""Data freshness matrix (Phase 0c, F0; QUESTIONS.md Q58).

Reads every common-format table in data/processed/ and writes docs/data-freshness.md: for each
country x map mode (country of birth, ethnicity, nationality, language, religion), what the map
shows today -- exact variable, reference year(s), kind of source (census, population register,
estimate...), levels and source_id -- and whether it is the main variable of the mode or a variant
(priority order of web/src/unified-modes.json). Countries without data for a mode are listed too.

The second part of the report comes from config/freshness_candidates.yaml (maintained by hand,
every entry cited): per country x variable, the newest official source known, its URL, publication
date, level and a status:
  done        the newest source is already on the map
  todo        a newer official source exists (or is expected) and still has to be added
  none-newer  searched for something newer than what the map shows and found nothing (say where)
  unknown     not researched yet
  question    a source exists but its use waits for a user decision (QUESTIONS.md)
  candidate   a possible source found, not used (reason in `searched`)
  not-usable  a source exists but cannot be used as published (reason in `searched`)

It also writes web/src/generated/freshness.json (main variable per country x mode, F1) for the
"Sources & methodology" page.

Kinds of source come from the UI texts "sourcekind.<source_id>" of web/src/i18n/en.json (the same
text the tooltip shows), without the year.

Usage:
  .venv\Scripts\python.exe pipeline/freshness_report.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data-freshness.md"
# Main variable per country x mode for the "Sources & methodology" page (F1).
WEB_OUT = ROOT / "web" / "src" / "generated" / "freshness.json"
CANDIDATES = ROOT / "config" / "freshness_candidates.yaml"
UNIFIED = ROOT / "web" / "src" / "unified-modes.json"
I18N = ROOT / "web" / "src" / "i18n" / "en.json"

KINDS = ("birthplace", "ethnicity", "nationality", "language", "religion", "government")
KIND_LABELS = {"birthplace": "Country of birth", "ethnicity": "Ethnicity", "nationality": "Nationality",
               "language": "Language", "religion": "Religion", "government": "Form of government"}
STATUSES = ("done", "todo", "none-newer", "unknown", "question", "candidate", "not-usable")
# Same rule as build_dev_geojson.py: national variables that also exist in the Eurostat hub get "__national".
EUROSTAT_PREFIX = "europa/eurostat_"
EUROSTAT_VARIABLES = {"country_of_birth", "citizenship_country"}
# source_id prefix -> (country code, area of web/src/unified-modes.json); every other source is European and its
# country is the first two characters of the region code (NUTS, LAU and national codes all start with it).
NON_EUROPE = {"eeuu/": ("US", "us"), "canada/": ("CA", "canada"), "uk/": ("UK", "uk")}
COLS = ["region_id", "level", "year", "layer", "variable", "category", "source_id"]


def read_processed(folder: Path = schema.PROCESSED_DIR) -> pd.DataFrame:
    """Rows with data (no `no data` padding) of every processed table, only the columns the report needs."""
    frames, hidden = [], schema.hidden_sources()   # sources not drawn on the map are not reported either
    shown = schema.shown_variables()   # ...except their variables that are drawn after all
    for f in sorted(folder.iterdir()):
        if f.suffix == ".parquet":
            df = pd.read_parquet(f, columns=COLS)
        elif f.suffix == ".csv":
            df = pd.read_csv(f, usecols=COLS, dtype=str, keep_default_na=False, na_values=[""])
        else:
            continue
        drop = df["source_id"].astype(str).isin(hidden)
        for sid, variables in shown.items():
            drop &= ~((df["source_id"].astype(str) == sid) & df["variable"].astype(str).isin(variables))
        frames.append(df[(df["category"] != schema.NO_DATA_CATEGORY) & ~drop].drop(columns="category"))
    if not frames:
        return pd.DataFrame(columns=[c for c in COLS if c != "category"])
    df = pd.concat(frames, ignore_index=True)
    df["year"] = pd.to_numeric(df["year"]).astype(int)
    return df.astype({c: str for c in ("region_id", "level", "layer", "variable", "source_id")})


def country_and_area(source_id: str, region_id: str) -> tuple[str, str]:
    for prefix, (country, area) in NON_EUROPE.items():
        if source_id.startswith(prefix):
            return country, area
    if source_id.startswith("world/"):   # one source for every area (form of government, Q165)
        if region_id == "US":
            return "US", "us"
        if region_id == "01":
            return "CA", "canada"
        if region_id[:3] in ("E92", "N92", "S92", "W92"):
            return "UK", "uk"
    return region_id[:2].upper(), "europe"


def mode_key(source_id: str, area: str, layer: str, variable: str) -> str:
    key = f"{layer}__{variable}"
    if area == "europe" and variable in EUROSTAT_VARIABLES and not source_id.startswith(EUROSTAT_PREFIX):
        key += "__national"
    return key


def kind_index(unified: dict) -> dict[tuple[str, str], tuple[str, int]]:
    """(area, mode key) -> (map mode, priority rank; 0 = main variable)."""
    out = {}
    for kind in KINDS:
        for area, keys in unified.get(kind, {}).items():
            for rank, key in enumerate(keys):
                out[(area, key)] = (kind, rank)
    return out


def source_kinds(i18n: dict) -> dict[str, str]:
    """source_id -> kind of source without the year ("census", "population register, 1 Jan"...)."""
    out = {}
    for k, v in i18n.items():
        if k.startswith("sourcekind.") and k != "sourcekind.default":
            text = re.sub(r",?\s*\d{4}–$", "", v.replace("{year}", "").strip())
            out[k[len("sourcekind."):]] = text.strip(" ,")
    return out


def matrix(df: pd.DataFrame, unified: dict, kinds_by_source: dict[str, str]) -> pd.DataFrame:
    """One row per country x mode x variable x source: years, levels, number of regions, main/variant."""
    if df.empty:
        return pd.DataFrame()
    pairs = df[["source_id", "region_id"]].drop_duplicates()
    ca = {(s, r): country_and_area(s, r) for s, r in zip(pairs["source_id"], pairs["region_id"])}
    df = df.copy()
    df["country"] = [ca[(s, r)][0] for s, r in zip(df["source_id"], df["region_id"])]
    df["area"] = [ca[(s, r)][1] for s, r in zip(df["source_id"], df["region_id"])]
    idx = kind_index(unified)
    rows = []
    for (country, area, source_id, layer, variable), g in df.groupby(
            ["country", "area", "source_id", "layer", "variable"], sort=True):
        key = mode_key(source_id, area, layer, variable)
        kind, rank = idx.get((area, key), (None, None))
        levels = g.groupby("level")["region_id"].nunique()
        rows.append({
            "country": country, "area": area, "mode": kind, "rank": rank, "variable": variable,
            "mode_key": key, "year_min": int(g["year"].min()), "year_max": int(g["year"].max()),
            "kind": kinds_by_source.get(source_id) or kinds_by_source.get(source_id.removesuffix("_timeline"), "?"),
            "levels": ", ".join(f"{lvl} ({n})" for lvl, n in levels.items()),
            "source_id": source_id,
        })
    out = pd.DataFrame(rows)
    out["mode_order"] = out["mode"].map({k: i for i, k in enumerate(KINDS)}).fillna(len(KINDS))
    # Main = the highest-priority variable the country has for the mode (several sources can share it at
    # different levels); the rest are variants.
    best = out.groupby(["country", "mode"])["rank"].transform("min")
    out["main"] = out["rank"].notna() & (out["rank"] == best)
    return out.sort_values(["country", "mode_order", "rank", "variable"], na_position="last").reset_index(drop=True)


def load_candidates(path: Path = CANDIDATES) -> list[dict]:
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return list(data.get("candidates") or [])


def check_candidates(cands: list[dict]) -> list[str]:
    """Schema errors of config/freshness_candidates.yaml."""
    errors = []
    for i, c in enumerate(cands):
        where = f"candidate {i} ({c.get('country')}, {c.get('modes')})"
        for field in ("country", "modes", "source", "status"):
            if not c.get(field):
                errors.append(f"{where}: missing {field}")
        if c.get("status") and c["status"] not in STATUSES:
            errors.append(f"{where}: status {c['status']!r} not in {STATUSES}")
        bad = [m for m in (c.get("modes") or []) if m not in KINDS]
        if bad:
            errors.append(f"{where}: unknown modes {bad}")
        if c.get("status") in ("done", "none-newer") and not c.get("searched"):
            errors.append(f"{where}: status {c['status']} needs `searched` (what was checked, where)")
        if c.get("status") in ("done", "todo") and not c.get("url"):
            errors.append(f"{where}: status {c['status']} needs the source `url`")
    return errors


def _years(r) -> str:
    return str(r.year_min) if r.year_min == r.year_max else f"{r.year_min}–{r.year_max}"


def render(mat: pd.DataFrame, cands: list[dict]) -> str:
    lines = [
        "# Data freshness",
        "",
        "Generated by `pipeline/freshness_report.py` from `data/processed/` and "
        "`config/freshness_candidates.yaml` — do not edit by hand.",
        "",
        "Rule (QUESTIONS.md Q58): for every country and map mode, the official figure of the most recent "
        "year possible. **main** = the variable the mode draws for that country; *variant* = selectable "
        "inside the mode. Years differ between countries and are always shown in the tooltip and panel.",
        "",
    ]
    if not mat.empty:
        main = mat[mat["main"]]
        lines += ["## Summary", "", "| Mode | Countries | Oldest main-variable year | Newest main-variable year |", "|---|---|---|---|"]
        for kind in KINDS:
            sub = main[main["mode"] == kind]
            if sub.empty:
                continue
            lines.append(f"| {KIND_LABELS[kind]} | {sub['country'].nunique()} | {int(sub['year_min'].min())} "
                         f"| {int(sub['year_max'].max())} |")
        lines += ["", "## What the map shows today", "",
                  "| Country | Mode | Role | Variable | Year | Kind of source | Levels (regions) | Source |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in mat.itertuples():
            mode = KIND_LABELS.get(r.mode, "— (not in any mode)")
            role = "**main**" if r.main else ("" if pd.isna(r.rank) else "*variant*")
            lines.append(f"| {r.country} | {mode} | {role} | `{r.variable}` | {_years(r)} | {r.kind} | "
                         f"{r.levels} | `{r.source_id}` |")
        lines += ["", "## Modes without data per country", "",
                  "| Country | Modes without any official data on the map |", "|---|---|"]
        for country, g in mat.groupby("country"):
            missing = [KIND_LABELS[k] for k in KINDS if k not in set(g["mode"].dropna())]
            if missing:
                lines.append(f"| {country} | {', '.join(missing)} |")
    lines += ["", "## Newer official sources (candidates)", ""]
    if not cands:
        lines.append("None recorded yet.")
    else:
        lines += ["| Country | Modes | Newest official source | Reference date | Published | Level | Status | What was searched |",
                  "|---|---|---|---|---|---|---|---|"]
        for c in sorted(cands, key=lambda c: (str(c.get("country")), STATUSES.index(c.get("status", "unknown")))):
            src = c.get("source", "")
            if c.get("url"):
                src = f"[{src}]({c['url']})"
            modes = ", ".join(KIND_LABELS.get(m, m) for m in c.get("modes") or [])
            lines.append(f"| {c.get('country')} | {modes} | {src} | {c.get('reference') or ''} | {c.get('published') or ''} | "
                         f"{c.get('level') or ''} | {c.get('status')} | {c.get('searched') or ''} |")
    return "\n".join(lines) + "\n"


def web_rows(mat: pd.DataFrame) -> dict:
    """{country: {mode: [{years, kind, variable, source_id, levels}]}} with the main variables only."""
    out: dict[str, dict[str, list[dict]]] = {}
    if mat.empty:
        return out
    for r in mat[mat["main"]].itertuples():
        out.setdefault(r.country, {}).setdefault(r.mode, []).append({
            "years": _years(r), "kind": r.kind, "variable": r.variable, "source_id": r.source_id,
            "levels": r.levels})
    return dict(sorted(out.items()))


def build_all(processed: Path = schema.PROCESSED_DIR, candidates: Path = CANDIDATES) -> tuple[str, dict]:
    """(Markdown report, rows of web/src/generated/freshness.json)."""
    unified = json.loads(UNIFIED.read_text(encoding="utf-8"))
    i18n = json.loads(I18N.read_text(encoding="utf-8"))
    cands = load_candidates(candidates)
    errors = check_candidates(cands)
    if errors:
        raise SystemExit("config/freshness_candidates.yaml:\n  " + "\n  ".join(errors))
    mat = matrix(read_processed(processed), unified, source_kinds(i18n))
    return render(mat, cands), web_rows(mat)


def build(processed: Path = schema.PROCESSED_DIR, candidates: Path = CANDIDATES) -> str:
    return build_all(processed, candidates)[0]


def main() -> int:
    text, web = build_all()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    WEB_OUT.write_text(json.dumps({"countries": web}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} and {WEB_OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
