/**
 * Display-time regrouping of census categories (user decisions 2026-12-07, pure module).
 *
 * 1. Born in the reporting country (`mergeHome`): in the place-of-birth modes, every category of people born inside
 *    the reporting country (same municipality, other region, "Reporting country", "Native"...: the `native` list of
 *    config/natives.yaml) becomes ONE category named after the country ("Greece"). The user does not want births
 *    within the country split by region, nor the generic name "Reporting country". Sources whose native list holds
 *    several countries (one per region, e.g. the multi-country Eurostat 2001 table) are excluded with `merge: false`.
 * 2. Continental view (`continental`): an optional switch that merges every country category into its continent
 *    (continents.ts).
 *
 * Merged categories carry a reserved prefix (HOME_PREFIX / CONTINENT_PREFIX + display name) so the colour and the
 * label never collide with a published category. The processed data keep every category as published; this only
 * changes what the map, tooltip and panel show.
 */
import natives from "./natives.json" with { type: "json" };
import { modeVariable } from "./categories.ts";
import { baseSource } from "./source-alias.ts";
import type { CategoryRow, ModePayload } from "./styling.ts";

export const HOME_PREFIX = "__home__:";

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

function homeSet(sourceId: string, modeKey: string): Set<string> | null {
  const spec = (NATIVES[baseSource(sourceId)] ?? NATIVES[sourceId])?.[modeVariable(modeKey)];
  if (!spec || spec.merge === false || !spec.native.length) return null;
  return new Set(spec.native);
}

/** Display name of a merged category ("Greece" for "__home__:Greece"), or null for any other category. */
export function mergedLabel(category: string): string | null {
  return category.startsWith(HOME_PREFIX) ? category.slice(HOME_PREFIX.length) : null;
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

class MergedPayload implements ModePayload {
  readonly year: number;
  readonly source_id: string;
  private readonly inner: ModePayload;
  private readonly home: Set<string>;
  private readonly name: string;
  constructor(inner: ModePayload, home: Set<string>, name: string) {
    this.inner = inner;
    this.home = home;
    this.name = name;
    this.year = inner.year;
    this.source_id = inner.source_id;
  }
  get cats(): CategoryRow[] {
    return mergeRows(this.inner.cats ?? [], (c) => this.home.has(c), this.name);
  }
  toJSON(): ModePayload {
    return { year: this.year, source_id: this.source_id, cats: this.cats };
  }
}

/**
 * The payload with its born-in-the-country categories merged into one named after `country` (a region-code prefix
 * such as "EL"); unchanged when the mode is not a place-of-birth one, the source lists no native category or opts
 * out, or the payload is "no data".
 */
export function mergeHome(payload: ModePayload | null, modeKey: string, country: string | null | undefined): ModePayload | null {
  if (!payload || payload.nodata || !country || !isBirthplaceKey(modeKey)) return payload;
  const home = homeSet(payload.source_id, modeKey);
  if (!home) return payload;
  return new MergedPayload(payload, home, HOME_PREFIX + countryNameOf(country));
}
