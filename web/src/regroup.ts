/**
 * Display-time regrouping of census categories (user decisions 2026-12-07, pure module).
 *
 * 1. Born in the reporting country (`mergeHome`): in the place-of-birth modes, every category of people born inside
 *    the reporting country (same municipality, other region, "Reporting country", "Native"...: the `native` list of
 *    config/natives.yaml) becomes ONE category named after the country ("Greece"). The user does not want births
 *    within the country split by region, nor the generic name "Reporting country". Sources whose native list holds
 *    several countries (one per region, e.g. the multi-country Eurostat 2001 table) are excluded with `merge: false`.
 * 2. Continental view (`setContinental`): an optional switch that merges, in the country-of-birth and nationality
 *    modes, every category with a continent (config/continents.yaml via palette.json `continent`) into one category
 *    per continent ("European", "American"...); the reporting country's own people count in its continent.
 *    Categories without a continent (unknown, stateless, "other countries") stay as published.
 *
 * Merged categories carry a reserved prefix (HOME_PREFIX / CONTINENT_PREFIX + display name) so the colour and the
 * label never collide with a published category. The processed data keep every category as published; this only
 * changes what the map, tooltip and panel show.
 */
import natives from "./natives.json" with { type: "json" };
import palette from "./palette.json" with { type: "json" };
import { modeVariable } from "./categories.ts";
import { baseSource } from "./source-alias.ts";
import type { CategoryRow, ModePayload } from "./styling.ts";

export const HOME_PREFIX = "__home__:";
export const CONTINENT_PREFIX = "__continent__:";

interface ContinentPalette {
  continents?: Record<string, { label: string; color: string }>;
  home_continent?: Record<string, string>;
  modes: Record<string, { continent?: Record<string, string> }>;
}
const PALETTE = palette as unknown as ContinentPalette;

let continental = false;
/** Continental view on or off (the payloads read it on every access, so a repaint is enough after a change). */
export function setContinental(on: boolean): void {
  continental = on;
}
export function isContinental(): boolean {
  return continental;
}

/** Whether the continental view does anything in a map mode: only country of birth and nationality (Q144). */
export function continentalAppliesTo(kind: string): boolean {
  return kind === "birthplace" || kind === "nationality";
}

/** Whether a mode key is one of the continental view (country of birth and nationality variables). */
export function isContinentalKey(modeKey: string): boolean {
  return /birth|citizen|nationalit/.test(modeVariable(modeKey));
}

/** Colour of a merged continent category ("__continent__:European"), undefined for other categories. */
export function continentColor(category: string): string | undefined {
  if (!category.startsWith(CONTINENT_PREFIX)) return undefined;
  const label = category.slice(CONTINENT_PREFIX.length);
  return Object.values(PALETTE.continents ?? {}).find((c) => c.label === label)?.color;
}

function continentLabel(id: string | undefined): string | undefined {
  return id ? PALETTE.continents?.[id]?.label : undefined;
}

interface Spec {
  native: string[];
  merge?: boolean;
}
const NATIVES = natives as unknown as Record<string, Record<string, Spec>>;

// Region-code prefixes that are not ISO 3166 codes (NUTS uses EL for Greece and UK for the United Kingdom).
const ISO_ALIASES: Record<string, string> = { EL: "GR", UK: "GB" };
const NAMES = new Map<string, string>();

/** English name of a country code (CLDR names via Intl; the code itself as a fallback). */
export function countryNameOf(code: string): string {
  let name = NAMES.get(code);
  if (name === undefined) {
    try {
      name = new Intl.DisplayNames(["en"], { type: "region" }).of(ISO_ALIASES[code] ?? code) ?? code;
    } catch {
      name = code;
    }
    NAMES.set(code, name);
  }
  return name;
}

/** Whether a mode key is a place-of-birth variable (the only ones whose home categories are merged). */
export function isBirthplaceKey(modeKey: string): boolean {
  return /birth/.test(modeVariable(modeKey));
}

function nativeSpec(sourceId: string, modeKey: string): Spec | undefined {
  return (NATIVES[baseSource(sourceId)] ?? NATIVES[sourceId])?.[modeVariable(modeKey)];
}

// Native categories by source and mode (read on every access of a regrouped payload: built once).
const NATIVE_SETS = new Map<string, Set<string>>();
function nativeSetOf(sourceId: string, modeKey: string): Set<string> {
  const k = `${sourceId}|${modeKey}`;
  let set = NATIVE_SETS.get(k);
  if (!set) NATIVE_SETS.set(k, (set = new Set(nativeSpec(sourceId, modeKey)?.native ?? [])));
  return set;
}

function homeSet(sourceId: string, modeKey: string): Set<string> | null {
  const spec = nativeSpec(sourceId, modeKey);
  if (!spec || spec.merge === false || !spec.native.length) return null;
  return new Set(spec.native);
}

