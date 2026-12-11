/**
 * One map mode per variable (Q47, pure module).
 *
 * Each of the five modes (country of birth, ethnicity, nationality, language, religion) draws every
 * covered country at once. For each mode and area, unified-modes.json lists the exact census or register
 * variables (mode keys) in priority order; each country draws the first one it publishes data for, in
 * that variable's boundary version (so NUTS 2021 and NUTS 2024 never overlap). The other variables are
 * variants: picking one draws it in every country that has it, the rest keep their main variable.
 * Figures of different variables are never merged; panel and tooltip name the exact variable.
 */
import config from "./unified-modes.json" with { type: "json" };
import type { ModeKind } from "./modes.ts";
import { LATER_CENSUS_CUTOFF, laterCensusAt } from "./timeline.ts";

export type AreaKey = "us" | "canada" | "europe" | "uk";

const CONFIG = config as unknown as Record<ModeKind, Partial<Record<AreaKey, string[]>>>;

/** Mode keys of a mode in an area, in priority order (empty when the area has none). */
export function kindKeys(kind: ModeKind, area: AreaKey): string[] {
  return CONFIG[kind]?.[area] ?? [];
}

/** Every mode key a mode can draw, in area order, once each (the variants of the mode). */
export function allKindKeys(kind: ModeKind, areas: readonly AreaKey[]): string[] {
  return [...new Set(areas.flatMap((a) => kindKeys(kind, a)))];
}

/** Candidate keys of an area for the current variant (null = main variable of each country). */
export function candidateKeys(kind: ModeKind, area: AreaKey, variant: string | null): string[] {
  const keys = kindKeys(kind, area);
  if (variant === null || !keys.includes(variant)) return keys;
  return [variant, ...keys.filter((k) => k !== variant)];
}

export interface ResolveInput {
  /** Feature properties: `country` groups features (one group when absent), `boundary_version` filters. */
  props: Record<string, unknown>[];
  /** Candidate keys in priority order (the variant first when one is picked). */
  keys: string[];
  /** True when feature i has a real breakdown (not "no data") for key. */
  hasData: (key: string, i: number) => boolean;
  /** True when feature i has any payload (data or "no data") for key. */
  hasPayload: (key: string, i: number) => boolean;
  /** Boundary version drawn for a key, or null when the collection has a single geometry. */
  versionOf: (key: string) => string | null;
  /**
   * Timeline (Q84): only figures with a reference year up to `asOf` count as data, and each country draws the key
   * with its newest such figures (ties in priority order) unless `priorityFirst` (a variant picked by the user).
   * Absent or null: today's view, the first key with data in priority order.
   */
  asOf?: number | null;
  yearOf?: (key: string, i: number) => number | null;
  priorityFirst?: boolean;
  /**
   * Start-of-timeline fallback (timeline.ts LATER_CENSUS_CUTOFF): a country with no figures up to `asOf` in any key
   * draws the key with the earliest figures dated up to this year (first in priority order on a tie, or the first in
   * priority order when `priorityFirst`). Absent: timeline.ts's constant; null: no fallback.
   */
  laterCutoff?: number | null;
}

/**
 * Key drawn by each feature, or null when the feature is not drawn (another boundary version of its
 * country, or no candidate key at all).
 */
/**
 * Group whose features share one main variable: the country, except in the United Kingdom, whose four nations
 * publish their own censuses and surveys (local authority codes start with E, W, S or N). The Annual Population
 * Survey covers Great Britain only, so Northern Ireland keeps its census while the rest draws the survey (Q83).
 */
export function dataGroup(p: Record<string, unknown>): string {
  const country = String(p.country ?? "");
  return country === "UK" && typeof p.region_id === "string" && /^[EWSN]\d{8}$/.test(p.region_id)
    ? `UK-${p.region_id[0]}`
    : country;
}

// Features of each country, per properties array (they never change once loaded; resolveKeys runs on every repaint).
const GROUPS = new WeakMap<Record<string, unknown>[], number[][]>();
function countryGroups(props: Record<string, unknown>[]): number[][] {
  let out = GROUPS.get(props);
  if (!out) {
    const groups = new Map<string, number[]>();
    props.forEach((p, i) => {
      const g = dataGroup(p);
      const list = groups.get(g);
      if (list) list.push(i);
      else groups.set(g, [i]);
    });
    out = [...groups.values()];
    GROUPS.set(props, out);
  }
  return out;
}

// Index of every feature by region_id, per properties array (for derived units listing their `components`).
const BY_ID = new WeakMap<Record<string, unknown>[], Map<string, number[]>>();
function indexById(props: Record<string, unknown>[]): Map<string, number[]> {
  let out = BY_ID.get(props);
  if (!out) {
    out = new Map();
    props.forEach((p, i) => {
      if (typeof p.region_id !== "string") return;
      const list = out!.get(p.region_id);
      if (list) list.push(i);
      else out!.set(p.region_id, [i]);
    });
    BY_ID.set(props, out);
  }
  return out;
}

