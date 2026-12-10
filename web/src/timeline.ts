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

/**
 * Oldest reference year shown in today's view (CLAUDE.md: censuses from 2001; Q125): older figures (a 1991 or 2000
 * census kept for the start of the timeline) are drawn only while the timeline is at an earlier year.
 */
export const FIRST_CURRENT_YEAR = 2001;

/** True unless figures of `year` are older than FIRST_CURRENT_YEAR in today's view (`asOf` null). */
export function currentAllowed(year: number | null | undefined, asOf: number | null, first = FIRST_CURRENT_YEAR): boolean {
  return asOf !== null || typeof year !== "number" || year >= first;
}

/** True when figures of `year` count as data at the timeline year `asOf` (null = today's view: always). */
export function validAt(year: number | null | undefined, asOf: number | null): boolean {
  return asOf === null || (typeof year === "number" && year <= asOf);
}

/**
 * Start-of-timeline fallback (user decision 2026-12-08): at a timeline year up to this one, a region and variable with
 * no figures dated up to that year shows instead its earliest figures dated up to this year (the 2001/2002 round of
 * censuses), with their real year. Never used in today's view, nor when there are figures up to the timeline year.
 */
export const LATER_CENSUS_CUTOFF = 2002;

/** True when figures of `year` are the nearest later census allowed at the timeline year `asOf` (see LATER_CENSUS_CUTOFF). */
export function laterCensusAt(year: number | null | undefined, asOf: number | null, cutoff = LATER_CENSUS_CUTOFF): boolean {
  return asOf !== null && asOf <= cutoff && typeof year === "number" && year > asOf && year <= cutoff;
}

/**
 * True when figures of `year`, picked by payloadAsOf, are drawn at the timeline year `asOf`: valid then, or the
 * nearest later census of the start-of-timeline fallback (payloadAsOf returns one only when nothing is valid).
 */
export function drawableAt(year: number | null | undefined, asOf: number | null, cutoff = LATER_CENSUS_CUTOFF): boolean {
  return validAt(year, asOf) || laterCensusAt(year, asOf, cutoff);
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

/**
 * Age level of figures of `year` seen from the reference year `ref` (the first level the age reaches), or null. Figures
 * newer than `ref` (a 2001 census shown at the timeline year 2000) count as age 0.
 */
export function ageLevel(year: number | null | undefined, ref: number, levels: AgeLevel[] = AGE_LEVELS): AgeLevel | null {
  if (typeof year !== "number") return null;
  const age = Math.max(0, ref - year);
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
export function coverageByYear(groups: Iterable<number>[], min: number, max: number, staleYears = STALE_YEARS,
  cutoff = LATER_CENSUS_CUTOFF): CoverageYear[] {
  const sorted = [...groups].map((g) => [...new Set(g)].sort((a, b) => a - b)).filter((g) => g.length > 0);
  const out: CoverageYear[] = [];
  for (let year = min; year <= max; year++) {
    let covered = 0;
    let recent = 0;
    for (const g of sorted) {
      let newest: number | null = null;
      for (const y of g) if (y <= year) newest = y;
      // Start-of-timeline fallback: the earliest figures dated up to `cutoff` (sorted ascending, so the first).
      if (newest === null) newest = g.find((y) => laterCensusAt(y, year, cutoff)) ?? null;
      if (newest === null) continue;
      covered++;
      if (Math.abs(year - newest) <= staleYears) recent++;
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
 * years (`history`) with a reference year up to `asOf`; when none is and `asOf` is at most `cutoff`, the earliest of
 * them dated up to `cutoff` (start-of-timeline fallback, see LATER_CENSUS_CUTOFF); else the current payload (drawn as
 * "no data yet" by the caller). The current payload when the timeline is at today (null).
 */
export function payloadAsOf<P extends { year?: unknown; nodata?: unknown }>(current: P | null, history: P[] | undefined,
  asOf: number | null, cutoff = LATER_CENSUS_CUTOFF): P | null {
  if (asOf === null) return current;
  let best: P | null = null;
  let bestYear = -Infinity;
  let later: P | null = null;
  let laterYear = Infinity;
  for (const p of [current, ...(history ?? [])]) {
    if (!p || p.nodata || typeof p.year !== "number") continue;
    if (p.year <= asOf) {
      if (p.year > bestYear) {
        best = p;
        bestYear = p.year;
      }
    } else if (laterCensusAt(p.year, asOf, cutoff) && p.year < laterYear) {
      later = p;
      laterYear = p.year;
    }
  }
  return best ?? later ?? current;
}


/** One stretch of consecutive years with the same class (classification modes, e.g. the form of government). */
export interface ClassPeriod {
  from: number;
  to: number;
  category: string;
}

/**
 * Classification modes (CLASSIFICATION_KEYS) have one class per year: the panel lists the periods of each class
 * instead of every year (user report 2026-12-10: "2000, 2001, ... 2024" for an unchanged regime said nothing).
 * A gap in the years or a change of class starts a new period; periods newest first.
 */
export function classPeriods(payloads: ({ year?: unknown; nodata?: unknown; cats?: [string, ...unknown[]][] } | null | undefined)[]): ClassPeriod[] {
  const byYear = new Map<number, string>();
  for (const p of payloads) {
    if (!p || p.nodata || typeof p.year !== "number" || !p.cats?.length) continue;
    if (!byYear.has(p.year)) byYear.set(p.year, p.cats[0][0]);
  }
  const out: ClassPeriod[] = [];
  for (const y of [...byYear.keys()].sort((a, b) => a - b)) {
    const cat = byYear.get(y)!;
    const last = out[out.length - 1];
    if (last && last.category === cat && last.to === y - 1) last.to = y;
    else out.push({ from: y, to: y, category: cat });
  }
  return out.reverse();
}
