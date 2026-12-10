/**
 * Keyboard shortcuts (user request 2026-12-10, idea 4 of the UI review): number keys pick the map mode, as the
 * map-mode keys of grand strategy games do; single letters open the timeline, legend, settings, search and help.
 * Pure: main.ts turns a key press into an action with shortcutFor and carries it out. Design decision (CLAUDE.md
 * "Decisiones de diseño"): the keys live in this one table, easy to change.
 *
 * The arrow keys and + / - are left to the map (MapLibre pans and zooms with them), and nothing fires while the user
 * types in a text field. Keys are read from KeyboardEvent.key, so they follow the keyboard layout (on a Spanish
 * layout "," and "." are plain keys, which is why they step the timeline rather than "[" and "]", kept as aliases).
 */

export type ShortcutAction =
  | { type: "mode"; index: number }
  | { type: "group" }
  | { type: "year"; step: -1 | 1 }
  | { type: "timeline" }
  | { type: "legend" }
  | { type: "settings" }
  | { type: "home" }
  | { type: "search" }
  | { type: "help" };

export interface KeyPress {
  key: string;
  ctrlKey?: boolean;
  metaKey?: boolean;
  altKey?: boolean;
}

const LETTERS: Record<string, ShortcutAction> = {
  g: { type: "group" },
  t: { type: "timeline" },
  l: { type: "legend" },
  s: { type: "settings" },
  h: { type: "home" },
  "/": { type: "search" },
  "?": { type: "help" },
  ",": { type: "year", step: -1 },
  "[": { type: "year", step: -1 },
  ".": { type: "year", step: 1 },
  "]": { type: "year", step: 1 },
};

/**
 * The action of a key press, or null. `typing`: the focus is in a text field (search box, breakdown filter), where
 * only Ctrl/Cmd+K still works.
 */
export function shortcutFor(e: KeyPress, typing: boolean): ShortcutAction | null {
  const mod = !!(e.ctrlKey || e.metaKey);
  if (mod && !e.altKey && e.key.toLowerCase() === "k") return { type: "search" };
  if (typing || mod || e.altKey) return null;
  if (/^[1-9]$/.test(e.key)) return { type: "mode", index: Number(e.key) - 1 };
  return LETTERS[e.key.length === 1 ? e.key.toLowerCase() : e.key] ?? null;
}

/** Input types where a letter is text, not a shortcut. */
const TEXT_INPUTS = new Set(["text", "search", "email", "number", "password", "tel", "url", ""]);

/** Whether a key press aimed at `target` is typing (pure on the few fields it reads, so it runs in tests). */
export function isTyping(target: { tagName?: string; type?: string; isContentEditable?: boolean } | null): boolean {
  if (!target) return false;
  if (target.isContentEditable) return true;
  const tag = (target.tagName ?? "").toUpperCase();
  if (tag === "TEXTAREA" || tag === "SELECT") return true;
  return tag === "INPUT" && TEXT_INPUTS.has((target.type ?? "").toLowerCase());
}

/** Year after a timeline step, kept inside the slider's range; `current` null = the newest figures (range.max). */
export function steppedYear(current: number | null, step: -1 | 1, range: { min: number; max: number }): number {
  const from = current ?? range.max;
  return Math.max(range.min, Math.min(range.max, from + step));
}

/** Rows of the help window: the keys as shown, and the i18n key of what they do. */
export const SHORTCUT_HELP: [string[], string][] = [
  [["1", "…", "9"], "shortcuts.mode"],
  [["G"], "shortcuts.group"],
  [[",", "."], "shortcuts.year"],
  [["T"], "shortcuts.timeline"],
  [["L"], "shortcuts.legend"],
  [["S"], "shortcuts.settings"],
  [["H"], "shortcuts.home"],
  [["/", "Ctrl K"], "shortcuts.search"],
  [["Esc"], "shortcuts.escape"],
  [["?"], "shortcuts.help"],
];
