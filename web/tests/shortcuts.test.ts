import { test } from "node:test";
import assert from "node:assert/strict";
import { isTyping, shortcutFor, steppedYear, SHORTCUT_HELP } from "../src/shortcuts.ts";
import en from "../src/i18n/en.json" with { type: "json" };

test("number keys pick the nth mode; letters ignore case", () => {
  assert.deepEqual(shortcutFor({ key: "1" }, false), { type: "mode", index: 0 });
  assert.deepEqual(shortcutFor({ key: "5" }, false), { type: "mode", index: 4 });
  assert.equal(shortcutFor({ key: "0" }, false), null);
  assert.deepEqual(shortcutFor({ key: "L" }, false), { type: "legend" });
  assert.deepEqual(shortcutFor({ key: "," }, false), { type: "year", step: -1 });
  assert.deepEqual(shortcutFor({ key: "]" }, false), { type: "year", step: 1 });
});

test("arrows and +/- stay with the map; modifiers and typing block shortcuts, except Ctrl/Cmd+K", () => {
  for (const key of ["ArrowLeft", "ArrowRight", "+", "-", "Escape"]) assert.equal(shortcutFor({ key }, false), null);
  assert.equal(shortcutFor({ key: "l", ctrlKey: true }, false), null);
  assert.equal(shortcutFor({ key: "1", altKey: true }, false), null);
  assert.equal(shortcutFor({ key: "l" }, true), null);
  assert.deepEqual(shortcutFor({ key: "k", ctrlKey: true }, true), { type: "search" });
  assert.deepEqual(shortcutFor({ key: "K", metaKey: true }, false), { type: "search" });
});

test("typing: text fields and editable content, not sliders or buttons", () => {
  assert.equal(isTyping({ tagName: "INPUT", type: "search" }), true);
  assert.equal(isTyping({ tagName: "input", type: "text" }), true);
  assert.equal(isTyping({ tagName: "INPUT", type: "range" }), false);
  assert.equal(isTyping({ tagName: "BUTTON" }), false);
  assert.equal(isTyping({ tagName: "DIV", isContentEditable: true }), true);
  assert.equal(isTyping(null), false);
});

test("timeline steps start from the newest year and stay in range", () => {
  const r = { min: 2000, max: 2025 };
  assert.equal(steppedYear(null, -1, r), 2024);
  assert.equal(steppedYear(2000, -1, r), 2000);
  assert.equal(steppedYear(2024, 1, r), 2025);
  assert.equal(steppedYear(null, 1, r), 2025);
});

test("every help row has its English text", () => {
  for (const [, key] of SHORTCUT_HELP) assert.ok(key in en, key);
});
