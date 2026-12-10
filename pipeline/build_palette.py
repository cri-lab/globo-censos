"""config/palette.yaml + config/categories.yaml -> web/src/palette.json.

Resolves, for every configured map mode, the colour of each category published by the mode's
sources (see the comments in config/palette.yaml). Colours only: no data is aggregated.
Rules and residual patterns are tried on both the census name and its English name from
config/categories.yaml. Fails (exit 1) if a category matches no rule and the mode has no default, or if a rule points
to an unknown family.

Output: {"families": {id: {color, label}},
         "modes": {mode_key: {"colors": {category: "#rrggbb"},
                              "family": {category: family_id},
                              "residual": [category, ...],
                              "abroad_colors": {category: "#rrggbb"},   # only home categories, see below
                              "abroad_family": {category: family_id}}},
         "non_native": {...}}   (copied from palette.yaml)

Also writes config/natives.yaml to web/src/natives.json
({source_id: {variable: {native, neutral, foreign_only, partly_native}}}) for the non-native view of the
place-of-birth and citizenship modes (R2).

Usage:  .venv\\Scripts\\python.exe pipeline/build_palette.py
"""
from __future__ import annotations

import colorsys
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

PALETTE_FILE = schema.ROOT / "config" / "palette.yaml"
CONTINENTS_FILE = schema.ROOT / "config" / "continents.yaml"
# Modes of the continental view (config/continents.yaml): country of birth and nationality variables.
CONTINENTAL_RX = re.compile(r"birth|citizen|nationalit")
CATEGORIES_FILE = schema.ROOT / "config" / "categories.yaml"
OUT = schema.ROOT / "web" / "src" / "palette.json"
NATIVES_FILE = schema.ROOT / "config" / "natives.yaml"
NATIVES_OUT = schema.ROOT / "web" / "src" / "natives.json"
HEX = re.compile(r"#[0-9a-fA-F]{6}")
HOME = "home"   # family of the reporting country itself


LIGHTNESS_RANGE = (0.30, 0.76)   # shades stay readable on the dark map: no near-black or washed-out members


