import { test } from "node:test";
import assert from "node:assert/strict";
import { FOCUS_ZERO, buildGroups, focusColor, groupPublishedBy, groupShare, searchGroups, type GroupIndexFile } from "../src/groups.ts";

const index = {
  sources: ["eeuu/acs", "espana/ine", "canada/census"],
  groups: {
    birthplace: [
      ["El Salvador", [], { foreign_born_place_of_birth: [0], country_of_birth: [1] }],
      ["Mexico", ["Born in Mexico"], { foreign_born_place_of_birth: [0], immigrant_place_of_birth: [2] }],
    ],
    nationality: [["Mexico", ["Mexican", "Mexicans"], { citizenship_country: [1] }]],
    ethnicity: [["Italian", ["Italians"], { ancestry: [0] }]],
  },
} as GroupIndexFile;

test("one entry per group and kind, with every variable and source that publishes it", () => {
  const g = buildGroups(index);
  const salvador = g.filter((x) => x.label === "El Salvador");
  assert.equal(salvador.length, 1);
  assert.deepEqual([...salvador[0].variables].sort(), ["country_of_birth", "foreign_born_place_of_birth"]);
  assert.ok(groupPublishedBy(salvador[0], "espana/ine", "country_of_birth"));
  assert.ok(!groupPublishedBy(salvador[0], "eeuu/acs", "country_of_birth"));
  assert.deepEqual(searchGroups(g, "salv").map((x) => x.label), ["El Salvador"]);
  assert.deepEqual(searchGroups(g, "ital").map((x) => `${x.label}/${x.kind}`), ["Italian/ethnicity"]);
});

test("other names of a group find the group itself (user request 2026-12-10: Mexican = Mexico)", () => {
  const g = buildGroups(index);
  assert.deepEqual(searchGroups(g, "mexican").map((x) => `${x.label}/${x.kind}`), ["Mexico/nationality"]);
  assert.deepEqual(searchGroups(g, "mexico", 4, ["birthplace"]).map((x) => `${x.label}/${x.kind}`),
    ["Mexico/birthplace", "Mexico/nationality"]);
});

test("a group's share sums its categories; a source that does not publish it gives null, not 0", () => {
  const cats: [string, number, number | null][] = [["A: El Salvador", 0.1, 10], ["Mexico", 0.3, 30]];
  const name = (c: string): string => c.split(": ").at(-1)!;
  assert.deepEqual(groupShare(cats, name, "El Salvador", true), { share: 0.1, category: "A: El Salvador" });
  assert.deepEqual(groupShare(cats, name, "Honduras", true), { share: 0, category: null });
  assert.equal(groupShare(cats, name, "Honduras", false), null);
  assert.equal(focusColor("#ff0000", 0, 1), FOCUS_ZERO);
  assert.equal(focusColor("#ff0000", 1, 1), "#ff0000");
});
