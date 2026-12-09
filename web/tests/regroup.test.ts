import { test } from "node:test";
import assert from "node:assert/strict";
import { HOME_PREFIX, continentalAppliesTo, countryNameOf, mergeHome, mergeRows } from "../src/regroup.ts";
import { categoryLabel } from "../src/categories.ts";

test("mergeRows sums the members into one row where the first of them was", () => {
  const rows: [string, number, number][] = [["A", 0.5, 50], ["X", 0.2, 20], ["B", 0.3, 30]];
  assert.deepEqual(mergeRows(rows, (c) => c === "A" || c === "B", "AB"), [["AB", 0.8, 80], ["X", 0.2, 20]]);
});

test("born-in-the-country categories are merged and named after the country (Greece 2011, place of birth)", () => {
  const p = { year: 2011, source_id: "ellada/elstat_census2011_timeline",
    cats: [["Περιφέρεια Αττικής", 0.6, 60], ["Περιφέρεια Κρήτης", 0.3, 30], ["Abroad", 0.1, 10]] as [string, number, number][] };
  const m = mergeHome(p, "culture__place_of_birth", "EL")!;
  assert.equal(countryNameOf("EL"), "Greece");
  const cats = m.cats!;
  assert.equal(cats[0][0], `${HOME_PREFIX}Greece`);
  assert.ok(Math.abs(cats[0][1] - 0.9) < 1e-9);
  assert.equal(cats.length, 2);
  assert.equal(categoryLabel(p.source_id, "place_of_birth", cats[0][0]), "Greece");
});

test("other modes, opted-out sources and 'no data' are unchanged", () => {
  const p = { year: 2011, source_id: "ellada/elstat_census2011_timeline", cats: [["x", 1, 1]] as [string, number, number][] };
  assert.equal(mergeHome(p, "culture__ethnicity", "EL"), p);
  const eu = { year: 2001, source_id: "europa/eurostat_census2001_birth_timeline", cats: [["Greece", 1, 1]] as [string, number, number][] };
  assert.equal(mergeHome(eu, "culture__country_of_birth", "EL"), eu);
  const nd = { year: 2011, source_id: "ellada/elstat_census2011_timeline", nodata: true };
  assert.equal(mergeHome(nd, "culture__place_of_birth", "EL"), nd);
});

test("continental view: countries merged by continent, largest first; unknown places kept; off again restores", async () => {
  const { CONTINENT_PREFIX, mergeContinents, regroup, setContinental } = await import("../src/regroup.ts");
  const rows: [string, number, number][] = [["Spain", 0.5, 50], ["China", 0.1, 10], ["France", 0.2, 20], ["Unknown", 0.2, 20]];
  const cont: Record<string, string> = { Spain: "European", France: "European", China: "Asian" };
  assert.deepEqual(mergeContinents(rows, (c) => cont[c]),
    [[`${CONTINENT_PREFIX}European`, 0.7, 70], ["Unknown", 0.2, 20], [`${CONTINENT_PREFIX}Asian`, 0.1, 10]]);
  const palette = (await import("../src/palette.json", { with: { type: "json" } })).default as unknown as
    { modes: Record<string, { continent?: Record<string, string> }> };
  const table = palette.modes["culture__country_of_birth__national"].continent!;
  const asian = Object.keys(table).find((c) => table[c] === "asia")!;
  const african = Object.keys(table).find((c) => table[c] === "africa")!;
  const p = { year: 2025, source_id: "test/none", cats: [[asian, 0.6, 6], [african, 0.4, 4]] as [string, number, number][] };
  const r = regroup(p, "culture__country_of_birth__national", "ES")!;
  assert.deepEqual(r.cats!.map((c) => c[0]), [asian, african]);
  setContinental(true);
  try {
    assert.deepEqual(r.cats!.map((c) => c[0]), [`${CONTINENT_PREFIX}Asian`, `${CONTINENT_PREFIX}African`]);
    assert.equal(regroup(p, "religion__religion", "ES"), p);
  } finally {
    setContinental(false);
  }
});

test("the continental switch applies only to country of birth and nationality", () => {
  assert.deepEqual(
    ["birthplace", "ethnicity", "nationality", "language", "religion"].filter(continentalAppliesTo),
    ["birthplace", "nationality"],
  );
});
