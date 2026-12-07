import { test } from "node:test";
import assert from "node:assert/strict";
import { populationLine, populationOf } from "../src/population.ts";

test("populationOf reads [total, year, source] and rejects anything else", () => {
  assert.deepEqual(populationOf({ population: [7113886, 2025, "europa/eurostat_demo_r_pjanaggr3"] }),
    { value: 7113886, year: 2025, sourceId: "europa/eurostat_demo_r_pjanaggr3" });
  assert.deepEqual(populationOf({ population: "[10,2024,\"x/y\"]" }), { value: 10, year: 2024, sourceId: "x/y" });
  assert.equal(populationOf({}), null);
  assert.equal(populationOf({ population: [1, 2025] }), null);
  assert.equal(populationOf({ population: "nonsense" }), null);
});

test("populationLine shows the total with its date and source", () => {
  assert.equal(populationLine({ value: 7113886, year: 2025, sourceId: "europa/eurostat_demo_r_pjanaggr3" }),
    "Population: 7,113,886 (1 Jan 2025, Eurostat)");
  assert.equal(populationLine({ value: 5, year: 2020, sourceId: "unknown/source" }), "Population: 5 (2020)");
});

test("a population copied from the NUTS 2024 region with the same boundary says so (Q59)", () => {
  const pop = populationOf({ population: [1000, 2025, "europa/eurostat_demo_r_pjanaggr3", "NUTS2024"] });
  assert.equal(pop?.from, "NUTS2024");
  assert.match(populationLine(pop!), /NUTS 2024 region with the same boundary/);
});

test("populationFor takes the same-date population only for its own source and year", async () => {
  const { populationFor } = await import("../src/population.ts");
  const props = { population: [100, 2026, "a/pop"], population_match: [90, 2024, "a/pop", "a/foreigners"] };
  assert.deepEqual(populationFor(props, { source_id: "a/foreigners", year: 2024 }),
    { value: 90, year: 2024, sourceId: "a/pop", matched: true });
  assert.equal(populationFor(props, { source_id: "a/foreigners", year: 2023 })?.value, 100);
  assert.equal(populationFor(props, { source_id: "b/other", year: 2024 })?.value, 100);
  assert.equal(populationFor(props, null)?.value, 100);
  const many = { population: [100, 2026, "a/pop"], population_match: [[90, 2024, "a/pop", "a/foreigners"], [80, 2010, "a/pop", "a/foreigners"]] };
  assert.equal(populationFor(many, { source_id: "a/foreigners_timeline", year: 2010 })?.value, 80);
});
