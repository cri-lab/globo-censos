"""Universal category names across censuses -> web/src/generated/category_groups.json.

User request 2026-12-10: the same group must be ONE group everywhere, so that the group search finds it once and
shows it in every country ("born in Mexico" in the U.S., "Mexico" in Canada, "Mexican" citizenship elsewhere...).
The processed data keep every category exactly as published (rule 3); this only decides the English name the map
shows, at display time, for categories that mean the same thing.

Per map-mode kind (web/src/unified-modes.json: birthplace, nationality, ethnicity, language, religion):

- birthplace and nationality: a category that names a country, in any spelling, wrapper or demonym ("Born in
  Mexico", "Citizens of Germany", "Czech Republic", "Mexican", "Korea, Republic of") takes the country's English
  short name from the EU Vocabularies "Countries and territories" table (pipeline/country_names.py), with the
  readability overrides and the aliases of config/category_groups.yaml.
- every kind: names that differ only in case, accents, punctuation, a leading "The", a plural "s" or a wrapper word
  ("Roma people", "Atheists", "Seventh-Day Adventist Church") are one group; its name is the singular, most
  published spelling. config/category_groups.yaml `aliases` adds equivalent names folding cannot see and
  `keep_apart` keeps names apart that folding would join.
- two categories of the SAME breakdown are never given the same name (their figures would read as one): such
  categories keep their own names, and the script lists them.

Output:
  category_canon.json (web/src/categories.ts, loaded with the page):
    {"kinds": {variable: kind},
     "countries": {folded country spelling: universal name},   # for country names the web writes itself
     "canon": {kind: {display name: universal name}}}           # only names that change
  category_groups.json (web/src/groups.ts, loaded on the first search):
    {"groups": {kind: [[name, [other names], {variable: [source index...]}]]}, "sources": [source id...]}
The display name is the one the web computes from category_labels.json (the last part of a path such as
"Americas: Latin America: Mexico", or the parent kept in front of a repeated last part).

Usage:  .venv\\Scripts\\python.exe pipeline/build_category_groups.py
"""
from __future__ import annotations

import json
import re
import tempfile
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from country_names import load_country_names  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CATEGORIES_FILE = ROOT / "config" / "categories.yaml"
GROUPS_CONFIG = ROOT / "config" / "category_groups.yaml"
UNIFIED_MODES = ROOT / "web" / "src" / "unified-modes.json"
LABELS_FILE = ROOT / "web" / "src" / "generated" / "category_labels.json"
OUT = ROOT / "web" / "src" / "generated" / "category_groups.json"
OUT_CANON = ROOT / "web" / "src" / "generated" / "category_canon.json"

COUNTRY_KINDS = ("birthplace", "nationality")
# Kinds whose names are unified (party names of the election mode are left as published).
PEOPLE_KINDS = ("birthplace", "nationality", "ethnicity", "language", "religion")
# Catch-all and status rows are not groups to look up (same rule as web/src/groups.ts GENERIC).
GENERIC = re.compile(r"^(other|others|not |total|unknown|no |none|rest |remaining|all |born in the reporting|non-|foreign\b)", re.I)

SPECIAL = str.maketrans({"ß": "ss", "ł": "l", "đ": "d", "ð": "d", "ø": "o", "æ": "ae", "œ": "oe", "þ": "th", "ı": "i", "ħ": "h"})


def fold(s: str) -> str:
    """Lower case, no accents, '&' as 'and', punctuation as single spaces (like web/src/search.ts fold)."""
    s = unicodedata.normalize("NFD", s.lower().translate(SPECIAL))
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("&", " and ")
    return re.sub(r"[^\w]+", " ", s).replace("_", " ").strip()


