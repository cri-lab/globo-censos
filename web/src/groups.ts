/**
 * Group search (user request 2026-11-30: "look up ethnicities and country of birth"): every category any census
 * publishes, by its universal English name (user request 2026-12-10: "born in Mexico", "Mexico" and "Mexican"
 * citizenship are ONE group, found once and shown in every country), with the map modes that have it. Picking one
 * paints each region by that group's share (main.ts focus). The index is built by pipeline/build_category_groups.py
 * (generated/category_groups.json, loaded on the first search). Pure module apart from that lazy load.
 */
import { fold, score } from "./search.ts";

export interface GroupEntry {
  /** Universal display name, the same in every source (categories.ts categoryLabel). */
  label: string;
  kind: string;
  /** Census variables of this mode kind that publish the group. */
  variables: Set<string>;
  folded: string;
  /** Other published names and spellings of the group ("Mexican", "Born in Mexico"), folded: found by the search. */
  aliases: string[];
  /** Sources that publish the group, per variable. */
  sources: Map<string, Set<string>>;
}

/** generated/category_groups.json: per kind [name, other names, {variable: [source index]}], and the source ids. */
export interface GroupIndexFile {
  groups: Record<string, [string, string[], Record<string, number[]>][]>;
  sources: string[];
}

export function buildGroups(index: GroupIndexFile): GroupEntry[] {
  const out: GroupEntry[] = [];
  for (const [kind, rows] of Object.entries(index.groups)) {
    for (const [label, other, where] of rows) {
      const sources = new Map(Object.entries(where).map(([v, ix]) => [v, new Set(ix.map((i) => index.sources[i]))]));
      out.push({ label, kind, variables: new Set(sources.keys()), folded: fold(label), aliases: other.map(fold), sources });
    }
  }
  return out;
}

let loading: Promise<GroupEntry[]> | null = null;
let loaded: GroupEntry[] | null = null;
/** The group index, fetched once (null until it has arrived). */
export function groupIndex(): GroupEntry[] | null {
  return loaded;
}
export function loadGroupIndex(): Promise<GroupEntry[]> {
  loading ??= import("./generated/category_groups.json").then((m) => (loaded = buildGroups(m.default as unknown as GroupIndexFile)));
  return loading;
}

/** Whether a source publishes a group in a variable (a source that does not leaves its regions unpainted, not 0 %). */
export function groupPublishedBy(g: GroupEntry, sourceId: string, variable: string): boolean {
  return g.sources.get(variable)?.has(sourceId) ?? false;
}

/**
 * Best group matches of `query` (same ranking as the place search, on the name and on its other names: "Mexican"
 * finds Mexico in the nationality mode), at most `limit`.
 */
export function searchGroups(groups: GroupEntry[], query: string, limit = 4, kindOrder: string[] = []): GroupEntry[] {
  const q = fold(query.split(",")[0]);
  if (q.length < 2) return [];
  const rank = (k: string): number => (kindOrder.includes(k) ? kindOrder.indexOf(k) : kindOrder.length);
  const best = (g: GroupEntry): number => {
    let s = score(g.folded, q);
    for (const a of g.aliases) {
      const t = score(a, q);
      // a match on another name ranks just after the same match on the group's own name
      if (t >= 0 && (s < 0 || t + 0.5 < s)) s = t + 0.5;
    }
    return s;
  };
  return groups
    .map((g) => [best(g), g] as const)
    .filter(([s]) => s >= 0)
    .sort((a, b) => a[0] - b[0] || a[1].label.length - b[1].label.length || rank(a[1].kind) - rank(b[1].kind))
    .slice(0, limit)
    .map(([, g]) => g);
}

/**
 * Share of a group in one breakdown: the sum over the categories shown with that name (null = the source does not
 * publish the group at all, so its absence says nothing; never painted as 0 %).
 */
export function groupShare(
  cats: [string, number, number | null][],
  nameOf: (category: string) => string,
  group: string,
  listed: boolean,
): { share: number; category: string | null } | null {
  let share = 0;
  let category: string | null = null;
  for (const [c, s] of cats) {
    if (nameOf(c) !== group) continue;
    share += s;
    category ??= c;
  }
  if (category === null && !listed) return null;
  return { share, category };
}

/** Colour of a region in a group view: from a dark neutral (0 %) to the group's colour (the largest share drawn). */
export const FOCUS_ZERO = "#2b3138";
export function focusColor(color: string, share: number, max: number): string {
  if (!(share > 0) || !(max > 0)) return FOCUS_ZERO;
  const t = 0.18 + 0.82 * Math.sqrt(Math.min(1, share / max));
  const hex = (c: string): number[] => {
    const h = c.replace("#", "");
    const f = h.length === 3 ? [...h].map((x) => x + x).join("") : h.slice(0, 6);
    return [0, 2, 4].map((i) => parseInt(f.slice(i, i + 2), 16));
  };
  const [a, b] = [hex(FOCUS_ZERO), hex(/^#[0-9a-f]{3,6}$/i.test(color) ? color : "#8fa3b8")];
  return `#${a.map((x, i) => Math.round(x + (b[i] - x) * t).toString(16).padStart(2, "0")).join("")}`;
}