/** Display name of a merged category ("Greece" for "__home__:Greece"), or null for any other category. */
export function mergedLabel(category: string): string | null {
  if (category.startsWith(HOME_PREFIX)) return category.slice(HOME_PREFIX.length);
  return category.startsWith(CONTINENT_PREFIX) ? category.slice(CONTINENT_PREFIX.length) : null;
}

/**
 * Rows with every category that has a continent merged into one row per continent, largest first; `continentOf`
 * gives the continent label of a category, or undefined to keep it as published.
 */
export function mergeContinents(rows: CategoryRow[], continentOf: (c: string) => string | undefined): CategoryRow[] {
  const sums = new Map<string, CategoryRow>();
  const out: CategoryRow[] = [];
  for (const row of rows) {
    const label = continentOf(row[0]);
    if (!label) {
      out.push(row);
      continue;
    }
    const name = CONTINENT_PREFIX + label;
    const had = sums.get(name);
    if (had) {
      had[1] += row[1];
      had[2] += row[2];
    } else {
      const merged: CategoryRow = [name, row[1], row[2]];
      sums.set(name, merged);
      out.push(merged);
    }
  }
  return out.sort((a, b) => b[1] - a[1]);
}

/** Rows with the categories of `members` summed into one row `name`, placed where the first of them was. */
export function mergeRows(rows: CategoryRow[], isMember: (c: string) => boolean, name: string): CategoryRow[] {
  let share = 0;
  let value = 0;
  let at = -1;
  const out: CategoryRow[] = [];
  for (const row of rows) {
    if (isMember(row[0])) {
      if (at < 0) at = out.length;
      share += row[1];
      value += row[2];
    } else out.push(row);
  }
  if (at >= 0) out.splice(at, 0, [name, share, value]);
  return out;
}

class RegroupedPayload implements ModePayload {
  readonly year: number;
  readonly source_id: string;
  private readonly inner: ModePayload;
  private readonly home: Set<string> | null;
  private readonly name: string;
  private readonly modeKey: string;
  private readonly country: string;
  constructor(inner: ModePayload, home: Set<string> | null, name: string, modeKey: string, country: string) {
    this.inner = inner;
    this.home = home;
    this.name = name;
    this.modeKey = modeKey;
    this.country = country;
    this.year = inner.year;
    this.source_id = inner.source_id;
  }
  get cats(): CategoryRow[] {
    const rows = this.inner.cats ?? [];
    const merged = this.home ? mergeRows(rows, (c) => this.home!.has(c), this.name) : rows;
    if (!continental || !isContinentalKey(this.modeKey)) return merged;
    const table = PALETTE.modes[this.modeKey]?.continent ?? {};
    const native = nativeSetOf(this.source_id, this.modeKey);
    const home = continentLabel(PALETTE.home_continent?.[this.country] ?? "europe");
    return mergeContinents(merged, (c) => (c.startsWith(HOME_PREFIX) || native.has(c) ? home : continentLabel(table[c])));
  }
  /**
   * The merged category of the reporting country's own continent ("__continent__:European") while the continental
   * view applies, else undefined: a foreign-only table's uncovered people (nationals / born in the country) count
   * there (user decision 2026-12-07, nonnative.ts).
   */
  get homeContinent(): string | undefined {
    if (!continental || !isContinentalKey(this.modeKey)) return undefined;
    const label = continentLabel(PALETTE.home_continent?.[this.country] ?? "europe");
    return label ? CONTINENT_PREFIX + label : undefined;
  }
  toJSON(): ModePayload {
    return { year: this.year, source_id: this.source_id, cats: this.cats };
  }
}

/** The home-continent category of a regrouped payload while the continental view applies (see homeContinent). */
export function homeContinentOf(payload: unknown): string | undefined {
  return payload instanceof RegroupedPayload ? payload.homeContinent : undefined;
}

/**
 * The payload as the map shows it: in the place-of-birth modes its born-in-the-country categories merged into one
 * named after `country` (a region-code prefix such as "EL"), and in the country-of-birth and nationality modes the
 * continental view when it is on. Unchanged for "no data" and for modes neither applies to.
 */
export function regroup(payload: ModePayload | null, modeKey: string, country: string | null | undefined): ModePayload | null {
  if (!payload || payload.nodata || !country) return payload;
  const home = isBirthplaceKey(modeKey) ? homeSet(payload.source_id, modeKey) : null;
  if (!home && !isContinentalKey(modeKey)) return payload;
  return new RegroupedPayload(payload, home, HOME_PREFIX + countryNameOf(country), modeKey, country);
}

/** Born-in-the-country merge only (the continental view off), kept for callers and tests of that rule alone. */
export function mergeHome(payload: ModePayload | null, modeKey: string, country: string | null | undefined): ModePayload | null {
  if (!payload || payload.nodata || !country || !isBirthplaceKey(modeKey)) return payload;
  const home = homeSet(payload.source_id, modeKey);
  if (!home) return payload;
  return new RegroupedPayload(payload, home, HOME_PREFIX + countryNameOf(country), modeKey, country);
}
