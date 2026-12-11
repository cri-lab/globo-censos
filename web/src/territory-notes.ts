/**
 * Territory notes (user decision 2026-12-10, pure module): a figure drawn on today's region although only a few
 * municipalities then belonged elsewhere says so in the detail panel. Written per country in
 * config/territory_notes/*.yaml, collected by pipeline/build_territory_notes.py.
 */
import notes from "./generated/territory_notes.json" with { type: "json" };

export interface TerritoryNote {
  source: string;
  regions: string[];
  from: number;
  to: number;
  change: string;
}

const NOTES = notes as TerritoryNote[];

/** What differed in the territory of a region's figures, or undefined when it matches today's region. */
export function territoryChange(
  sourceId: string | null | undefined,
  regionId: string,
  year: number | null | undefined,
  list: TerritoryNote[] = NOTES,
): string | undefined {
  if (!sourceId || year == null) return undefined;
  return list.find((n) => n.source === sourceId && n.regions.includes(regionId) && year >= n.from && year <= n.to)
    ?.change;
}
