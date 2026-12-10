/**
 * Click panel model (pure): the COMPLETE breakdown exactly as the census publishes it,
 * plus year and source. Nothing is grouped or truncated here (rule 3).
 */
import { parsePayload } from "./modes.ts";
import { formatCount } from "./population.ts";

export interface PanelRow {
  category: string;
  /** Percentage string, e.g. "12.3 %". */
  share: string;
  /** Raw share (0-1), for the bar drawn behind the percentage (R7). */
  fraction: number;
  value: string;
  /** Share among the people the source counts, as published, when `share` is of the total population. */
  groupShare?: string;
  /** The people a foreign-only table does not cover, named first (see nonnative.ts and restRow). */
  rest?: boolean;
  /** The `rest` row has a figure: official population minus the people counted (same reference year). */
  derived?: boolean;
  /** The category as published (for its map colour); absent on the `rest` row. */
  raw?: string;
}

export interface PanelModel {
  year: number | null;
  sourceId: string | null;
  noData: boolean;
  rows: PanelRow[];
  /** True when `share` is relative to the region's total population (foreign-only sources, see sharesOfPopulation). */
  ofPopulation: boolean;
}

export function formatShare(share: number): string {
  // A real but tiny group reads "<0.1 %", not "0.0 %" (which looks like nobody).
  if (share > 0 && share < 0.0005) return "<0.1 %";
  return `${(share * 100).toFixed(1)} %`;
}

/**
 * `label` turns a published category into its display name (English, see categories.ts);
 * the order and the values are never changed.
 */
export function panelModel(
  raw: unknown,
  label: (sourceId: string, category: string) => string = (_s, c) => c,
  population: number | null = null,
  restName: string | null = null,
  restFigure = false,
  homeCategory?: string,
): PanelModel {
  const p = parsePayload(raw);
  if (!p || p.nodata || !p.cats) {
    // Every source pads the whole continent with "no data" rows, so the source of a no-data payload is
    // often another country's census: never show its year, source or notes.
    return { year: null, sourceId: null, noData: true, rows: [], ofPopulation: false };
  }
  const rest = population !== null && restName ? restRow(p.cats, population, restName, restFigure) : null;
  // Continental view (user decision 2026-12-07): the uncovered people with a figure join their own continent's row.
  const restValue = rest?.derived ? population! * rest.fraction : 0;
  const intoHome = !!homeCategory && restValue > 0 && p.cats.some(([c]) => c === homeCategory);
  return {
    year: p.year,
    sourceId: p.source_id,
    noData: false,
    ofPopulation: population !== null,
    rows: [
      ...(rest && !intoHome ? [rest] : []),
      // Categories with nobody in this region (e.g. a U.S. county with 0 Estonians) are left out (user request
      // 2026-11-30); a survey share without a count is left out only when the share itself is 0.
      ...p.cats.filter(([, share, value]) => (Number.isFinite(value) ? value !== 0 : share !== 0)).map(([category, share, value0]) => {
      const home = intoHome && category === homeCategory;
      const value = home ? value0 + restValue : value0;
      const of = population !== null ? value / population : share;
      return {
        category: label(p.source_id, category),
        raw: category,
        share: formatShare(of),
        fraction: of,
        // Survey sources (APS) publish some shares without a count: null travels as is.
        value: Number.isFinite(value) ? formatCount(Math.round(value)) : "—",
        ...(population !== null ? { groupShare: home ? "—" : formatShare(share) } : {}),
        ...(home ? { derived: true } : {}),
      };
    }).sort((a, b) => (intoHome ? b.fraction - a.fraction : 0)),
    ],
  };
}

/**
 * The people a foreign-only table does not cover. With `figure` (the official population has the same reference year
 * as the table: user decision 2026-12-07) they are the population minus the people counted, a difference of two
 * official figures of the same date; otherwise, or when that difference is not positive, no figure ("—").
 */
function restRow(cats: [string, number, number][], population: number, name: string, figure: boolean): PanelRow {
  const counted = cats.reduce((sum, [, , v]) => sum + (Number.isFinite(v) ? v : NaN), 0);
  const rest = population - counted;
  if (!figure || !Number.isFinite(rest) || rest <= 0) {
    return { category: name, share: "—", fraction: 0, value: "—", groupShare: "—", rest: true };
  }
  const of = rest / population;
  return { category: name, share: formatShare(of), fraction: of, value: formatCount(Math.round(rest)), groupShare: "—", rest: true, derived: true };
}

/**
 * Denominator for the shares of a breakdown: the region's total population (official population statistic,
 * build_dev_geojson.py `population`) when the source only counts part of the people (foreign residents,
 * immigrants: natives.yaml `foreign_only`; user request 2026-11-26), otherwise null (shares as published).
 */
export function sharesOfPopulation(foreignOnly: boolean, population: number | null | undefined): number | null {
  return foreignOnly && typeof population === "number" && population > 0 ? population : null;
}

/** One segment of the composition bar at the top of the region panel. */
export interface CompositionSegment {
  /** Index of the row in `PanelModel.rows` (its label, colour and figures). */
  row: number;
  fraction: number;
}

/**
 * Composition bar (UI review 2026-12-10): the rows of the breakdown as one stacked bar, largest first, so the reason
 * for the region's map colours is seen at a glance. Rows below `minShare` are not drawn as segments of their own:
 * together they are the bar's unlabelled `small` tail (a drawing detail, not a grouping: the table below still lists
 * every category). Whatever no row covers (a foreign-only table whose remainder has no figure) stays empty track.
 */
export function compositionSegments(rows: PanelRow[], minShare = 0.01): { segments: CompositionSegment[]; small: number } {
  const segments: CompositionSegment[] = [];
  let small = 0;
  rows.forEach((r, row) => {
    const f = Math.max(0, r.fraction);
    if (!Number.isFinite(f) || f === 0) return;
    if (f >= minShare) segments.push({ row, fraction: f });
    else small += f;
  });
  segments.sort((a, b) => b.fraction - a.fraction);
  // Shares that add up to slightly more than 1 (rounding in the source) never push the bar past its end.
  const total = segments.reduce((s, x) => s + x.fraction, 0) + small;
  if (total > 1) {
    for (const s of segments) s.fraction /= total;
    small /= total;
  }
  return { segments, small };
}

/**
 * Year track of the region panel: where each year with figures sits (0-1) on an axis from `start` (the timeline's first
 * year, or an older census) to `end` (the current year, or a newer figure).
 */
export function yearTrack(years: number[], start: number, end: number): { min: number; max: number; at: (y: number) => number } {
  const min = Math.min(start, ...years);
  const max = Math.max(end, ...years);
  const span = max - min || 1;
  return { min, max, at: (y) => (y - min) / span };
}
