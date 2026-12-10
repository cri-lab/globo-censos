/**
 * Category colours by family (generated from config/palette.yaml by pipeline/build_palette.py).
 * Design decision, easy to change: edit the YAML and regenerate palette.json.
 */
import palette from "./palette.json" with { type: "json" };
import natives from "./natives.json" with { type: "json" };
import { modeVariable } from "./categories.ts";
import { isResidualDefault, provisionalColor } from "./styling.ts";
import { baseSource } from "./source-alias.ts";
import { continentColor } from "./regroup.ts";

interface ModePalette {
  colors: Record<string, string>;
  family: Record<string, string>;
  residual: string[];
  /** Colour of a "home" category (a country's own name, e.g. "Estonia") where it is a foreign country. */
  abroad_colors?: Record<string, string>;
  abroad_family?: Record<string, string>;
  /** Election mode: party names used by another family in some countries ({country code: {party: colour}}). */
  by_country?: Record<string, Record<string, string>>;
  by_country_family?: Record<string, Record<string, string>>;
}

interface Palette {
  families: Record<string, { color: string; label: string }>;
  modes: Record<string, ModePalette>;
  /** EU4-style colour of each nation (config/palette.yaml `nations`). */
  nations?: Record<string, string>;
  /** Source folder -> nation, or {region code prefix: nation} for sources covering several countries. */
  source_nations?: Record<string, string | Record<string, string>>;
}

const PALETTE = palette as Palette;
/** {source_id: {variable: {native, partly_native, ...}}} (config/natives.yaml). */
const NATIVES = natives as Record<string, Record<string, { native: string[]; partly_native?: string[] }>>;

/**
 * Whether a "home" category is a foreign country for this source: the source has a native list
 * (config/natives.yaml) and the category is not on it (e.g. "Estonia" in Finland's register).
 * Without a source or a native list the category keeps its home colour.
 */
function isAbroad(modeKey: string, category: string, sourceId: string | undefined): boolean {
  if (!sourceId || !PALETTE.modes[modeKey]?.abroad_colors?.[category]) return false;
  // older years whose source has no newest edition of its own keep their native list under their own id
  const spec = (NATIVES[baseSource(sourceId)] ?? NATIVES[sourceId])?.[modeVariable(modeKey)];
  if (!spec) return false;
  return !spec.native.includes(category) && !(spec.partly_native ?? []).includes(category);
}
const residualSets = new Map<string, Set<string>>(
  Object.entries(PALETTE.modes).map(([k, m]) => [k, new Set(m.residual)]),
);

/**
 * Colour of a category in a mode; categories missing from the palette get a stable fallback hue.
 * With `sourceId`, a country's own name is painted "home" only where that source counts it as native.
 */
/** Pseudo-category of foreign-only tables ranked over the whole population: the people the table does not cover. */
export const REST_CATEGORY = "__rest_of_population__";

export function colorFor(modeKey: string | undefined, category: string, sourceId?: string, regionId?: string): string {
  if (category === REST_CATEGORY) return homeNationColor(sourceId, regionId) ?? PALETTE.families.home.color;
  // born in the reporting country, merged into one category named after it (regroup.ts)
  if (category.startsWith("__continent__:")) return continentColor(category) ?? PALETTE.families.europe.color;
  if (category.startsWith("__home__:")) return homeNationColor(sourceId, regionId) ?? nationColorByName(category.slice(9)) ?? PALETTE.families.home.color;
  if (modeKey && isAbroad(modeKey, category, sourceId)) return PALETTE.modes[modeKey].abroad_colors![category];
  const m = modeKey ? PALETTE.modes[modeKey] : undefined;
  // Home categories that do not name the nation ("Reporting country", "Native"...): the source country's colour.
  if (m?.family[category] === "home") {
    const home = homeNationColor(sourceId, regionId);
    if (home) return home;
  }
  const local = regionId ? m?.by_country?.[regionId.slice(0, 2)]?.[category] : undefined;
  return local ?? m?.colors[category] ?? provisionalColor(category);
}