def display_names(entries: list[dict], labels: dict[str, str]) -> dict[str, str]:
    """{original: name shown by the web} for one source and variable (web/src/categories.ts categoryLabel)."""
    siblings = list(labels.values())
    leaves = Counter(s.split(": ")[-1] for s in siblings)
    out = {}
    for e in entries:
        original = str(e["original"])
        en = labels.get(original)
        if en is None:
            out[original] = original.split(": ")[-1]
            continue
        parts = en.split(": ")
        out[original] = en if len(parts) < 2 else (": ".join(parts[-2:]) if leaves[parts[-1]] > 1 else parts[-1])
    return out


class Canon:
    def __init__(self, config: dict, countries: dict[str, str]):
        self.wrappers = [re.compile(w, re.I) for w in config.get("country_wrappers", [])]
        self.word_suffixes = [fold(w) for w in config.get("fold_suffixes", [])]
        overrides = config.get("country_names", {}) or {}
        self.countries: dict[str, str] = {}   # folded spelling -> universal country name
        self.demonyms: dict[str, str] = {}    # folded demonym -> universal country name (nationality only)
        self.country_aliases: dict[str, list[str]] = defaultdict(list)
        for name in sorted(set(countries.values())):
            self._add_country(name, overrides.get(name, name))
        for name, aliases in (config.get("countries", {}) or {}).items():
            name = overrides.get(name, name)
            self._add_country(name, name)
            for a in aliases or []:
                self._add_country(str(a), name)
        for name, demonyms in (config.get("demonyms", {}) or {}).items():
            name = overrides.get(name, name)
            if fold(name) not in self.countries:
                raise SystemExit(f"{GROUPS_CONFIG}: demonyms of unknown country {name}")
            for a in demonyms or []:
                self.demonyms[fold(str(a))] = name
                self.country_aliases[name].append(str(a))
        self.aliases: dict[str, dict[str, str]] = {}
        for kind, groups in (config.get("aliases", {}) or {}).items():
            m = self.aliases.setdefault(kind, {})
            for name, alts in groups.items():
                for a in [name, *(alts or [])]:
                    m[self.key(str(a))] = str(name)
        self.ambiguous = {fold(str(x)) for x in config.get("ambiguous_country_names", []) or []}
        self.apart = [{self.key(str(x)) for x in pair} for pair in config.get("keep_apart", []) or []]

    def _add_country(self, spelling: str, name: str) -> None:
        f = fold(spelling)
        if f in self.countries and self.countries[f] != name:
            raise SystemExit(f"{GROUPS_CONFIG}: '{spelling}' is both {self.countries[f]} and {name}")
        self.countries[f] = name
        if spelling != name and spelling not in self.country_aliases[name]:
            self.country_aliases[name].append(spelling)

    def country(self, label: str, demonyms: bool = False) -> str | None:
        """Universal country name of a label that names one country (or its citizens), else None."""
        for candidate in self._unwrapped(label):
            if fold(candidate) in self.ambiguous:
                return None
            hit = self.countries.get(fold(candidate)) or (self.demonyms.get(fold(candidate)) if demonyms else None)
            if hit:
                return hit
        return None

    def _unwrapped(self, label: str):
        yield label
        s = label
        for _ in range(3):
            before = s
            for w in self.wrappers:
                s = w.sub("", s).strip()
            if s == before:
                break
            yield s

    def key(self, label: str) -> str:
        """Folding key of the non-country rule: no leading 'the', no wrapper suffix word, no plural 's'."""
        f = re.sub(r"^the ", "", fold(re.sub(r"\(\d{1,2}\)|\*+$", "", label)))
        for suffix in self.word_suffixes:
            if f.endswith(f" {suffix}"):
                f = f[: -len(suffix) - 1]
        return f[:-1] if len(f) > 3 and f.endswith("s") and not f.endswith("ss") else f