export function resolveKeys(input: ResolveInput): (string | null)[] {
  const { props, keys, hasPayload } = input;
  const asOf = input.asOf ?? null;
  const yearOf = input.yearOf;
  const hasData = asOf === null || !yearOf
    ? input.hasData
    : (key: string, i: number) => input.hasData(key, i) && (yearOf(key, i) ?? Infinity) <= asOf;
  const cutoff = input.laterCutoff === undefined ? LATER_CENSUS_CUTOFF : input.laterCutoff;
  // Figures shown by the start-of-timeline fallback (only reached for countries without figures up to asOf).
  const hasLater = asOf === null || !yearOf || cutoff === null
    ? () => false
    : (key: string, i: number) => input.hasData(key, i) && laterCensusAt(yearOf(key, i), asOf, cutoff);
  const drawable = (key: string, i: number): boolean => hasData(key, i) || hasLater(key, i);
  const out: (string | null)[] = new Array(props.length).fill(null);
  if (keys.length === 0) return out;
  const versions = new Map(keys.map((k) => [k, input.versionOf(k)]));
  const versionOf = (key: string) => versions.get(key) ?? null;
  const inVersion = (key: string, i: number): boolean => {
    const v = versionOf(key);
    return v === null || props[i].boundary_version == null || props[i].boundary_version === v;
  };
  // A feature completing every version (no `boundary_version`: the whole Faroe Islands at the country level) is
  // drawn only in the modes it has figures for, so it never hides its country's finer regions under "no data".
  const unversioned = (key: string, i: number): boolean => versionOf(key) !== null && props[i].boundary_version == null;
  for (const members of countryGroups(props)) {
    const chosen =
      // Newest figures first (Q48/Q58), also in today's view (asOf null): a country whose newest figures are in a
      // lower-priority variable (Germany: Microcensus 2025 vs Zensus 2011) draws that variable.
      (yearOf && !input.priorityFirst ? newestKey(keys, members, inVersion, hasData, yearOf) : undefined) ??
      keys.find((k) => members.some((i) => inVersion(k, i) && hasData(k, i))) ??
      (yearOf && !input.priorityFirst ? earliestKey(keys, members, inVersion, hasLater, yearOf) : undefined) ??
      keys.find((k) => members.some((i) => inVersion(k, i) && hasLater(k, i))) ??
      keys.find((k) => members.some((i) => inVersion(k, i) && hasPayload(k, i))) ??
      keys[0];
    for (const i of members) if (inVersion(chosen, i) && (!unversioned(chosen, i) || hasPayload(chosen, i))) out[i] = chosen;
  }
  // A historic unit (a published unit that no longer matches today's regions, e.g. Mazowieckie before its split into
  // two NUTS 2 regions: pipeline/build_historic_units.py) gives way to today's regions as soon as one of them has
  // figures for the key as new as its own, so the two never overlap.
  props.forEach((p, i) => {
    const key = out[i];
    if (key === null || p.historic !== true || !Array.isArray(p.components) || !drawable(key, i)) return;
    const own = yearOf?.(key, i) ?? -Infinity;
    const byId = indexById(props);
    const newer = p.components.some((c) => (byId.get(String(c)) ?? []).some((j) =>
      j !== i && props[j].historic !== true && out[j] === key && drawable(key, j) && (yearOf?.(key, j) ?? -Infinity) >= own));
    if (newer) out[i] = null;
  });
  // A derived unit (the union of regions published only together, e.g. German Kreise in the foreigners' register)
  // drawn with figures hides the regions it is made of, which have only "no data" for that key.
  props.forEach((p, i) => {
    const key = out[i];
    if (key === null || !Array.isArray(p.components) || !drawable(key, i)) return;
    const byId = indexById(props);
    for (const c of p.components) for (const j of byId.get(String(c)) ?? []) if (out[j] === key && !drawable(key, j)) out[j] = null;
  });
  // The other way round: a derived unit without figures for the key (Portugal's concelhos, dissolved from the civil
  // parishes, in the modes only the parishes publish) is not drawn over components that have them.
  props.forEach((p, i) => {
    const key = out[i];
    if (key === null || !Array.isArray(p.components) || drawable(key, i)) return;
    const byId = indexById(props);
    if (p.components.some((c) => (byId.get(String(c)) ?? []).some((j) => out[j] === key && drawable(key, j)))) out[i] = null;
  });
  return out;
}

/** Key whose figures in a country are the newest (first in priority order on a tie), undefined when none has data. */
function newestKey(keys: string[], members: number[], inVersion: (k: string, i: number) => boolean,
  hasData: (k: string, i: number) => boolean, yearOf: (k: string, i: number) => number | null): string | undefined {
  let best: string | undefined;
  let bestYear = -Infinity;
  for (const k of keys) {
    let year = -Infinity;
    for (const i of members) if (inVersion(k, i) && hasData(k, i)) year = Math.max(year, yearOf(k, i) ?? -Infinity);
    if (year > bestYear) {
      best = k;
      bestYear = year;
    }
  }
  return best;
}

/** Key whose figures in a country are the earliest (first in priority order on a tie), undefined when none has any. */
function earliestKey(keys: string[], members: number[], inVersion: (k: string, i: number) => boolean,
  has: (k: string, i: number) => boolean, yearOf: (k: string, i: number) => number | null): string | undefined {
  let best: string | undefined;
  let bestYear = Infinity;
  for (const k of keys) {
    let year = Infinity;
    for (const i of members) if (inVersion(k, i) && has(k, i)) year = Math.min(year, yearOf(k, i) ?? Infinity);
    if (year < bestYear) {
      best = k;
      bestYear = year;
    }
  }
  return best;
}
