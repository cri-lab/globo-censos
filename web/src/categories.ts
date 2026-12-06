/**
 * English display names of census categories (rule 3: the data keep the name exactly as
 * published; the translation is applied only when showing it). Generated from
 * config/categories.yaml by pipeline/build_category_labels.py.
 */
import labels from "./generated/category_labels.json" with { type: "json" };

const LABELS = labels as Record<string, Record<string, Record<string, string>>>;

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
  if (merged) return merged[2];
  if (!sourceId) return category;
  const en = LABELS[sourceId]?.[variable]?.[category];
  if (en === undefined) return shortLabel(category, [category]);
  return shortLabels(sourceId, variable).get(en) ?? en;
}

/** Short display names of every category of every source, per variable: variable -> sourceId -> names. */
export function allShortLabels(): Map<string, Map<string, Set<string>>> {
  const out = new Map<string, Map<string, Set<string>>>();
  for (const [sourceId, byVar] of Object.entries(LABELS)) {
    for (const variable of Object.keys(byVar)) {
      const names = new Set(shortLabels(sourceId, variable).values());
      let bySource = out.get(variable);
      if (!bySource) out.set(variable, (bySource = new Map()));
      bySource.set(sourceId, names);
    }
  }
  return out;
}

/** Whether a source publishes a category whose display name is `name` for a variable. */
export function sourceHasLabel(sourceId: string, variable: string, name: string): boolean {
  for (const v of shortLabels(sourceId, variable).values()) if (v === name) return true;
  return false;
}
