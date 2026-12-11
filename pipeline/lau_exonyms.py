"""English exonyms of LAU 2024 municipalities from the Wikidata labels (pipeline/download_wikidata_lau_labels.py).

A Wikidata item names a municipality when
  1. its coordinate lies inside the municipality's GISCO polygon, and
  2. one of its labels in a language of the country is the municipality's official name, folded (case, accents and
     punctuation ignored), either exactly or as the name's leading word(s) followed by a generic part GISCO adds
     ("Köln, Stadt", "Hamburg, Freie und Hansestadt"), or after a generic leading word ("Municipiul București").
The English label of the most populous matching item becomes `name_en` (a trailing " Municipality" or " City"
dropped), unless it is the official name itself; a label that only drops a qualifier of the name ("Frankfurt" for
"Frankfurt am Main, Stadt") gives the name without GISCO's generic part ("Frankfurt am Main"), and a label that only
adds to it ("Cangas de Morrazo" for Cangas) is not used, nor one that only picks one of the two names of an
officially bilingual municipality ("San Sebastián" for "Donostia / San Sebastián"). Nothing is
translated by hand; a municipality without a match keeps an empty `name_en`.
Safeguards against items of another kind that share the name (a province, a comarca around a town):
  - labels naming an area type ("Burgas Province", "... District") are not used, and a trailing " Municipality" is
    dropped ("Herlev Municipality" -> Herlev, then the same as the official name: no exonym);
  - an English label unlike the official name (Cologne for Köln, Warsaw for Warszawa) is only taken from an item of
    at least DISTINCT_MIN_POPULATION people, where such exonyms exist; smaller places keep their official name.
"""
from __future__ import annotations

import csv
import difflib
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parent.parent
LABELS_DIR = ROOT / "data" / "raw" / "wikidata" / "lau_labels"
POINT_RE = re.compile(r"Point\(([-0-9.eE]+) ([-0-9.eE]+)\)")
SPECIAL = {"ß": "ss", "ł": "l", "đ": "d", "ð": "d", "ø": "o", "æ": "ae", "œ": "oe", "þ": "th", "ı": "i", "ħ": "h"}
# Generic leading words of official municipal names (Romanian, Polish, Portuguese, Spanish, Italian, Greek latin).
LEADING = re.compile(r"^(municipiul|orasul|oras|comuna|miasto|gmina|concelho de|municipio de|comune di|dimos|δημος) ")
# Generic trailing parts after the name (GISCO German names: "Köln, Stadt"; "... Kommune", "... kommun").
TRAILING = re.compile(r" (stadt|kreisfreie stadt|landeshauptstadt|freie und hansestadt|hansestadt|"
                      r"kommune|kommun|municipality|stad|grad|mesto|město|miasto|town|city)$")


AREA_LABEL = re.compile(r"\b(province|county|region|district|oblast|comarca|prefecture|department|canton|"
                        r"voivodeship|regional unit|subregion|municipal unit|metropolitan|agglomeration|urban area|"
                        r"constituency|parish|island|valley|mountains?|lake|river|national park|airport|"
                        r"university|diocese|kingdom|duchy|republic|area|greater)\b", re.I)
MUNICIPALITY_SUFFIX = re.compile(r"\s+((urban |city |rural )?municipality|city)$|^city of\s+", re.I)
DISTINCT_MIN_POPULATION = 50000
SIMILAR = 0.5  # difflib ratio of the folded English label to the official name above which they count as alike


def fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = "".join(SPECIAL.get(c, c) for c in s)
    return re.sub(r"[^\w]+", " ", s).strip()


def name_keys(name: str) -> set[str]:
    """Folded forms of an official municipal name a native label may equal."""
    f = fold(name)
    keys = {f}
    head = name.split(",")[0]
    keys.add(fold(head))
    for part in re.split(r"\s+/\s+|/", head):  # bilingual names: "Bruxelles / Brussel", "Biel/Bienne"
        keys.add(fold(part))
    for k in list(keys):
        keys.add(LEADING.sub("", k))
        keys.add(TRAILING.sub("", k))
    return {k for k in keys if k}


def read_items(countries: set[str]) -> dict[str, list[dict]]:
    """GISCO country code -> items {point, pop, en, natives} (one per Wikidata item)."""
    out: dict[str, list[dict]] = {}
    for cc in sorted(countries):
        path = LABELS_DIR / f"{cc}.csv"
        if not path.is_file():
            continue
        items: dict[str, dict] = {}
        with path.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                m = POINT_RE.match(r.get("coord") or "")
                if not m or not r.get("en") or not r.get("native"):
                    continue
                it = items.setdefault(r["item"], {"point": Point(float(m[1]), float(m[2])), "pop": 0.0,
                                                  "en": r["en"].strip(), "natives": set()})
                it["pop"] = max(it["pop"], float(r["pop"] or 0))
                it["natives"].add(fold(r["native"]))
        out[cc] = list(items.values())
    return out


def exonyms(features: list[dict]) -> dict[str, str]:
    """region_id -> English name, for the LAU features (GeoJSON dicts with region_id, name, country)."""
    by_country: dict[str, list[dict]] = defaultdict(list)
    for f in features:
        by_country[f["properties"]["country"]].append(f)
    items = read_items(set(by_country))
    out: dict[str, str] = {}
    for cc, feats in by_country.items():
        its = items.get(cc)
        if not its:
            continue
        geoms = [shape(f["geometry"]) for f in feats]
        tree = STRtree(geoms)
        found: dict[int, list[dict]] = defaultdict(list)
        for it in its:
            for i in tree.query(it["point"], predicate="intersects"):
                found[int(i)].append(it)
        for i, cands in found.items():
            p = feats[i]["properties"]
            keys = name_keys(p["name"])
            match = []
            for c in cands:
                en = MUNICIPALITY_SUFFIX.sub("", c["en"]).strip()
                if not en or "," in en or AREA_LABEL.search(en) or not c["natives"] & keys:
                    continue
                alike = max(difflib.SequenceMatcher(None, fold(en), k).ratio() for k in keys) >= SIMILAR
                if alike or c["pop"] >= DISTINCT_MIN_POPULATION:
                    match.append((c["pop"], en))
            if not match:
                continue
            en = max(match)[1]  # the most populous item (the city before a parish of the same name)
            name = str(p["name"])
            head = name.split(",")[0].strip()
            e, h = fold(en), fold(head)
            parts = [fold(x) for x in re.split(r"\s+/\s+|/", head) if fold(x)]
            if len(parts) > 1:
                # An officially bilingual name ("Donostia / San Sebastián", "Bressanone/Brixen"): a label that is
                # one of its names, or only a part or reordering of them, picks a side and adds nothing; keep the
                # official name. Only a distinct exonym is used (Brussels, Antwerp, Ghent).
                words = set(e.split())
                if any(words <= set(x.split()) or set(x.split()) <= words for x in parts):
                    continue
            elif h == e or h.startswith(f"{e} "):
                en = head  # the label only drops a qualifier ("Halle" for "Halle (Westf.)"): keep the qualifier
            elif f" {h} " in f" {e} ":
                continue  # the label only adds to the name ("Cangas de Morrazo" for Cangas): nothing gained
            if fold(en) != fold(name) and en != name:
                out[p["region_id"]] = en
    return out
