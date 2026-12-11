import { test } from "node:test";
import assert from "node:assert/strict";
import { allKindKeys, candidateKeys, kindKeys, resolveKeys, dataGroup } from "../src/unified.ts";
import { AREAS } from "../src/areas.ts";

const props = [
  { country: "LV", boundary_version: "NUTS2021" }, // 0
  { country: "LV", boundary_version: "NUTS2024" }, // 1
  { country: "FR", boundary_version: "NUTS2021" }, // 2
  { country: "FR", boundary_version: "NUTS2024" }, // 3
  { country: "UA", boundary_version: "NUTS2024" }, // 4
];
const versions: Record<string, string> = { national: "NUTS2024", eurostat: "NUTS2021" };
const data: Record<string, number[]> = { national: [1], eurostat: [0, 2] };
const payload: Record<string, number[]> = { national: [1, 3, 4], eurostat: [0, 2] };
const input = (keys: string[]) => ({
  props,
  keys,
  hasData: (k: string, i: number) => (data[k] ?? []).includes(i),
  hasPayload: (k: string, i: number) => (payload[k] ?? []).includes(i),
  versionOf: (k: string) => versions[k] ?? null,
});

test("each country draws its first variable with data, in that variable's boundary version only", () => {
  assert.deepEqual(resolveKeys(input(["national", "eurostat"])), [null, "national", "eurostat", null, "national"]);
});

test("a picked variant wins only where it has data", () => {
  assert.deepEqual(resolveKeys(input(["eurostat", "national"])), ["eurostat", null, "eurostat", null, "national"]);
});

test("candidate keys put the variant first and ignore variants of other areas", () => {
  assert.deepEqual(candidateKeys("ethnicity", "us", "culture__ancestry"), ["culture__ancestry", "culture__race_hispanic_origin"]);
  assert.deepEqual(candidateKeys("ethnicity", "us", "culture__visible_minority"), kindKeys("ethnicity", "us"));
});

test("every configured key is a mode of its area, and every area mode is in its unified mode", () => {
  for (const a of AREAS) {
    const own = new Set(a.modes.map((m) => m.key));
    for (const m of a.modes) {
      const keys = kindKeys(m.kind, a.id);
      assert.ok(keys.includes(m.key), `${a.id}: ${m.key} missing from unified mode ${m.kind}`);
      for (const k of keys) assert.ok(own.has(k), `${a.id}: ${k} is not a mode of the area`);
    }
  }
  assert.equal(allKindKeys("religion", ["europe", "us"]).length, 3);   // religion, national church membership (Europe), religious adherents (US)
});

test("a feature without boundary version (whole Faroe Islands) is drawn in either version, only where it has a payload", () => {
  const fo = {
    props: [{ country: "FO" }],
    hasData: (k: string) => k === "national",
    hasPayload: (k: string) => k === "national",
    versionOf: (k: string) => versions[k] ?? null,
  };
  assert.deepEqual(resolveKeys({ ...fo, keys: ["national", "eurostat"] }), ["national"]);
  assert.deepEqual(resolveKeys({ ...fo, keys: ["eurostat"] }), [null]);
});

test("a derived unit with figures hides the regions it is made of where they have no data", () => {
  const de = [
    { country: "DE", boundary_version: "NUTS2024", region_id: "DE731" }, // 0: no data in "azr", data in "zensus"
    { country: "DE", boundary_version: "NUTS2024", region_id: "DE734" }, // 1: same
    { country: "DE", boundary_version: "NUTS2024", region_id: "DE711" }, // 2: data in both
    { country: "DE", region_id: "DEAZR-DE731-DE734", components: ["DE731", "DE734"] }, // 3: derived, only "azr"
  ];
  const data: Record<string, number[]> = { azr: [2, 3], zensus: [0, 1, 2] };
  const payload: Record<string, number[]> = { azr: [0, 1, 2, 3], zensus: [0, 1, 2] };
  const base = {
    props: de,
    hasData: (k: string, i: number) => data[k].includes(i),
    hasPayload: (k: string, i: number) => payload[k].includes(i),
    versionOf: () => "NUTS2024",
  };
  assert.deepEqual(resolveKeys({ ...base, keys: ["azr"] }), [null, null, "azr", "azr"]);
  assert.deepEqual(resolveKeys({ ...base, keys: ["zensus"] }), ["zensus", "zensus", "zensus", null]);
});