def shade(color: str, offset: float, hue_offset: float = 0.0) -> str:
    """Shift the HLS lightness of a hex colour by offset (clamped to LIGHTNESS_RANGE) and its hue by hue_offset (turns)."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, lum, s = colorsys.rgb_to_hls(r, g, b)
    lum = min(LIGHTNESS_RANGE[1], max(LIGHTNESS_RANGE[0], lum + offset))
    h = (h + hue_offset) % 1.0
    r, g, b = colorsys.hls_to_rgb(h, lum, s)
    return "#" + "".join(f"{round(c * 255):02x}" for c in (r, g, b))


def spread_points(n: int) -> list[tuple[float, float]]:
    """n well-separated (hue, lightness) offsets in [-1, 1] x [-0.5, 0.5], farthest-point order on a grid:
    the first points are as far apart as possible (navy / indigo / ocean / sky blue for one hue)."""
    grid = [(-1 + 2 * a / 8, -0.5 + b / 6) for a in range(9) for b in range(7)]
    chosen = [(0.0, 0.0)]
    while len(chosen) < n:
        pool = [g for g in grid if g not in chosen] or grid
        chosen.append(max(pool, key=lambda g: min((g[0] - c[0]) ** 2 + (2 * (g[1] - c[1])) ** 2 for c in chosen)))
    return chosen[:n]


def load_weights() -> dict[str, dict[str, float]]:
    """{variable: {category: summed count}} over the processed data, at the coarsest level of each file
    (ordering only: decides which categories get the most distinct shades)."""
    import pandas as pd
    out: dict[str, dict[str, float]] = {}
    for path in sorted(schema.PROCESSED_DIR.glob("*")):
        if path.suffix not in (".csv", ".parquet"):
            continue
        cols = ["level", "variable", "category", "value"]
        df = pd.read_parquet(path, columns=cols) if path.suffix == ".parquet" else pd.read_csv(path, usecols=cols)
        for var, g in df.groupby("variable"):
            top = g[g["level"] == g["level"].value_counts().idxmin()]
            for cat, v in top.groupby("category")["value"].sum().items():
                out.setdefault(var, {})[cat] = out.get(var, {}).get(cat, 0.0) + float(v)
    return out


WEIGHTS: dict[str, dict[str, float]] = {}

NATIONAL_SUFFIX = "__national"   # Eurostat-clashing national modes (build_dev_geojson.py)


def categories_of(cats_cfg: dict, sources: list[str], variable: str) -> dict[str, str]:
    """{original category: English name ("" if none)} of a variable over several sources."""
    out: dict[str, str] = {}
    # A source's older years for the timeline ("<source>_timeline", QUESTIONS.md Q84) are coloured with the source.
    for sid in [s for src in sources for s in (src, f"{src}_timeline")]:
        for e in cats_cfg.get(sid, {}).get(variable, []):
            out.setdefault(e["original"], e.get("en") or "")
    return dict(sorted(out.items()))


def flatten(items: list, pairs: bool = False) -> list:
    """Rule lists may nest other lists (YAML anchors of shared rule sets): flatten them.
    With pairs=True the leaves are [regex, target] pairs, otherwise regex strings."""
    out: list = []
    for it in items:
        leaf = (isinstance(it, list) and len(it) == 2 and all(isinstance(x, str) for x in it)) if pairs             else isinstance(it, str)
        out.extend([it] if leaf else flatten(it, pairs))
    return out


def variable_of(key: str) -> str:
    variable = key.split("__", 1)[1]
    return variable[: -len(NATIONAL_SUFFIX)] if variable.endswith(NATIONAL_SUFFIX) else variable


ORIGINAL = "original:"
NATION = "nation"   # pseudo-family of the categories coloured by the nation table (config/palette.yaml `nations`)


def nation_matchers(cfg: dict) -> list[tuple[str, re.Pattern]]:
    return [(nid, re.compile(spec["match"], re.I)) for nid, spec in (cfg.get("nations") or {}).items()]


def nation_of(name: str, matchers: list[tuple[str, re.Pattern]], exceptions: list[re.Pattern] = ()) -> str | None:
    """Nation named by a category's English name (None when it names none). Only the part after the last ": " counts
    ("Asian, Asian British or Asian Welsh: Indian" -> India; "Europe: Southern Europe: Spain" -> Spain), and the nation
    mentioned FIRST wins ("Asian - Chinese, Chinese Manx" -> China, "Scotch-Irish" -> Scotland), ties by table order."""
    if any(rx.fullmatch(name) for rx in exceptions):
        return None
    part = name.rsplit(": ", 1)[-1]
    hits = [(m.start(), i, nid) for i, (nid, rx) in enumerate(matchers) if (m := rx.search(part))]
    return min(hits)[2] if hits else None


def identity(cat: str, en: str) -> str:
    """Key of the group a category names, across censuses and languages: "Czechs", "Cehi" (en "Czechs") and
    "czeska" (en "Czech") are one key, so the same group gets the same shade in every country (EU4-style: a
    culture or religion has one colour on the whole map). Colours only; categories stay separate in the data."""
    name = re.sub(r"\(.*?\)", " ", (en or cat).lower())
    words = re.sub(r"[^\w ]+", " ", name).split()
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words) or cat


def resolve_mode(key: str, mode: dict, cfg: dict, cats_cfg: dict) -> tuple[dict, list[str]]:
    families = cfg["families"]
    variable = variable_of(key)
    cats = categories_of(cats_cfg, mode["sources"], variable)
    if not cats:
        raise ValueError(f"{key}: no categories found for sources {mode['sources']}")
    residual_rx = [re.compile(p, re.I) for p in flatten(cfg.get("residual", []) + mode.get("residual", []))]
    # A pattern starting with "original:" matches the category name as published instead of its English name
    # (to tell apart sources whose English names coincide, e.g. "Schweiz" of Liechtenstein, foreign there, and
    # "Switzerland" of the Swiss register, native there).
    rules = [(re.compile(p.removeprefix(ORIGINAL), re.I), t, p.startswith(ORIGINAL))
             for p, t in flatten(mode.get("rules", []), pairs=True)]
    search = mode.get("match", "full") == "search"
    # Election mode (Q164): the family of each party comes from the transform's .families.json sidecars
    # ({country: {party: ParlGov family}}). A party name used by different families in different countries
    # ("Socialistische Partij" in Belgium and the Netherlands) takes its most common family here and the others in
    # `by_country` ({country code: {party: colour}}), which the web reads with the region code.
    party_fam, party_other, seen = {}, [], {}
    if "party_families" in mode:
        pf = mode["party_families"]
        # Sidecars of every source of the mode (and its _timeline edition): <source_id with "/" as "_">.families.json
        names = [f"{sid.replace('/', '_')}{suffix}.families.json" for sid in mode["sources"] for suffix in ("", "_timeline")]
        for name in [n for n in names if (schema.PROCESSED_DIR / n).is_file()]:
            for country, parties in json.loads((schema.PROCESSED_DIR / name).read_text(encoding="utf-8")).items():
                for cat, fam in parties.items():
                    if fam not in pf["map"]:
                        continue   # "Other": EU-NED's small-party group, residual
                    seen.setdefault(cat, {})[country] = pf["map"][fam]
        for cat, by in seen.items():
            counts: dict[str, int] = {}
            for f in by.values():
                counts[f] = counts.get(f, 0) + 1
            main = sorted(counts, key=lambda f: (-counts[f], f))[0]
            party_fam[cat] = main
            party_other += [(cat, c, f) for c, f in by.items() if f != main]

    def hit(rx: re.Pattern, names: tuple[str, ...], use_search: bool) -> bool:
        return any((rx.search(n) if use_search else rx.fullmatch(n)) for n in names if n)

    # Nation table (EU4-style country colours): every mode except religion, unless the mode sets `nations: false`.
    matchers = nation_matchers(cfg) if mode.get("nations", not key.startswith("religion__")) else []
    exceptions = [re.compile(x, re.I) for x in cfg.get("nation_exceptions", [])]
    errors, residual, assigned, abroad, by_nation = [], [], {}, {}, {}
    for cat, en in cats.items():
        # Residual patterns see both names; rules see the English name when there is one
        # (stems such as "\bPol" must not hit words of the census language by chance).
        if any(hit(rx, (cat, en), False) for rx in residual_rx):
            residual.append(cat)
            continue
        nid = nation_of(en or cat, matchers, exceptions) if matchers else None
        if nid:
            by_nation[cat] = nid
            continue
        names = (en or cat,)
        matched = ([party_fam[cat]] if cat in party_fam else
                   [t for rx, t, orig in rules if hit(rx, (cat,) if orig else names, search)])
        target = matched[0] if matched else mode.get("default")
        if target is None:
            errors.append(f"{key}: no rule for category {cat!r}")
        elif not HEX.fullmatch(target) and target not in families:
            errors.append(f"{key}: unknown family {target!r}")
        else:
            assigned[cat] = target
            # A country's own name ("Estonia", "Ireland"...) is "home" only in that country's sources: keep the
            # colour it gets where it is a foreign country (next matching family that is not home), for the web
            # to use with sources that do not list it as native (config/natives.yaml).
            if target == HOME:
                away = next((t for t in matched[1:] if t != HOME and (HEX.fullmatch(t) or t in families)), None)
                if away:
                    abroad[cat] = away
    colors, family = {}, {}
    # Per-mode overrides: religion modes use 0 (one colour per religion, as in EU4's religion map).
    spread = float(mode.get("lightness_spread", cfg.get("lightness_spread", 0.3)))
    hue_spread = float(mode.get("hue_spread", cfg.get("hue_spread", 0.0)))
    abroad_colors, abroad_family = {}, {}
    for fam in sorted(set(assigned.values()) | set(abroad.values())):
        # Members: (category, is the abroad colour of a home category). Abroad members take their own shade
        # in the family spread, so "Estonia" abroad differs from its European neighbours.
        members = sorted([(c, False) for c, t in assigned.items() if t == fam]
                         + [(c, True) for c, t in abroad.items() if t == fam])
        if HEX.fullmatch(fam):
            for c, away in members:
                (abroad_colors if away else colors)[c] = fam.lower()
            continue
        base = families[fam]["color"]
        # One shade per group identity (identity()), not per census spelling.
        weight = WEIGHTS.get(variable, {})
        groups: dict[str, list[tuple[str, bool]]] = {}
        for c, away in members:
            groups.setdefault(identity(c, cats.get(c, "")), []).append((c, away))
        n = len(groups)
        points = spread_points(n) if hue_spread else [(0.0, i / (n - 1) - 0.5 if n > 1 else 0.0) for i in range(n)]
        # Most populous groups first, so they get the most distinct shades (user request 2026-11-26:
        # same-continent countries such as the United Kingdom, Italy and France looked identical).
        order = sorted(groups, key=lambda k: (-sum(weight.get(c, 0.0) for c, _ in groups[k]), k))
        for key, (hu, lu) in zip(order, points):
            color = base.lower() if n == 1 or (spread == 0 and hue_spread == 0) else shade(base, spread * lu, hue_spread * hu)
            for c, away in groups[key]:
                (abroad_colors if away else colors)[c] = color
                (abroad_family if away else family)[c] = fam
    for c, nid in by_nation.items():
        colors[c] = cfg["nations"][nid]["color"].lower()
        family[c] = NATION
    out = {"colors": colors, "family": family, "residual": residual}
    if party_other:
        out["by_country_family"] = {}
        for cat, country, fam in party_other:
            out["by_country_family"].setdefault(country, {})[cat] = fam
    if seen:
        # Each party in the colour it is known by (user request 2026-12-10; pipeline/party_colours.py), else its
        # family shade. A name shared by parties of several countries ("Venstre", "PS") takes the colour of most
        # of them; the others go to `by_country`.
        import party_colours
        by_country: dict[str, dict[str, str]] = {}
        for cat, by in seen.items():
            if cat not in colors:
                continue
            own = {}
            for country, fam in by.items():
                found = party_colours.colour(country, cat)
                own[country] = found[0] if found else (colors[cat] if fam == party_fam[cat] else families[fam]["color"].lower())
            counts: dict[str, int] = {}
            for c in own.values():
                counts[c] = counts.get(c, 0) + 1
            main = sorted(counts, key=lambda c: (-counts[c], c))[0]
            colors[cat] = main
            for country, c in own.items():
                if c != main:
                    by_country.setdefault(country, {})[cat] = c
        soft = mode.get("party_soften")
        if soft:
            def tone(c: str) -> str:
                r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
                h, lum, sat = colorsys.rgb_to_hls(r, g, b)
                lum += (float(soft["towards"]) - lum) * float(soft["amount"])
                r, g, b = colorsys.hls_to_rgb(h, lum, sat * float(soft["saturation"]))
                return "#" + "".join(f"{round(v * 255):02x}" for v in (r, g, b))
            colors.update({c: tone(v) for c, v in colors.items() if c in seen})
            by_country = {k: {c: tone(v) for c, v in d.items()} for k, d in by_country.items()}
        if by_country:
            out["by_country"] = {k: dict(sorted(v.items())) for k, v in sorted(by_country.items())}
    cont_cfg = cfg.get("_continents")
    if cont_cfg and CONTINENTAL_RX.search(variable):
        # Continent of each category for the continental view; categories without one are not listed.
        fams = set(cont_cfg["families"])
        cont = {}
        for c, nid in by_nation.items():
            if nid not in cont_cfg["nations"]:
                errors.append(f"config/continents.yaml: nation {nid!r} has no continent")
            else:
                cont[c] = cont_cfg["nations"][nid]
        for c, fam in assigned.items():
            if fam in fams:
                cont[c] = fam
            elif fam == HOME and abroad.get(c) in fams:
                cont[c] = abroad[c]
        exclude = re.compile(cont_cfg.get("exclude", "(?!)"), re.I)
        rules = [(re.compile(rx, re.I), c) for rx, c in cont_cfg.get("rules", [])]
        for c in [*assigned, *residual]:
            if c in cont or assigned.get(c) in (HOME, "home_elsewhere", "status_other", "status_dual"):
                continue
            en = cats.get(c) or c
            if exclude.search(en):
                continue
            hit = next((k for rx, k in rules if rx.search(en)), None)
            if hit:
                cont[c] = hit
        out["continent"] = cont
    if abroad_colors:
        out["abroad_colors"] = abroad_colors
        out["abroad_family"] = abroad_family
    return out, errors


def build(cfg: dict, cats_cfg: dict) -> tuple[dict, list[str]]:
    families = dict(cfg["families"])
    if cfg.get("nations"):
        # Legend entry of the nation-coloured categories (the swatch is a CSS gradient of a few nation colours).
        sample = [cfg["nations"][n]["color"] for n in ("england", "france", "spain", "ireland") if n in cfg["nations"]]
        stops = ", ".join(f"{c} {i * 100 // len(sample)}% {(i + 1) * 100 // len(sample)}%" for i, c in enumerate(sample))
        families[NATION] = {"color": f"linear-gradient(90deg, {stops})",
                            "label": "Countries and peoples: own colour in every mode"}
    cont = cfg.get("_continents")
    out = {"families": families, "modes": {}, "non_native": cfg.get("non_native", {}),
           **({"continents": {k: {"label": v["label"], "color": families[v["family"]]["color"]}
                              for k, v in cont["continents"].items()},
               "home_continent": cont.get("home_continent", {})} if cont else {}),
           "nations": {nid: spec["color"].lower() for nid, spec in (cfg.get("nations") or {}).items()},
           "source_nations": cfg.get("source_nations") or {}}
    errors: list[str] = []
    for key, mode in cfg["modes"].items():
        out["modes"][key], errs = resolve_mode(key, mode, cfg, cats_cfg)
        errors += errs
    return out, errors


def build_natives(cfg: dict) -> dict:
    """{source_id: {variable: {"native": [...], "neutral": [...], "foreign_only": bool, "partly_native": [...]}}}."""
    out: dict = {}
    for sid, variables in (cfg.get("sources") or {}).items():
        for var, spec in variables.items():
            spec = spec or {}
            out.setdefault(sid, {})[var] = {
                "native": list(spec.get("native", [])),
                "neutral": list(spec.get("neutral", [])),
                "foreign_only": bool(spec.get("foreign_only", False)),
                "partly_native": list(spec.get("partly_native", [])),
                "unranked": list(spec.get("unranked", [])),
                # place-of-birth modes: merge the native categories into one named after the country (web regroup.ts)
                "merge": bool(spec.get("merge", True)),
            }
    return out


def main() -> int:
    cfg = yaml.safe_load(PALETTE_FILE.read_text(encoding="utf-8"))
    cfg["_continents"] = yaml.safe_load(CONTINENTS_FILE.read_text(encoding="utf-8"))
    WEIGHTS.update(load_weights())
    cats_cfg = yaml.safe_load(CATEGORIES_FILE.read_text(encoding="utf-8"))
    out, errors = build(cfg, cats_cfg)
    if errors:
        print("\n".join(errors))
        return 1
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for key, m in out["modes"].items():
        print(f"{key}: {len(m['colors'])} coloured, {len(m['residual'])} residual")
    natives = build_natives(yaml.safe_load(NATIVES_FILE.read_text(encoding="utf-8")))
    NATIVES_OUT.write_text(json.dumps(natives, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{NATIVES_OUT}: {sum(len(v) for v in natives.values())} source variables")
    return 0


if __name__ == "__main__":
    sys.exit(main())
