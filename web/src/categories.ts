/**
 * English display names of census categories (rule 3: the data keep the name exactly as
 * published; the translation is applied only when showing it). Generated from
 * config/categories.yaml by pipeline/build_category_labels.py.
 */
import labels from "./generated/category_labels.json" with { type: "json" };
import canon from "./generated/category_canon.json" with { type: "json" };
import { fold } from "./search.ts";

const LABELS = labels as Record<string, Record<string, Record<string, string>>>;
/** pipeline/build_category_groups.py: map-mode kind of each variable, and per kind the names that change. */
const CANON = canon as unknown as {
  kinds: Record<string, string>;
  countries: Record<string, string>;
  canon: Record<string, Record<string, string>>;
};

/**
 * Universal name of a group (user request 2026-12-10): the same group reads the same in every census and mode
 * variable ("Born in Mexico", "Mexico (Mexique)" and, for citizenship, "Mexican" all read "Mexico"; "Russians" reads
 * "Russian"). Names without a universal form are returned unchanged.
 */
export function universalName(variable: string, name: string): string {
  const kind = CANON.kinds[variable];
  return (kind && CANON.canon[kind]?.[name]) || name;
}

/** Universal name of a country the web names itself (Intl.DisplayNames: "Bosnia & Herzegovina"). */
export function universalCountry(name: string): string {
  return CANON.countries[fold(name)] ?? name;
}

/** Census variable of a mode key "<layer>__<variable>[__national]". */
export function modeVariable(modeKey: string): string {
  return modeKey.split("__")[1] ?? modeKey;
}

/**
 * Short display name of a hierarchical label (user request 2026-11-30): censuses such as the ACS publish a path,
 * "Americas: Latin America: Central America: El Salvador", and the map shows only its last part, "El Salvador", so the
 * same group reads the same in every source. When that last part is not unique among the variable's labels ("Asian:
 * Other" and "White: Other"), the parent part stays in front of it ("Asian: Other"). The data keep the full name.
 */
export function shortLabel(label: string, siblings: Iterable<string>): string {
  const parts = label.split(": ");
  if (parts.length < 2) return label;
  const leaf = parts[parts.length - 1];
  let same = 0;
  for (const s of siblings) if (s.split(": ").at(-1) === leaf) same++;
  return same > 1 ? parts.slice(-2).join(": ") : leaf;
}

const SHORT = new Map<string, Map<string, string>>();
function shortLabels(sourceId: string, variable: string): Map<string, string> {
  const id = `${sourceId}|${variable}`;
  let m = SHORT.get(id);
  if (!m) {
    const names = Object.values(LABELS[sourceId]?.[variable] ?? {});
    m = new Map(names.map((n) => [n, shortLabel(n, names)]));
    SHORT.set(id, m);
  }
  return m;
}

/** English name of a category of a source and variable (short form of a path); the published name when there is none. */
export function categoryLabel(sourceId: string | null | undefined, variable: string, category: string): string {
  // categories merged for display (regroup.ts: "__home__:Greece", "__continent__:Asian") show their own name
  const merged = /^__(home|continent)__:(.*)$/.exec(category);
  if (merged) return merged[1] === "home" ? universalCountry(merged[2]) : merged[2];
  if (!sourceId) return universalName(variable, category);
  const en = LABELS[sourceId]?.[variable]?.[category];
  if (en === undefined) return universalName(variable, shortLabel(category, [category]));
  return universalName(variable, shortLabels(sourceId, variable).get(en) ?? en);
}
