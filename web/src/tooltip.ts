/**
 * Hover tooltip model (pure). Always shows the reference year and the kind of source
 * (census, survey, population register...) in brackets next to the mode, e.g.
 * "Ethnicity: Race and Hispanic origin (ACS 5-year estimates, 2020–2024)" (rule Q11).
 * Source kinds are UI text: keys "sourcekind.<source_id>" in i18n/en.json, with "{year}".
 */
import { t, tMaybe } from "./i18n.ts";
import { classifyRegion } from "./styling.ts";
import { CLASSIFICATION_KEYS, parsePayload, type MapMode } from "./modes.ts";
import { colorFor, homeNationColor, residualFor, REST_CATEGORY } from "./palette.ts";
import { formatShare } from "./panel.ts";
import { populationFor } from "./population.ts";
import { rankedOverPopulation, restLabel, wholePopulationPayload } from "./nonnative.ts";
import { categoryLabel, modeVariable } from "./categories.ts";
import { baseSource } from "./source-alias.ts";
import { TOOLTIP_TOP } from "./timeline.ts";

/** "census 2021", "population register, 1 Jan 2026"... for a source and year. */
export function sourceKind(sourceId: string | null | undefined, year: number | null | undefined): string {
  const y = year == null ? "" : String(year);
  // An older-years source (timeline) may have its own reference date, else the one of its base source.
  const template = (sourceId && (tMaybe(`sourcekind.${sourceId}`) || tMaybe(`sourcekind.${baseSource(sourceId)}`)))
    || t("sourcekind.default");
  return template.replace("{year}", y);
}

export interface TooltipModel {
  region: string;
  /** "<base kind>: <mode> (<source kind with year>)". */
  mode: string;
  /** "Largest group: <category> <share>" or the no-data message. */
  detail: string;
  /** Map colour of the largest group (chip next to `detail`), absent for "no data". */
  color?: string;
  /**
   * Largest groups (user decision 2026-12-07): at most TOOLTIP_TOP, largest first, then "Other" with the rest of the
   * total; empty for "no data". The panel keeps the full breakdown.
   */
  top: TooltipRow[];
  /** Heading of `top` ("The five most common groups"), absent when empty. */
  topTitle?: string;
}

export interface TooltipRow {
  label: string;
  share: string;
  /** Map colour of the group; absent for "Other". */
  color?: string;
}

export function tooltipModel(props: Record<string, unknown>, mode: MapMode): TooltipModel {
  const region = String(props.name_en || props.name || props.region_id || "");
  const payload = parsePayload(props[mode.key]);
  const kind = t(`kind.${mode.kind}` as const);
  // No year for "no data": its source is often just another country's padding (see panelModel).
  // Mode and reference year only (user request 2026-12-07): the variable, the kind of source and the source itself go
  // to the bottom of the detail panel.
  const when = payload && !payload.nodata ? ` · ${payload.year}` : "";
  // Whole population (user decision 2026-11-29): foreign-only tables are ranked over the region's total population,
  // with the people they do not cover as one group (named, never given a figure: see nonnative.ts).
  const population = populationFor(props, payload)?.value;
  const overPopulation = rankedOverPopulation(payload, mode.key, population);
  const ranked = parsePayload(wholePopulationPayload(payload, mode.key, population));
  const style = classifyRegion(ranked, 0.1, residualFor(mode.key));
  let detail = t("legend.nodata");
  let color: string | undefined;
  if (style.kind !== "nodata") {
    const regionId = typeof props.region_id === "string" ? props.region_id : undefined;
    color = style.primary === REST_CATEGORY
      ? homeNationColor(payload?.source_id, regionId) ?? undefined
      : colorFor(mode.key, style.primary, payload?.source_id, regionId);
    if (style.primary === REST_CATEGORY) detail = `${t("tooltip.largest")}: ${restLabel(payload?.source_id)}`;
    else {
      const share = overPopulation ? `${formatShare(style.primaryShare)} ${t("tooltip.ofpopulation")}` : formatShare(style.primaryShare);
      detail = `${t("tooltip.largest")}: ${categoryLabel(payload?.source_id, modeVariable(mode.key), style.primary)} ${share}`;
    }
  }
  const top: TooltipRow[] = [];
  let topTitle: string | undefined;
  if (style.kind !== "nodata" && ranked?.cats) {
    const regionId = typeof props.region_id === "string" ? props.region_id : undefined;
    const isResidual = residualFor(mode.key);
    const rows = ranked.cats.filter(([c]) => !isResidual(c)).sort((a, b) => b[1] - a[1]);
    const shown = rows.slice(0, TOOLTIP_TOP);
    const total = ranked.cats.reduce((sum, r) => sum + r[1], 0);
    for (const [c, share] of shown) {
      const rest = c === REST_CATEGORY;
      const chip = rest ? homeNationColor(payload?.source_id, regionId) ?? undefined : colorFor(mode.key, c, payload?.source_id, regionId);
      top.push({
        label: rest ? restLabel(payload?.source_id) : categoryLabel(payload?.source_id, modeVariable(mode.key), c),
        share: formatShare(share),
        ...(chip ? { color: chip } : {}),
      });
    }
    const other = total - shown.reduce((sum, r) => sum + r[1], 0);
    if (other > 0.0005) top.push({ label: t("tooltip.other"), share: formatShare(other) });
    topTitle = (rows.length > TOOLTIP_TOP ? t("tooltip.topn") : t("tooltip.groups")).replace("{n}", String(TOOLTIP_TOP))
      + (overPopulation ? ` (${t("tooltip.ofpopulation")})` : "");
  }
  // Classification modes (form of government): one class per region, shown without a share or a heading.
  if (CLASSIFICATION_KEYS.has(mode.key)) {
    for (const row of top) row.share = "";
    topTitle = undefined;
  }
  return { region, mode: `${kind}${when}`, detail, ...(color ? { color } : {}), top, ...(topTitle ? { topTitle } : {}) };
}