/** Nation colour of the country a source (and, for multi-country sources, a region code) belongs to. */
export function homeNationColor(sourceId: string | undefined, regionId?: string): string | undefined {
  if (!sourceId) return undefined;
  const spec = PALETTE.source_nations?.[sourceId.split("/")[0]];
  let nation: string | undefined;
  if (typeof spec === "string") nation = spec;
  else if (spec && regionId) {
    let best = "";
    for (const prefix of Object.keys(spec)) if (regionId.startsWith(prefix) && prefix.length > best.length) best = prefix;
    nation = best ? spec[best] : undefined;
  }
  return nation ? PALETTE.nations?.[nation] : undefined;
}

/** Predicate of the categories that never paint or hatch a region in this mode. */
export function residualFor(modeKey: string | undefined): (category: string) => boolean {
  const set = modeKey ? residualSets.get(modeKey) : undefined;
  return (category) => isResidualDefault(category) || (set?.has(category) ?? false);
}

/** Families used by a mode, in display order, for the legend: [label, colour]. */
export function familiesFor(modeKey: string | undefined): [string, string][] {
  const m = modeKey ? PALETTE.modes[modeKey] : undefined;
  if (!m) return [];
  const ids = [...new Set(Object.values(m.family))].sort();
  return ids.map((id) => [PALETTE.families[id].label, PALETTE.families[id].color]);
}

/** Family colour of a category (the base hue of its family); category colour when it has no family. */
export function familyColorFor(modeKey: string | undefined, category: string, sourceId?: string): string {
  const m = modeKey ? PALETTE.modes[modeKey] : undefined;
  const fam = modeKey && isAbroad(modeKey, category, sourceId) ? m?.abroad_family?.[category] : m?.family[category];
  // Nation-coloured categories have no family hue: their own colour (the "nation" family colour is a legend gradient).
  return fam && fam !== "nation" && fam !== "home" ? PALETTE.families[fam].color : colorFor(modeKey, category, sourceId);
}

/** Label of the "nation" family (countries in their own colour), shown in the legend by nationsWithColors instead. */
export const NATION_FAMILY_LABEL = PALETTE.families.nation?.label;
/** Preferred nation when several share one colour (England, Northern Ireland and the UK). */
const NATION_PREFERRED = new Set(["uk"]);

/** Nations whose own colour is among `colors` (lower-case hex): [nation id, colour], one per colour, by id. */
export function nationsWithColors(colors: Set<string>): [string, string][] {
  const byColor = new Map<string, string>();
  for (const [id, color] of Object.entries(PALETTE.nations ?? {})) {
    const c = color.toLowerCase();
    if (!colors.has(c)) continue;
    const had = byColor.get(c);
    if (!had || (NATION_PREFERRED.has(id) && !NATION_PREFERRED.has(had))) byColor.set(c, id);
  }
  return [...byColor.entries()].map(([c, id]) => [id, c] as [string, string]).sort((a, b) => a[0].localeCompare(b[0]));
}

/** English name of a nation id: an explicit name when given, else the id in title case ("el_salvador" -> "El Salvador"). */
export function nationName(id: string, explicit?: string): string {
  if (explicit) return explicit;
  return id.split("_").map((w, i) => (i > 0 && ["and", "of", "the"].includes(w) ? w : w[0].toUpperCase() + w.slice(1))).join(" ");
}

/** Sample colours for the legend's ramp and hatching swatches (families "europe" and "home" of config/palette.yaml). */
export const LEGEND_SAMPLE = { fill: PALETTE.families.europe.color, hatch: PALETTE.families.home.color };

/** Nation colour by English country name ("Greece" -> nations.greece), for categories merged at display time. */
export function nationColorByName(name: string): string | undefined {
  const id = name.toLowerCase().replace(/&/g, "and").replace(/[^a-z]+/g, "_").replace(/^_|_$/g, "");
  return PALETTE.nations?.[id];
}
