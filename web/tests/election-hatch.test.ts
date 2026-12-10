import { test } from "node:test";
import assert from "node:assert/strict";
import { electionHatch, ELECTION_HATCH } from "../src/styling.ts";
import { paintFor } from "../src/modes.ts";

const json = (cats: [string, number, number][]) => JSON.stringify({ year: 2025, source_id: "x/y", cats });

test("election hatch: none in a landslide, thicker as the race tightens, always translucent", () => {
  assert.equal(electionHatch(0.2, 0.6), null);           // runner-up a third of the winner
  assert.deepEqual(electionHatch(0.3, 0.6), { level: 1, opacity: ELECTION_HATCH.opacity });
  assert.equal(electionHatch(0.29, 0.3)?.level, ELECTION_HATCH.maxLevel);
});

test("election mode: a fragmented but clear result is not hatched (unlike the census rule)", () => {
  const p = paintFor(json([["A", 0.4, 40], ["B", 0.15, 15], ["C", 0.15, 15], ["D", 0.3, 30]].sort((a, b) => +b[1] - +a[1]) as [string, number, number][]), 0.1, "politics__national_election");
  assert.ok(p.hatchOpacity > 0 && p.hatchOpacity < 1);   // D at 30 % is 3/4 of A: hatched, translucent
  // 50 % for A and the rest split (20, 20, 10): the census rule hatches it at full strength, the election rule not
  const q = paintFor(json([["A", 0.5, 50], ["B", 0.2, 20], ["C", 0.2, 20], ["D", 0.1, 10]]), 0.1, "politics__national_election");
  assert.equal(q.hatchOpacity, 0);
});
