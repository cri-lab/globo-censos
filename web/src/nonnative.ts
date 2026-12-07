/**
 * Whole-population colouring of the place-of-birth and citizenship modes (2026-11-29, user decision: "you have to pick
 * one way to show the data... always take into consideration the entirety of the population"). It replaces the R2
 * non-native view (fill = largest foreign group, natives left out), which painted Germany by Poland (1.8 %).
 *
 * Every region is painted by the largest group of its WHOLE population, natives included, like every other mode.
 * Tables that include natives ("Reporting country", "Native", "Born in Canada"...) need nothing special. Tables that
 * cover ONLY people born abroad or foreign citizens (config/natives.yaml `foreign_only`: Germany's Microcensus and
 * Central Register of Foreigners, the US foreign-born table...) are ranked over the region's total population
 * (official population statistic): each published group by its count / population, and the people the table does not
 * cover (born in the country / its citizens) as one more group, REST_CATEGORY, drawn in the country's colour. That
 * group only ranks the groups (fill and hatching); its size is never shown as a figure (CLAUDE.md: a foreign-only
 * register is never subtracted from another source). Without a known population the table is drawn as published.
 * Colouring only: the detail panel still lists every category as published.
 */
import natives from "./natives.json" with { type: "json" };
import { modeVariable } from "./categories.ts";
import { REST_CATEGORY } from "./palette.ts";
import { t, tMaybe } from "./i18n.ts";
import type { CategoryRow, ModePayload } from "./styling.ts";
import { parsePayload } from "./modes.ts";
import { baseSource } from "./source-alias.ts";
import { homeContinentOf } from "./regroup.ts";

interface NativeSpec {
  native: string[];
  neutral: string[];
  foreign_only: boolean;
  partly_native?: string[];
  unranked?: string[];
}

const NATIVES = natives as Record<string, Record<string, NativeSpec>>;

export function nativeSpec(sourceId: string | undefined, modeKey: string): NativeSpec | undefined {
  // older years whose source has no newest edition of its own (e.g. Portugal's 2011 census) keep their native list
  // under their own id
  return sourceId ? (NATIVES[baseSource(sourceId)] ?? NATIVES[sourceId])?.[modeVariable(modeKey)] : undefined;
}

/** Whether a payload is a foreign-only table that can be ranked over a known total population. */
/**
 * Name of the people a foreign-only table does not cover (e.g. "German citizens" for Germany's register of
 * foreigners), shown first in the panel and tooltip without a figure: it would be the region's population minus the
 * table, two different sources (CLAUDE.md). Per source in en.json `rest.<source_id>`, else a generic name.
 */
export function restLabel(sourceId: string | null | undefined): string {
  return (sourceId && tMaybe(`rest.${baseSource(sourceId)}`)) || t("tooltip.rest");
}

export function rankedOverPopulation(payload: ModePayload | null, modeKey: string, population?: number | null): boolean {
  return !!payload && !payload.nodata && !!payload.cats?.length && !!nativeSpec(payload.source_id, modeKey)?.foreign_only
    && typeof population === "number" && population > 0;
}

// Per payload object and population: the result does not depend on the threshold or the mode switch.
const CACHE = new WeakMap<object, Map<string, ModePayload>>();

/**
 * The payload to classify for the map: foreign-only tables become shares of the whole population plus REST_CATEGORY
 * (the people the table does not cover); every other payload is returned unchanged.
 */
export function wholePopulationPayload(raw: unknown, modeKey: string, population?: number | null): unknown {
  const payload = parsePayload(raw);
  if (!payload || !rankedOverPopulation(payload, modeKey, population)) return raw;
  const pop = population as number;
  let byPop = CACHE.get(payload);
  if (!byPop) CACHE.set(payload, (byPop = new Map()));
  // In the continental view the uncovered people (nationals / born in the country) are part of the country's own
  // continent (user decision 2026-12-07): no separate REST_CATEGORY row then.
  const home = homeContinentOf(raw) ?? homeContinentOf(payload);
  const k = `${modeKey}|${pop}|${home ?? ""}`;
  let out = byPop.get(k);
  if (!out) {
    const cats = payload.cats as CategoryRow[];
    const counted = cats.reduce((sum, [, , v]) => sum + v, 0);
    const rows: CategoryRow[] = cats.map(([c, , v]) => [c, v / pop, v]);
    const restShare = Math.max(0, 1 - counted / pop);
    const own = home ? rows.find(([c]) => c === home) : undefined;
    if (own) own[1] += restShare;
    else if (home) rows.push([home, restShare, 0]);
    else rows.unshift([REST_CATEGORY, restShare, 0]);
    if (home) rows.sort((a, b) => b[1] - a[1]);
    out = { ...payload, cats: rows };
    byPop.set(k, out);
  }
  return out;
}
