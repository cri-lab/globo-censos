import { test } from "node:test";
import assert from "node:assert/strict";
import { ageLevel, coverageByYear, regionYears, sliderRange, validAt } from "../src/timeline.ts";
import { resolveKeys } from "../src/unified.ts";

test("figures count from their reference year on; today's view counts everything", () => {
  assert.equal(validAt(2021, 2020), false);
  assert.equal(validAt(2021, 2021), true);
  assert.equal(validAt(2021, null), true);
  assert.equal(validAt(null, 2021), false);
});

test("data age colours: yellow from 2 years, orange from 3, red from 5 (France 2023 seen from 2026 = orange)", () => {
  assert.equal(ageLevel(2025, 2026)?.years, 0);
  assert.equal(ageLevel(2026, 2026)?.years, 0);
  assert.equal(ageLevel(2027, 2026), null);
  assert.equal(ageLevel(2024, 2026)?.years, 2);
  assert.equal(ageLevel(2023, 2026)?.years, 3);
  assert.equal(ageLevel(2021, 2026)?.years, 5);
  assert.equal(ageLevel(2011, 2026)?.years, 5);
  assert.equal(ageLevel(null, 2026), null);
});

test("coverage counts countries with valid figures and the recent ones among them", () => {
  const c = coverageByYear([[2011, 2021], [2001], [2025]], 2001, 2025);
  const at = (y: number) => c.find((x) => x.year === y)!;
  assert.deepEqual(at(2001), { year: 2001, covered: 1, recent: 1 });
  assert.deepEqual(at(2012), { year: 2012, covered: 2, recent: 1 });   // 2001 is 11 years old
  assert.deepEqual(at(2025), { year: 2025, covered: 3, recent: 2 });
  // The slider always starts at the start year (2000): older figures show there with their own year, and a mode
  // whose first figures are later still starts there.
  assert.deepEqual(sliderRange([2021, 2001, 2025]), { min: 2000, max: 2025 });
  assert.deepEqual(sliderRange([1991, 1999, 2011]), { min: 2000, max: 2011 });
  assert.deepEqual(sliderRange([1989, 1999]), { min: 1989, max: 1999 });   // nothing reaches the start year
  assert.deepEqual(sliderRange([2021, 2001, 2025], 1980), { min: 1980, max: 2025 });
  assert.equal(sliderRange([]), null);
});

test("region years: distinct years with data, newest first", () => {
  assert.deepEqual(regionYears([{ year: 2021 }, { year: 2026 }, { year: 2021 }, { year: 2011, nodata: true }, null]), [2026, 2021]);
});

// Two variables for one country: a 2026 register (priority) and the 2021 census.
const props = [{ country: "ES" }, { country: "ES" }, { country: "FR" }];
const years: Record<string, (number | null)[]> = { register: [2026, 2026, null], census: [2021, 2021, 2021] };
const input = (asOf: number | null, keys = ["register", "census"], priorityFirst = false) => ({
  props,
  keys,
  hasData: (k: string, i: number) => years[k][i] !== null,
  hasPayload: () => true,
  versionOf: () => null,
  asOf,
  yearOf: (k: string, i: number) => years[k][i],
  priorityFirst,
});

test("timeline: each country draws its newest figures valid at the year picked", () => {
  assert.deepEqual(resolveKeys(input(null)), ["register", "register", "census"]);
  assert.deepEqual(resolveKeys(input(2024)), ["census", "census", "census"]);
  assert.deepEqual(resolveKeys(input(2026)), ["register", "register", "census"]);
  // Newest wins over the priority order when the timeline is on (2026 register listed second).
  assert.deepEqual(resolveKeys(input(2026, ["census", "register"])), ["register", "register", "census"]);
  // A variant picked by the user keeps the priority order (valid figures only).
  assert.deepEqual(resolveKeys(input(2026, ["census", "register"], true)), ["census", "census", "census"]);
  // Before any figures: the first key, drawn as "no data yet" by the caller.
  assert.deepEqual(resolveKeys(input(2010)), ["register", "register", "register"]);
});

test("payload at the timeline year: newest figures up to it, today's otherwise", async () => {
  const { payloadAsOf } = await import("../src/timeline.ts");
  const now = { year: 2024 };
  const old = [{ year: 2015 }, { year: 2010 }];
  assert.equal(payloadAsOf(now, old, null), now);
  assert.equal(payloadAsOf(now, old, 2024), now);
  assert.equal(payloadAsOf(now, old, 2019), old[0]);
  assert.equal(payloadAsOf(now, old, 2012), old[1]);
  assert.equal(payloadAsOf(now, old, 2005), now);             // nothing valid: today's, drawn as "no data yet"
  assert.equal(payloadAsOf(now, undefined, 2019), now);
});

test("history files decode to the older payloads of each feature", async () => {
  const { decodeHistory } = await import("../src/devdata.ts");
  const enc = { v: 2, names: ["A"], sources: ["s"], rows: [[2015, 0, [0, 5]], [2010, 0, [0, 4]]], features: [3, 3] };
  const h = decodeHistory(enc);
  assert.equal(h[3]?.length, 2);
  assert.deepEqual(h[3]!.map((p) => p.year), [2015, 2010]);
  assert.equal(h[0], undefined);
});
