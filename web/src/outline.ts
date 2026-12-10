/**
 * Region and country outlines (design decision, easy to change: PROGRESS.md R7).
 *
 * At continent zoom the many small regions (NUTS 3, U.S. counties, municipalities) would be drawn as a
 * dark mesh that hides the fill colours, so outlines start thin and faint and reach full strength
 * only when zoomed in. Country borders of the world background stay a little stronger.
 */
import type { ExpressionSpecification } from "maplibre-gl";

export const OUTLINE_COLOR = "#0a1a2a";
/** Outline of the region whose panel is open (feature-state `sel`) and of the region under the pointer (`hover`). */
export const SELECTED_OUTLINE = { color: "#ffffff", width: 2.2, opacity: 1 };
export const HOVER_OUTLINE = { color: "#dfe9f7", width: 1.3, opacity: 0.85 };

/** [zoom, width px, opacity] stops for region outlines. */
export const REGION_OUTLINE_STOPS: [number, number, number][] = [
  [2, 0.1, 0.35],
  [4, 0.3, 0.6],
  [7, 0.6, 0.9],
];

/**
 * Zoom from which a level's outline layer is drawn (default 0). Below it a municipality is a few pixels and its
 * 0.3 px borders only darken the fills (the colours already separate the regions), but its ~86 000 polygons made the
 * outline layer the largest GPU cost per frame (vertex processing, measured on an integrated GPU, 2026-11-28).
 * The selected / hovered outline of these levels shows from this zoom on; the tooltip and panel work at any zoom.
 */
export const OUTLINE_MINZOOM: Record<string, number> = { LAU: 5 }; // 6 until 2026-12-03 (review: municipal borders appeared too late)

/**
 * Country borders above every level and mode (user request 2026-11-29: "I must still see the border between France and
 * Spain and Andorra clearly" in the municipalities level): a light line, a little wider than the region outlines.
 * The dark casing on both sides is off (user review 2026-12-10: "remove the black lines in the white borders"); its
 * layer stays with zero width, so turning it back on is a change of these values only. [zoom, width px] stops.
 */
export const COUNTRY_BORDER = {
  casing: { color: "#0b1118", opacity: 0, stops: [[2, 0], [8, 0]] as [number, number][] },
  core: { color: "#f6f0e1", opacity: 0.9, stops: [[2, 0.9], [5, 1.4], [8, 2.1]] as [number, number][] },
};

function widthStops(stops: [number, number][]): ExpressionSpecification {
  return ["interpolate", ["linear"], ["zoom"], ...stops.flat()] as unknown as ExpressionSpecification;
}

export function countryBorderPaint(part: "casing" | "core"): Record<string, unknown> {
  const p = COUNTRY_BORDER[part];
  return { "line-color": p.color, "line-opacity": p.opacity, "line-width": widthStops(p.stops) };
}

/** [zoom, width px] stops for the world background's country borders. */
export const WORLD_OUTLINE_STOPS: [number, number][] = [
  [2, 0.4],
  [6, 0.8],
];

function interpolate(stops: [number, number][]): ExpressionSpecification {
  return ["interpolate", ["linear"], ["zoom"], ...stops.flat()] as ExpressionSpecification;
}

/**
 * Region outline paint. `stateGated` (tiled levels, R6): the opacity is multiplied by the feature-state `v` (1 = drawn
 * in the current mode; undrawn features stay in the tiles), and the feature-states `sel` / `hover` draw the selected
 * and hovered region with a light outline, and `same` the regions sharing the hovered one's majority group (feature-state:
 * no re-tiling when they change).
 */
export function regionOutlinePaint(stateGated = false): {
  "line-color": string | ExpressionSpecification;
  "line-width": ExpressionSpecification;
  "line-opacity": ExpressionSpecification;
} {
  if (!stateGated) {
    return {
      "line-color": OUTLINE_COLOR,
      "line-width": interpolate(REGION_OUTLINE_STOPS.map(([z, w]) => [z, w])),
      "line-opacity": interpolate(REGION_OUTLINE_STOPS.map(([z, , o]) => [z, o])),
    };
  }
  const sel = ["boolean", ["feature-state", "sel"], false];
  const hover = ["boolean", ["feature-state", "hover"], false];
  const drawnFlag = ["number", ["coalesce", ["feature-state", "v"], 0]];
  const pick = (s: unknown, h: unknown, base: unknown): unknown => ["case", sel, s, hover, h, base];
  return {
    "line-color": pick(SELECTED_OUTLINE.color, HOVER_OUTLINE.color, OUTLINE_COLOR) as ExpressionSpecification,
    // Undrawn features get width 0, not only opacity 0: a zero-width line has no area, so the GPU rasterizes nothing
    // for it. In "Newest data" up to four of five overlapping levels are undrawn at any place, and their invisible
    // outlines were half of the GPU time per frame on an integrated GPU (2026-11-28).
    "line-width": ["interpolate", ["linear"], ["zoom"],
      ...REGION_OUTLINE_STOPS.flatMap(([z, w]) => [z, pick(SELECTED_OUTLINE.width, HOVER_OUTLINE.width, ["*", drawnFlag, w])])] as ExpressionSpecification,
    "line-opacity": ["interpolate", ["linear"], ["zoom"],
      ...REGION_OUTLINE_STOPS.flatMap(([z, , o]) => [z, ["*", drawnFlag, pick(SELECTED_OUTLINE.opacity, HOVER_OUTLINE.opacity, o)]])] as ExpressionSpecification,
  };
}

export function worldOutlinePaint(): { "line-color": string; "line-width": ExpressionSpecification } {
  return { "line-color": OUTLINE_COLOR, "line-width": interpolate(WORLD_OUTLINE_STOPS) };
}