def build() -> dict:
    categories = yaml.safe_load(CATEGORIES_FILE.read_text(encoding="utf-8")) or {}
    config = yaml.safe_load(GROUPS_CONFIG.read_text(encoding="utf-8")) or {}
    labels = json.loads(LABELS_FILE.read_text(encoding="utf-8"))
    unified = json.loads(UNIFIED_MODES.read_text(encoding="utf-8"))
    canon = Canon(config, load_country_names())

    kinds: dict[str, str] = {}
    for kind, areas in unified.items():
        if kind.startswith("_") or not isinstance(areas, dict):
            continue
        for keys in areas.values():
            for key in keys:
                variable = key.split("__")[1]
                if kinds.setdefault(variable, kind) != kind:
                    print(f"Warning: variable {variable} is in modes {kinds[variable]} and {kind}; kept {kinds[variable]}")

    # Every display name, per kind, with the breakdowns (source, variable) that publish it.
    seen: dict[str, dict[str, set[tuple[str, str]]]] = defaultdict(lambda: defaultdict(set))
    breakdowns: dict[tuple[str, str], list[str]] = {}
    for source, variables in categories.items():
        for variable, entries in (variables or {}).items():
            kind = kinds.get(variable)
            if not kind or not entries:
                continue
            names = sorted(set(display_names(entries, labels.get(source, {}).get(variable, {})).values()))
            breakdowns[(source, variable)] = names
            for n in names:
                seen[kind][n].add((source, variable))

    canon_map: dict[str, dict[str, str]] = {k: {} for k in seen}
    for kind, names in seen.items():
        if kind not in PEOPLE_KINDS:
            continue
        m: dict[str, str] = {}
        aliases = canon.aliases.get(kind, {})
        clusters: dict[str, list[str]] = defaultdict(list)
        for n in names:
            if ": " in n:
                continue
            country = canon.country(n, demonyms=kind == "nationality") if kind in COUNTRY_KINDS else None
            if country:
                m[n] = country
                continue
            k = canon.key(n)
            if k in aliases:
                m[n] = aliases[k]
                continue
            clusters[k].append(n)
        # Folded spellings of one name: the singular, most published, not-all-capitals, shortest spelling wins.
        for k, members in clusters.items():
            if len(members) < 2:
                continue
            groups = [members]
            for pair in canon.apart:
                if k in pair or any(fold(x) in pair or canon.key(x) in pair for x in members):
                    groups = [[x] for x in members]
            for g in groups:
                if len(g) < 2:
                    continue
                # One-word names of peoples read singular ("Russian", not "Russians"); longer names keep the
                # most published form ("Mixed or multiple ethnic groups"). Footnote marks never win.
                one_word = all(" " not in fold(x) for x in g)
                best = min(g, key=lambda x: (bool(re.search(r"\(\d{1,2}\)|\*$", x)),
                                             one_word and any(fold(x) == fold(y) + "s" for y in g),
                                             -len(names[x]), x.isupper(), x[:1].islower(), len(x), x))
                for x in g:
                    m[x] = best
        canon_map[kind] = {n: c for n, c in m.items() if n != c}

    # Two names of one breakdown that become one: allowed when they never appear in the same year (a timeline
    # file whose spelling changed between censuses); `--check-years` reads the processed data to prove it.
    clashes = []
    for (source, variable), names in breakdowns.items():
        m = canon_map[kinds[variable]]
        by_name = defaultdict(list)
        for n in names:
            by_name[m.get(n, n)].append(n)
        clashes += [(source, variable, name, members) for name, members in by_name.items() if len(members) > 1]
    build.clashes = clashes  # type: ignore[attr-defined]

    # Groups to look up: universal name, other names, and the breakdowns that publish it.
    sources = sorted({s for s, _ in breakdowns})
    index = {s: i for i, s in enumerate(sources)}
    groups_out: dict[str, list] = {}
    for kind, names in seen.items():
        m = canon_map[kind]
        acc: dict[str, dict] = {}
        for n, where in names.items():
            name = m.get(n, n)
            if ": " in name or GENERIC.search(name) or GENERIC.search(n):
                continue
            g = acc.setdefault(name, {"other": set(), "where": defaultdict(set)})
            if n != name:
                g["other"].add(n)
            for source, variable in where:
                g["where"][variable].add(index[source])
        for name, g in acc.items():
            if kind in COUNTRY_KINDS and canon.country(name, demonyms=True) == name:
                g["other"].update(a for a in canon.country_aliases.get(name, []) if not GENERIC.search(a))
        groups_out[kind] = [
            [name, sorted(g["other"]), {v: sorted(ix) for v, ix in sorted(g["where"].items())}]
            for name, g in sorted(acc.items())
        ]
    # Country names the web writes itself (people born in the reporting country, named by Intl.DisplayNames:
    # "Bosnia & Herzegovina"), looked up folded; only spellings that differ from the universal name.
    countries = {f: n for f, n in sorted(canon.countries.items())}
    return {"kinds": dict(sorted(kinds.items())), "countries": countries, "canon": {k: dict(sorted(v.items())) for k, v in sorted(canon_map.items())},
            "groups": dict(sorted(groups_out.items())), "sources": sources}


