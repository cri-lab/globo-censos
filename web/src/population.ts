/**
 * Total population of a region (pure, Phase 0c F2, QUESTIONS.md Q58.3).
 *
 * build_dev_geojson.py adds `population` = [total, year, source_id] to the regions whose official
 * population statistic is loaded (data/processed/population/). It is a separate field: never mixed with
 * the shares of the map modes, and shown with its own year and source (registers that only count
 * foreign residents need it as context).
 */
import { t, tMaybe } from "./i18n.ts";
import { baseSource } from "./source-alias.ts";

// One formatter for every count: toLocaleString builds a new one on each call (slow in hover tooltips and long panels).
const COUNT_FORMAT = new Intl.NumberFormat("en-US");

/** "7,113,886" (en-US grouping). */
export function formatCount(value: number): string {
  return COUNT_FORMAT.format(value);
}

export interface Population {
  value: number;
  year: number;
  sourceId: string;
  /** Boundary version the figure was published for, when it is not the region's own (Q59: NUTS 2024 on NUTS 2021). */
  from?: string;
  /** Population of the same reference date as the foreign-only table it is used with (`population_match`). */
  matched?: boolean;
}

/**
 * Population to measure a breakdown against: the entry of the region's `population_match` (a list of
 * [total, year, source_id, for_source]) published for this payload's source and year (same reference date as a foreign-only table, user
 * decision 2026-12-07), else the region's own population (populationOf).
 */
export function populationFor(props: Record<string, unknown>, payload?: { source_id?: unknown; year?: unknown } | null): Population | null {
  let raw = props.population_match;
  if (typeof raw === "string") {
    try {
      raw = JSON.parse(raw);
    } catch {
      raw = null;
    }
  }
  if (payload && Array.isArray(raw) && typeof payload.source_id === "string") {
    const base = baseSource(payload.source_id);
    // one entry per foreign-only table and year: [[total, year, source_id, for_source], ...]
    for (const e of (Array.isArray(raw[0]) ? raw : [raw]) as unknown[][]) {
      if (Array.isArray(e) && typeof e[0] === "number" && typeof e[2] === "string" && e[3] === base && e[1] === payload.year) {
        return { value: e[0], year: e[1] as number, sourceId: e[2], matched: true };
      }
    }
  }
  return populationOf(props);
}

export function populationOf(props: Record<string, unknown>): Population | null {
  let raw = props.population;
  if (typeof raw === "string") {
    try {
      raw = JSON.parse(raw);
    } catch {
      return null;
    }
  }
  if (!Array.isArray(raw) || raw.length < 3) return null;
  const [value, year, sourceId, from] = raw;
  if (typeof value !== "number" || typeof year !== "number" || typeof sourceId !== "string") return null;
  return typeof from === "string" ? { value, year, sourceId, from } : { value, year, sourceId };
}

/** "1 Jan 2025, Eurostat" (UI text "popsource.<source_id>" with "{year}"; the bare year otherwise). */
export function populationWhen(pop: Population): string {
  // a same-date population may name another day of the year than the source's usual figure ("_match")
  const when = ((pop.matched ? tMaybe(`popsource.${pop.sourceId}_match`) : undefined) ?? tMaybe(`popsource.${pop.sourceId}`)
    ?? "{year}").replace("{year}", String(pop.year));
  return pop.from ? `${when}; ${tMaybe(`popfrom.${pop.from}`) ?? pop.from}` : when;
}

/** "Population: 7,113,886 (1 Jan 2025, Eurostat)". */
export function populationLine(pop: Population): string {
  return `${t("population.label")}: ${formatCount(pop.value)} (${populationWhen(pop)})`;
}

/** Tooltip: "Population: 7,113,886 (2025)", year only; the date and source are in the detail panel. */
export function populationShort(pop: Population): string {
  return `${t("population.label")}: ${formatCount(pop.value)} (${pop.year})`;
}