test("a derived unit with a boundary version and no figures is not drawn over components that have them", () => {
  const pt = [
    { country: "PT", boundary_version: "LAU2024", region_id: "PT_110601" }, // 0: parish, data in "religion" only
    { country: "PT", boundary_version: "LAU2024", region_id: "PT_110602" }, // 1: same
    { country: "PT", boundary_version: "PTCON2024", region_id: "PT_1106", components: ["PT_110601", "PT_110602"] }, // 2
  ];
  const data: Record<string, number[]> = { religion: [0, 1], permits: [2] };
  const base = {
    props: pt,
    hasData: (k: string, i: number) => data[k].includes(i),
    hasPayload: (k: string, i: number) => data[k].includes(i),
    versionOf: () => null,
  };
  assert.deepEqual(resolveKeys({ ...base, keys: ["religion"] }), ["religion", "religion", null]);
  assert.deepEqual(resolveKeys({ ...base, keys: ["permits"] }), [null, null, "permits"]);
});

test("a historic unit is drawn over today's regions until one of them has figures as new as its own", () => {
  const pl = [
    { country: "PL", boundary_version: "NUTS2024", region_id: "PL91" }, // 0: data in 2021 only
    { country: "PL", boundary_version: "NUTS2024", region_id: "PL92" }, // 1: no figures
    { country: "PL", region_id: "PL-HIST-14", historic: true, components: ["PL91", "PL92"] }, // 2: data in 2011
  ];
  const years: Record<number, number> = { 0: 2021, 2: 2011 };
  const base = {
    props: pl,
    keys: ["census"],
    hasData: (_k: string, i: number) => i in years,
    hasPayload: () => true,
    versionOf: () => "NUTS2024",
    yearOf: (_k: string, i: number) => years[i] ?? null,
  };
  // Timeline at 2015: only the historic unit has figures, it hides its components.
  assert.deepEqual(resolveKeys({ ...base, asOf: 2015, laterCutoff: null }), [null, null, "census"]);
  // Today: PL91 has newer figures, so the historic unit gives way.
  assert.deepEqual(resolveKeys({ ...base, asOf: null }), ["census", "census", null]);
});

test("UK nations choose their main variable apart: Northern Ireland keeps its census where the survey covers GB only", () => {
  const props = [
    { country: "UK", region_id: "E06000001" },
    { country: "UK", region_id: "N09000003" },
  ];
  const data: Record<string, Set<number>> = { aps: new Set([0]), census: new Set([0, 1]) };
  const out = resolveKeys({
    props, keys: ["aps", "census"], versionOf: () => null,
    hasData: (k, i) => data[k].has(i), hasPayload: () => true,
  });
  assert.deepEqual(out, ["aps", "census"]);
  assert.equal(dataGroup({ country: "UK", region_id: "TLC" }), "UK");
  assert.equal(dataGroup({ country: "DE", region_id: "DE111" }), "DE");
});

test("today's view (asOf null): each country draws its newest figures, not the first variable in priority order", () => {
  const p = [{ country: "DE" }, { country: "DE" }];
  const years: Record<string, number> = { census: 2011, survey: 2025 };
  const base = {
    props: p,
    hasData: () => true,
    hasPayload: () => true,
    versionOf: () => null,
    yearOf: (k: string) => years[k] ?? null,
  };
  assert.deepEqual(resolveKeys({ ...base, keys: ["census", "survey"], asOf: null }), ["survey", "survey"]);
  // a variant picked by the user still wins
  assert.deepEqual(resolveKeys({ ...base, keys: ["census", "survey"], asOf: null, priorityFirst: true }), ["census", "census"]);
  // at a timeline year, figures after it do not count
  assert.deepEqual(resolveKeys({ ...base, keys: ["census", "survey"], asOf: 2015 }), ["census", "census"]);
});
