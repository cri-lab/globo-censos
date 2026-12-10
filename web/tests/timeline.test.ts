import { test } from "node:test";
import assert from "node:assert/strict";
import { ageLevel, classPeriods, coverageByYear, currentAllowed, regionYears, sliderRange, validAt } from "../src/timeline.ts";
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
  assert.equal(ageLevel(2027, 2026)?.years, 0);          // newer than the reference year (start-of-timeline fallback): age 0
  assert.equal(ageLevel(2024, 2026)?.years, 2);
  assert.equal(ageLevel(2023, 2026)?.years, 3);
  assert.equal(ageLevel(2021, 2026)?.years, 5);
  assert.equal(ageLevel(2017, 2026)?.years, 5);
  assert.equal(ageLevel(2016, 2026)?.years, 10);
  assert.equal(ageLevel(2011, 2026)?.years, 10);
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

test("start-of-timeline fallback: nearest later census up to the cutoff, only when nothing is valid", async () => {
  const { payloadAsOf, drawableAt, laterCensusAt, LATER_CENSUS_CUTOFF } = await import("../src/timeline.ts");
  assert.equal(LATER_CENSUS_CUTOFF, 2002);
  const now = { year: 2021 };
  const c2001 = { year: 2001 };
  const c2002 = { year: 2002 };
  const c1991 = { year: 1991 };
  // Nothing up to 2000: the earliest figures up to 2002.
  assert.equal(payloadAsOf(now, [c2002, c2001], 2000), c2001);
  assert.equal(payloadAsOf(now, [c2002], 2000), c2002);
  assert.equal(payloadAsOf(c2001, undefined, 2000), c2001);
  // Figures up to the timeline year win.
  assert.equal(payloadAsOf(now, [c2001, c1991], 2000), c1991);
  // After the cutoff, or with only later figures, nothing changes (today's, drawn as "no data yet").
  assert.equal(payloadAsOf(now, [{ year: 2011 }], 2000), now);
  assert.equal(payloadAsOf(now, [{ year: 2011 }], 2005), now);
  assert.equal(payloadAsOf(now, [c2001], null), now);
  assert.equal(laterCensusAt(2001, 2000), true);
  assert.equal(laterCensusAt(2003, 2000), false);
  assert.equal(laterCensusAt(2002, 2003), false);
  assert.equal(laterCensusAt(2001, null), false);
  assert.equal(drawableAt(2001, 2000), true);
  assert.equal(drawableAt(2011, 2000), false);
});

test("coverage counts the start-of-timeline fallback", () => {
  const c = coverageByYear([[2001, 2011], [1991], [2011]], 2000, 2003);
  assert.deepEqual(c.map((x) => x.covered), [2, 2, 2, 2]);
});

test("timeline: a country with nothing up to the year draws its earliest figures up to the cutoff", () => {
  const p = [{ country: "IT" }, { country: "IT" }, { country: "PL" }];
  const y: Record<string, (number | null)[]> = { a: [2011, 2011, 2002], b: [2001, 2001, null] };
  const inp = (asOf: number | null, laterCutoff?: number | null) => ({
    props: p,
    keys: ["a", "b"],
    hasData: (k: string, i: number) => y[k][i] !== null,
    hasPayload: () => true,
    versionOf: () => null,
    asOf,
    yearOf: (k: string, i: number) => y[k][i],
    laterCutoff,
  });
  assert.deepEqual(resolveKeys(inp(2000)), ["b", "b", "a"]);
  assert.deepEqual(resolveKeys(inp(2000, null)), ["a", "a", "a"]);   // no fallback: first key, "no data yet"
  assert.deepEqual(resolveKeys(inp(2003)), ["b", "b", "a"]);         // valid figures: the usual rule
});

test("today's view hides figures older than 2001; the timeline shows them", () => {
  assert.equal(currentAllowed(2000, null), false);
  assert.equal(currentAllowed(1991, null), false);
  assert.equal(currentAllowed(2001, null), true);
  assert.equal(currentAllowed(null, null), true);
  assert.equal(currentAllowed(1991, 2000), true);
  assert.equal(currentAllowed(2000, 2010), true);
});

test("classPeriods: one period per unchanged class, newest first; gaps and changes split", () => {
  const p = (year: number, cat: string) => ({ year, source_id: "s", cats: [[cat, 1, 1]] as [string, number, number][] });
  const periods = classPeriods([
    p(2024, "Personalist rule"), p(2016, "Personalist rule"), p(2017, "Personalist rule"),
    p(2015, "Parliamentary republic"), p(2014, "Parliamentary republic"), p(2010, "Parliamentary republic"),
    { year: 2011, source_id: "s", nodata: true }, null,
  ]);
  assert.deepEqual(periods, [
    { from: 2024, to: 2024, category: "Personalist rule" },
    { from: 2016, to: 2017, category: "Personalist rule" },
    { from: 2014, to: 2015, category: "Parliamentary republic" },
    { from: 2010, to: 2010, category: "Parliamentary republic" },
  ]);
});
