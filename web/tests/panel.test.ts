import { test } from "node:test";
import assert from "node:assert/strict";
import { panelModel, formatShare } from "../src/panel.ts";

test("panel keeps every category in published order", () => {
  const raw = JSON.stringify({
    year: 2024,
    source_id: "eeuu/acs5_B03002",
    cats: [["A", 0.6, 600], ["B", 0.3, 300], ["Other", 0.1, 100]],
  });
  const m = panelModel(raw);
  assert.equal(m.noData, false);
  assert.equal(m.year, 2024);
  assert.equal(m.sourceId, "eeuu/acs5_B03002");
  assert.deepEqual(m.rows.map((r) => r.category), ["A", "B", "Other"]);
  assert.equal(m.rows[0].share, "60.0 %");
});

test("no data and missing payloads give an empty no-data model", () => {
  assert.equal(panelModel(undefined).noData, true);
  assert.equal(panelModel(JSON.stringify({ year: 2024, source_id: "x/y", nodata: true })).noData, true);
});

test("formatShare", () => {
  assert.equal(formatShare(0.1234), "12.3 %");
  assert.equal(formatShare(0.0004), "<0.1 %");
  assert.equal(formatShare(0), "0.0 %");
});

test("a no-data region shows no year or source (it may come from another country's padding)", () => {
  const m = panelModel(JSON.stringify({ year: 2021, source_id: "balgariya/nsi_census2021", nodata: true }));
  assert.deepEqual([m.noData, m.year, m.sourceId], [true, null, null]);
});

test("foreign-only breakdowns show shares of the total population next to the published ones", async () => {
  const { sharesOfPopulation } = await import("../src/panel.ts");
  const raw = JSON.stringify({ year: 2025, source_id: "x/y", cats: [["A", 0.75, 300], ["B", 0.25, 100]] });
  const m = panelModel(raw, undefined, sharesOfPopulation(true, 4000));
  assert.equal(m.ofPopulation, true);
  assert.deepEqual(m.rows.map((r) => [r.share, r.groupShare]), [["7.5 %", "75.0 %"], ["2.5 %", "25.0 %"]]);
  assert.equal(sharesOfPopulation(false, 4000), null);
  assert.equal(sharesOfPopulation(true, undefined), null);
  assert.equal(panelModel(raw).rows[0].share, "75.0 %");
});

test("categories with nobody in the region are left out of the breakdown", () => {
  const m = panelModel({ year: 2024, source_id: "s", cats: [["Italian", 0.6, 600], ["German", 0.4, 400], ["Estonian", 0, 0]] });
  assert.deepEqual(m.rows.map((r) => r.raw), ["Italian", "German"]);
  // A survey share without a count stays unless the share is 0 too.
  const s = panelModel({ year: 2024, source_id: "s", cats: [["A", 0.9, null], ["B", 0.1, null], ["C", 0, null]] });
  assert.deepEqual(s.rows.map((r) => r.raw), ["A", "B"]);
});

test("the uncovered people get population minus counted only with a same-year population (2026-12-07)", () => {
  const raw = { year: 2026, source_id: "x/y", cats: [["A", 0.75, 300], ["B", 0.25, 100]] };
  const m = panelModel(raw, undefined, 4000, "Natives", true);
  assert.deepEqual([m.rows[0].category, m.rows[0].share, m.rows[0].value, m.rows[0].derived], ["Natives", "90.0 %", "3,600", true]);
  const old = panelModel(raw, undefined, 4000, "Natives", false);
  assert.deepEqual([old.rows[0].share, old.rows[0].value, old.rows[0].derived], ["—", "—", undefined]);
});

test("in the continental view the uncovered people join their own continent's row", () => {
  const raw = { year: 2026, source_id: "x/y", cats: [["__continent__:Asian", 0.6, 300], ["__continent__:European", 0.4, 200]] };
  const m = panelModel(raw, undefined, 1000, "Natives", true, "__continent__:European");
  assert.deepEqual(m.rows.map((r) => [r.raw, r.value, r.share, r.groupShare]),
    [["__continent__:European", "700", "70.0 %", "—"], ["__continent__:Asian", "300", "30.0 %", "60.0 %"]]);
});

test("composition bar: largest first, small rows as one tail, nothing past the end", async () => {
  const { compositionSegments } = await import("../src/panel.ts");
  const row = (fraction: number) => ({ category: "x", share: "", fraction, value: "" });
  const { segments, small } = compositionSegments([row(0.2), row(0.7), row(0.004), row(0.006), row(0)]);
  assert.deepEqual(segments.map((s) => s.row), [1, 0]);
  assert.ok(Math.abs(small - 0.01) < 1e-9);
  const over = compositionSegments([row(0.6), row(0.6)]);
  assert.ok(Math.abs(over.segments.reduce((s, x) => s + x.fraction, 0) + over.small - 1) < 1e-9);
  // A foreign-only table: the uncovered remainder has no figure and stays empty track.
  const partial = compositionSegments([row(0), row(0.05), row(0.03)]);
  assert.ok(partial.segments.reduce((s, x) => s + x.fraction, 0) < 0.1);
});

test("year track spans the timeline start to today, older or newer years widen it", async () => {
  const { yearTrack } = await import("../src/panel.ts");
  const t = yearTrack([2021, 2011, 2001], 2000, 2026);
  assert.equal(t.min, 2000);
  assert.equal(t.max, 2026);
  assert.equal(t.at(2000), 0);
  assert.equal(t.at(2026), 1);
  assert.equal(yearTrack([1991, 2011], 2000, 2026).min, 1991);
});
