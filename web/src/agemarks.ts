/**
 * Data-age marks on the map (user request 2026-12-10: countries with old data visible without hovering). Pure module.
 *
 * Every country whose figures drawn in the current map mode are at least `min_years` old (timeline.json
 * `age_marks`) gets an outline in its age colour (the same yellow, orange and red as the tooltip heading, timeline.ts
 * AGE_LEVELS) and a badge with the year inside it. The fills and stripes are untouched (no fading, user decision
 * 2026-12-07). Ages follow the timeline year as the name colours do (reference = timeline year, else this year).
 *
 * Countries are the units of web/public/dev/age_units.json (pipeline/build_age_units.py), keyed as `unitKey` keys
 * the drawn regions, whatever the level: a NUTS 3 region of Germany, a U.S. county or a UK local authority count
 * towards Germany, the United States and England.
 */
import config from "./timeline.json" with { type: "json" };
import { AGE_LEVELS, ageLevel, type AgeLevel } from "./timeline.ts";

export interface AgeMarksConfig {
  /** Smallest data age (years) that is marked. */
  min_years: number;
  /** The badges fade out between these zooms (finer levels have their own years in the tooltip). */
  badge_fade_zoom: [number, number];
  outline_width: [number, number][];
  badge_border_color: string;
  badge_text_color: string;
}
export const AGE_MARKS: AgeMarksConfig = config.age_marks as AgeMarksConfig;

/** One country of age_units.json. */
export interface AgeUnit {
  key: string;
  /** [file stem, feature index] of the outlined country-level features. */
  members: [string, number][];
  /** [lon, lat] of the badge. */
  point: [number, number];
}
export interface AgeUnitsFile {
  v: number;
  units: AgeUnit[];
}

/**
 * Country unit of a drawn region: the whole area for the United States and Canada, the nation for the United Kingdom
 * (first letter of the ONS code; ITL 1 codes TLL, TLM, TLN are Wales, Scotland, Northern Ireland, the others
 * England), the country code elsewhere.
 */
export function unitKey(area: string, props: Record<string, unknown>): string | null {
  if (area === "us" || area === "canada") return area;
  const rid = typeof props.region_id === "string" ? props.region_id : "";
  if (area === "uk") {
    if (!rid) return null;
    if (rid.startsWith("TL")) return `uk:${({ TLL: "W", TLM: "S", TLN: "N" } as Record<string, string>)[rid.slice(0, 3)] ?? "E"}`;
    return `uk:${rid[0]}`;
  }
  if (typeof props.country === "string" && props.country) return props.country;
  return rid ? rid.slice(0, 2) : null;
}

export interface AgeMark {
  /** Badge text: the year, or the span when the drawn regions of the country differ ("2021–2022"). */
  text: string;
  /** Age level of the oldest drawn figures. */
  level: AgeLevel;
}

/**
 * Mark of every country whose oldest drawn figures reach `minYears` of age at the reference year `ref`.
 * `years` = unit key -> reference years of its drawn regions (repeats allowed).
 */
export function ageMarks(years: Map<string, Iterable<number>>, ref: number, minYears = AGE_MARKS.min_years,
  levels: AgeLevel[] = AGE_LEVELS): Map<string, AgeMark> {
  const out = new Map<string, AgeMark>();
  for (const [key, ys] of years) {
    let min = Infinity;
    let max = -Infinity;
    for (const y of ys) {
      if (y < min) min = y;
      if (y > max) max = y;
    }
    if (!Number.isFinite(min)) continue;
    const level = ageLevel(min, ref, levels);
    if (!level || level.years < minYears || ref - min < minYears) continue;
    out.set(key, { text: min === max ? String(min) : `${min}–${max}`, level });
  }
  return out;
}
