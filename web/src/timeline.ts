/**
 * Timeline (QUESTIONS.md Q84, pure module).
 *
 * The slider picks a year Y: every country draws, in each mode, its newest official figures with a reference year up
 * to Y ("valid as of Y"; unified.ts resolveKeys). Countries publish in different years, so each keeps its own year;
 * the age of the figures (Y, or the current year in today's view, minus their year) colours the place name in the
 * tooltip and the panel title (`age_levels`, user decision 2026-12-07). Nothing is ever interpolated or carried forward
 * under another year.
 */
import config from "./timeline.json" with { type: "json" };

export const STALE_YEARS: number = config.stale_years;

/** True when figures of `year` count as data at the timeline year `asOf` (null = today's view: always). */
export function validAt(year: number | null | undefined, asOf: number | null): boolean {
  return asOf === null || (typeof year === "number" && year <= asOf);
}

export interface AgeLevel {
  years: number;
  color: string;
  /** i18n key of the sentence the panel shows for this level. */
  label: string;
}
/** Age levels, oldest first (timeline.json `age_levels`). */
export const AGE_LEVELS: AgeLevel[] = [...config.age_levels].sort((a, b) => b.years - a.years);
/** Categories listed in the hover tooltip before "Other" (timeline.json `tooltip_top`). */
export const TOOLTIP_TOP: number = config.tooltip_top;

/** Age level of figures of `year` seen from the reference year `ref` (the first level the age reaches), or null. */
export function ageLevel(year: number | null | undefined, ref: number, levels: AgeLevel[] = AGE_LEVELS): AgeLevel | null {
  if (typeof year !== "number") return null;
  const age = ref - year;
  return levels.find((l) => age >= l.years) ?? null;
}

export interface CoverageYear {
  year: number;
  /** Countries with figures valid at this year. */
  covered: number;
  /** Of those, the ones whose newest valid figures are at most STALE_YEARS old. */
  recent: number;
}

/**
 * Coverage strip above the slider: for each year of [min, max], how many countries have figures valid then, and how
 * many of those are recent. `groups` = the reference years each country has in the current mode (any order).
 */
export function coverageByYear(groups: Iterable<number>[], min: number, max: number, staleYears = STALE_YEARS): CoverageYear[] {
  const sorted = [...groups].map((g) => [...new Set(g)].sort((a, b) => a - b)).filter((g) => g.length > 0);
  const out: CoverageYear[] = [];
  for (let year = min; year <= max; year++) {
    let covered = 0;
    let recent = 0;
    for (const g of sorted) {
      let newest: number | null = null;
      for (const y of g) if (y <= year) newest = y;
      if (newest === null) continue;
      covered++;
      if (year - newest <= staleYears) recent++;
    }
    out.push({ year, covered, recent });
  }
  return out;
}

export const START_YEAR: number = config.start_year;

/**
 * Slider bounds from every reference year in the current mode, or null when there are none. The slider starts at
 * `start` (user decision 2026-12-03) whenever the mode reaches it: figures older than that (the last census or register
 * before it) are what a country shows at the first position, with their own year; a mode whose first figures are
 * later still starts there, empty, so every mode has the same first year.
 */
export function sliderRange(years: Iterable<number>, start: number = START_YEAR): { min: number; max: number } | null {
  let min = Infinity;
  let max = -Infinity;
  for (const y of years) {
    if (y < min) min = y;
    if (y > max) max = y;
  }
  if (!Number.isFinite(min)) return null;
  return { min: max >= start ? start : min, max };
}

/** Distinct reference years a region has in a mode, newest first, from its payloads per key. */
export function regionYears(payloads: ({ year?: unknown; nodata?: unknown } | null | undefined)[]): number[] {
  const set = new Set<number>();
  for (const p of payloads) if (p && !p.nodata && typeof p.year === "number") set.add(p.year);
  return [...set].sort((a, b) => b - a);
}

/**
 * Figures of one region and variable drawn at the timeline year: the newest of the current payload and its older
 * years (`history`) with a reference year up to `asOf`; the current payload when none is (drawn as "no data yet"
 * by the caller) or when the timeline is at today (null).
 */
export function payloadAsOf<P extends { year?: unknown; nodata?: unknown }>(current: P | null, history: P[] | undefined,
  asOf: number | null): P | null {
  if (asOf === null || !history?.length) return current;
  let best: P | null = null;
  let bestYear = -Infinity;
  for (const p of [current, ...history]) {
    if (!p || p.nodata || typeof p.year !== "number" || p.year > asOf) continue;
    if (p.year > bestYear) {
      best = p;
      bestYear = p.year;
    }
  }
  return best ?? current;
}

