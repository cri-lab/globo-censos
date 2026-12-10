/**
 * Strategy-map styling rules (pure functions, no MapLibre / DOM dependency).
 *
 * Each region is painted with the colour of its majority category. When everyone outside that category
 * (all other published, non-residual categories together) reaches the activation threshold (10 % by default,
 * same for all layers, decision Q4), the region is also hatched in the colour of the runner-up category, and the
 * hatch intensity grows progressively with that combined share (not a binary hatch). User decision 2026-11-30:
 * a region where 67 % are native and the rest spread over many origins (Amsterdam) must be hatched, in the colour
 * of its largest other group (Suriname), even when that group alone is under 10 %.
 *
 * The data comes from build_tiles.py: the mode property is JSON
 * {"year","source_id","cats":[[category, share, value],...]} sorted by descending
 * share, or {"nodata": true}.
 */

export const DEFAULT_THRESHOLD = 0.1;
/** Share outside the majority category at which the hatch reaches maximum intensity. */
export const FULL_INTENSITY_SHARE = 0.5;
/** Number of discrete hatch densities (one pattern image per level). */
export const HATCH_LEVELS = 4;

export type CategoryRow = [category: string, share: number, value: number];

export interface ModePayload {
  year: number;
  source_id: string;
  nodata?: boolean;
  cats?: CategoryRow[];
}

export interface Hatch {
  /** Runner-up category (original census name): the colour of the hatch. */
  category: string;
  /** Share of the runner-up category. */
  share: number;
  /** Share of everyone outside the majority category (non-residual categories), which triggers and scales the hatch. */
  minority: number;
  /** 0..1, grows linearly from 0 at the threshold to 1 at FULL_INTENSITY_SHARE. */
  intensity: number;
  /** Discrete density 1..HATCH_LEVELS, derived from intensity. */
  level: number;
  /** Hatch line opacity, HATCH_MIN_OPACITY..1. */
  opacity: number;
}

/**
 * Opacity of the faintest hatch (0.3 -> 0.65 -> 0.85 on 2026-11-30: semi-transparent stripes looked washed out and
 * blurred; the intensity now shows mostly as stripe width, HATCH_LEVELS).
 */
export const HATCH_MIN_OPACITY = 1; // 0.85 -> 1 (2026-11-30, "más contundentes"): intensity shows in stripe width
export function hatchOpacity(intensity: number): number {
  return HATCH_MIN_OPACITY + (1 - HATCH_MIN_OPACITY) * intensity;
}

/**
 * Election mode (user request 2026-12-10: the party map was "very strong, almost hypnotic"). Votes are fragmented,
 * so almost every region has over half its votes outside the winner and the census rule hatched it at full
 * strength everywhere. Here the stripes show how close the race is instead: the runner-up's votes as a share of the
 * winner's. No stripes under `from`; then 1..`maxLevel`, thicker as the race tightens, at `opacity`.
 */
export const ELECTION_HATCH = { from: 0.5, maxLevel: 3, opacity: 0.55 };

/** Density 1..maxLevel and opacity of an election hatch, or null for no hatch. */
export function electionHatch(runnerUpShare: number, winnerShare: number): { level: number; opacity: number } | null {
  const ratio = winnerShare > 0 ? runnerUpShare / winnerShare : 0;
  if (ratio < ELECTION_HATCH.from) return null;
  const t = (ratio - ELECTION_HATCH.from) / (1 - ELECTION_HATCH.from);
  const level = Math.min(ELECTION_HATCH.maxLevel, 1 + Math.floor(t * ELECTION_HATCH.maxLevel));
  return { level, opacity: ELECTION_HATCH.opacity };
}

export type RegionStyle =
  | { kind: "nodata" }
  | { kind: "fill"; primary: string; primaryShare: number; hatch: Hatch | null };

/** Residual / placeholder categories never paint or hatch a region. */
export function isResidualDefault(category: string): boolean {
  // "Not published (...)": residual of suppressed cells (QUESTIONS.md Q16 = B); panel only, never paints.
  return category === "no data" || category.startsWith("Not published (");
}

export function hatchIntensity(share: number, threshold = DEFAULT_THRESHOLD): number {
  if (share < threshold) return 0;
  const span = Math.max(FULL_INTENSITY_SHARE - threshold, 1e-9);
  return Math.min(1, Math.max(0, (share - threshold) / span));
}

export function classifyRegion(
  payload: ModePayload | null | undefined,
  threshold = DEFAULT_THRESHOLD,
  isResidual: (category: string) => boolean = isResidualDefault,
): RegionStyle {
  // `cats` may be decoded on each read (devdata.ts EncodedPayload): read it once.
  const all = payload && !payload.nodata ? payload.cats : undefined;
  if (!all || all.length === 0) {
    return { kind: "nodata" };
  }
  const cats = all.filter(([c]) => !isResidual(c));
  if (cats.length === 0) return { kind: "nodata" };
  const [primary, primaryShare] = cats[0];
  let hatch: Hatch | null = null;
  if (cats.length > 1) {
    const [category, share] = cats[1];
    let minority = 0;
    for (let i = 1; i < cats.length; i++) minority += cats[i][1];
    // Shares are rounded in the data: a hair under the threshold still counts (0.0999999 for 10 %).
    if (minority >= threshold - 1e-9) {
      const intensity = hatchIntensity(minority, threshold);
      hatch = {
        category,
        share,
        minority,
        intensity,
        level: Math.min(HATCH_LEVELS, 1 + Math.floor(intensity * HATCH_LEVELS)),
        opacity: hatchOpacity(intensity),
      };
    }
  }
  return { kind: "fill", primary, primaryShare, hatch };
}

/**
 * Fallback colour for categories missing from config/palette.yaml (stable hash -> hue), as #rrggbb because the
 * hatch canvas (hatch.ts) only parses hex colours.
 */
export function provisionalColor(category: string): string {
  let h = 0;
  for (let i = 0; i < category.length; i++) h = (h * 31 + category.charCodeAt(i)) >>> 0;
  return hslToHex(h % 360, 0.45, 0.55);
}

function hslToHex(hue: number, s: number, l: number): string {
  const a = s * Math.min(l, 1 - l);
  const f = (n: number) => {
    const k = (n + hue / 30) % 12;
    const c = l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1));
    return Math.round(c * 255).toString(16).padStart(2, "0");
  };
  return `#${f(0)}${f(8)}${f(4)}`;
}
