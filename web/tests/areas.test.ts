import { test } from "node:test";
import assert from "node:assert/strict";
import { AREAS } from "../src/areas.ts";
import { defaultLevel } from "../src/levels.ts";
import { MODE_KINDS } from "../src/modes.ts";
import { tMaybe } from "../src/i18n.ts";
import { categoryLabel, modeVariable } from "../src/categories.ts";
import { notesFor } from "../src/source-notes.ts";
import { panelModel } from "../src/panel.ts";

test("every area has one priority level, unique mode keys and translated labels", () => {
  assert.deepEqual(AREAS.map((a) => a.id), ["us", "canada", "europe", "uk"]);
  for (const area of AREAS) {
    assert.equal(area.levels.filter((l) => l.priority).length, 1, area.id);
    assert.ok(defaultLevel(area.levels));
    const keys = area.modes.map((m) => m.key);
    assert.equal(new Set(keys).size, keys.length, `${area.id}: duplicated mode key`);
    for (const m of area.modes) {
      assert.ok(MODE_KINDS.includes(m.kind));
      assert.ok(tMaybe(m.label), m.label);
      assert.ok(tMaybe(m.variableLabel), m.variableLabel);
    }
    for (const l of area.levels) assert.ok(tMaybe(l.label), l.label);
  }
});

test("Eurostat and national country of birth are separate European modes", () => {
  const europe = AREAS.find((a) => a.id === "europe")!;
  const keys = europe.modes.map((m) => m.key);
  assert.ok(keys.includes("culture__country_of_birth"));
  assert.ok(keys.includes("culture__country_of_birth__national"));
  assert.ok(europe.levels.some((l) => l.id === "LAU"));
});

test("mode variable and category display names", () => {
  assert.equal(modeVariable("culture__country_of_birth__national"), "country_of_birth");
  assert.equal(modeVariable("religion__religion"), "religion");
  assert.equal(categoryLabel("hrvatska/dzs_census2021", "ethnicity", "Hrvati"), "Croat"); // universal name of "Croats"
  assert.equal(categoryLabel("hrvatska/dzs_census2021", "ethnicity", "Unlisted"), "Unlisted");
  assert.equal(categoryLabel(null, "ethnicity", "Hrvati"), "Hrvati");
});

test("panel shows display names but keeps order and values", () => {
  const raw = JSON.stringify({ year: 2021, source_id: "hrvatska/dzs_census2021", cats: [["Hrvati", 0.9, 900], ["Srbi", 0.1, 100]] });
  const m = panelModel(raw, (sid, c) => categoryLabel(sid, "ethnicity", c));
  assert.equal(m.rows[0].category, "Croat");
  assert.equal(m.rows[0].value, "900");
  assert.equal(m.rows.length, 2);
});

test("source notes depend on source, variable, level and region", () => {
  assert.deepEqual(notesFor("polska/gus_census2021", "religion", "LAU"), ["note.gus2021_religion"]);
  assert.deepEqual(notesFor("slovensko/susr_census2021", "ethnicity", "NUTS2"), ["note.susr2021", "note.susr2021_nuts2"]);
  assert.deepEqual(notesFor("slovensko/susr_census2021", "ethnicity", "NUTS3"), ["note.susr2021"]);
  assert.deepEqual(notesFor("latvija/csp_register", "ethnicity", "LAU", "LV_0038001"), ["note.lvmerge2025"]);
  assert.deepEqual(notesFor("latvija/csp_register", "ethnicity", "LAU", "LV_0001000"), []);
  assert.deepEqual(notesFor(null, "religion", "LAU"), []);
  for (const n of ["note.gus2021_religion", "note.lvmerge2025", "note.susr2021_nuts2"]) assert.ok(tMaybe(n));
});

test("an older year uses its own notes when it has them, else those of its source", () => {
  assert.deepEqual(notesFor("uk/ons_census2021_ew_timeline", "main_language", "local_authority"),
    ["note.ons2011_ew", "note.ons2011_ew_main_language"]);
  assert.deepEqual(notesFor("uk/ons_census2021_ew", "main_language", "local_authority"),
    ["note.ons2021_ew", "note.ons2021_ew_main_language"]);
  assert.deepEqual(notesFor("kosovo/kas_census2011_timeline", "ethnicity", "LAU"), ["note.kas2011"]);
  for (const n of ["note.ons2011_ew", "note.ons2011_ew_main_language"]) assert.ok(tMaybe(n));
});