def same_year_clashes(clashes: list, categories: dict, labels: dict) -> list[str]:
    """Clashing names published in the same year by one breakdown (reads data/processed)."""
    import pandas as pd

    wanted = {(s, v) for s, v, _, _ in clashes}
    shown = {}
    for s, v in wanted:
        shown[(s, v)] = display_names(categories[s][v], labels.get(s, {}).get(v, {}))
    problems = []
    cols = ["source_id", "variable", "year", "category"]
    for f in sorted((ROOT / "data" / "processed").rglob("*")):
        if f.suffix not in (".csv", ".parquet"):
            continue
        try:
            df = pd.read_parquet(f, columns=cols) if f.suffix == ".parquet" else pd.read_csv(f, usecols=cols, dtype=str)
        except (ValueError, KeyError):
            continue
        df = df.drop_duplicates()
        for (s, v, name, members), _ in [((c[0], c[1], c[2], c[3]), 0) for c in clashes]:
            sub = df[(df.source_id == s) & (df.variable == v)]
            if sub.empty:
                continue
            originals = {o for o, d in shown[(s, v)].items() if d in members}
            hit = sub[sub.category.isin(originals)].groupby("year").category.nunique()
            for year in hit[hit > 1].index:
                problems.append(f"{f.name} {s} {v} {year}: {sorted(members)} -> {name}")
    return problems


def main() -> int:
    out = build()
    OUT_CANON.write_text(json.dumps({"kinds": out.pop("kinds"), "countries": out.pop("countries"), "canon": out.pop("canon")}, ensure_ascii=False,
                                    separators=(",", ":")) + "\n", encoding="utf-8")
    report = Path(tempfile.gettempdir()) / "category_groups_report.txt"
    lines = [f"{s} {v}: {m} -> {n}" for s, v, n, m in build.clashes]  # type: ignore[attr-defined]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} breakdowns hold two spellings of one group (listed in {report.resolve()})")
    if "--check-years" in sys.argv:
        categories = yaml.safe_load(CATEGORIES_FILE.read_text(encoding="utf-8")) or {}
        labels = json.loads(LABELS_FILE.read_text(encoding="utf-8"))
        problems = same_year_clashes(build.clashes, categories, labels)  # type: ignore[attr-defined]
        print(f"{len(problems)} of them in the same year" + "".join(f"\n  {p}" for p in problems[:60]))
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    canon = json.loads(OUT_CANON.read_text(encoding="utf-8"))["canon"]
    renamed = sum(len(v) for v in canon.values())
    groups = sum(len(v) for v in out["groups"].values())
    print(f"{OUT_CANON} ({renamed} names unified, {OUT_CANON.stat().st_size // 1024} KiB)")
    print(f"{OUT} ({groups} groups, {OUT.stat().st_size // 1024} KiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
