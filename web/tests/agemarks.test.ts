import { test } from "node:test";
import assert from "node:assert/strict";
import { ageMarks, unitKey } from "../src/agemarks.ts";

test("drawn regions count towards their country: U.S. and Canada whole, UK by nation, Europe by country code", () => {
  assert.equal(unitKey("us", { region_id: "06037" }), "us");
  assert.equal(unitKey("canada", { region_id: "3520" }), "canada");
  assert.equal(unitKey("uk", { region_id: "S12000036" }), "uk:S");
  assert.equal(unitKey("uk", { region_id: "E92000001" }), "uk:E");
  assert.equal(unitKey("uk", { region_id: "TLM" }), "uk:S");   // ITL 1 Scotland
  assert.equal(unitKey("uk", { region_id: "TLL" }), "uk:W");
  assert.equal(unitKey("uk", { region_id: "TLN" }), "uk:N");
  assert.equal(unitKey("uk", { region_id: "TLC" }), "uk:E");
  assert.equal(unitKey("europe", { region_id: "DE111", country: "DE" }), "DE");
  assert.equal(unitKey("europe", { region_id: "MD-SN", country: "MD" }), "MD");
  assert.equal(unitKey("europe", { region_id: "FR101" }), "FR");
  assert.equal(unitKey("uk", {}), null);
});

test("only countries whose oldest drawn figures are 2+ years old are marked, in the age colour of the oldest", () => {
  const marks = ageMarks(new Map([
    ["ES", [2026]],
    ["DE", [2025]],
    ["FR", [2023, 2023]],
    ["uk:S", [2024]],
    ["UA", [2001]],
    ["BE", [2021, 2026]],
    ["XX", []],
  ]), 2026);
  assert.deepEqual([...marks.keys()].sort(), ["BE", "FR", "UA", "uk:S"]);
  assert.equal(marks.get("FR")!.text, "2023");
  assert.equal(marks.get("FR")!.level.years, 3);
  assert.equal(marks.get("uk:S")!.level.years, 2);
  assert.equal(marks.get("UA")!.level.years, 5);
  assert.equal(marks.get("BE")!.text, "2021–2026");
  assert.equal(marks.get("BE")!.level.years, 5);
});

test("ages count from the timeline year: France 2008 seen from 2012 is orange, a 2001 census at 2000 is not marked", () => {
  assert.equal(ageMarks(new Map([["FR", [2008]]]), 2012).get("FR")!.level.years, 3);
  assert.equal(ageMarks(new Map([["DE", [2001]]]), 2000).size, 0);
});
