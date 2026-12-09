import { test } from "node:test";
import assert from "node:assert/strict";
import { sourceKind, tooltipModel } from "../src/tooltip.ts";
import { US_MODES } from "../src/modes.ts";

const race = US_MODES.find((m) => m.key === "culture__race_hispanic_origin")!;

test("source kind shows the year and the kind of source", () => {
  assert.equal(sourceKind("europa/eurostat_cens_21cob_r3", 2021), "census 2021");
  assert.equal(sourceKind("eeuu/acs5_2024", 2024), "ACS 5-year estimates, 2020–2024");
  assert.equal(sourceKind("unknown/source", 1999), "1999");
});

test("tooltip names region, mode with year in brackets and largest group", () => {
  const props = {
    name: "Texas",
    culture__race_hispanic_origin: JSON.stringify({
      year: 2024, source_id: "eeuu/acs5_2024",
      cats: [["Hispanic or Latino", 0.4, 4], ["Not Hispanic or Latino: White alone", 0.39, 3.9]],
    }),
  };
  const m = tooltipModel(props, race);
  assert.equal(m.region, "Texas");
  assert.equal(m.mode, "Ethnicity · 2024");
  assert.equal(m.detail, "Largest group: Hispanic or Latino 40.0 %");
});

test("English exonym wins over the official name; no-data regions say so", () => {
  const m = tooltipModel({ name: "Bayern", name_en: "Bavaria", culture__race_hispanic_origin: JSON.stringify({ year: 2024, source_id: "eeuu/acs5_2024", nodata: true }) }, race);
  assert.equal(m.region, "Bavaria");
  assert.equal(m.detail, "No official data");
  // No year: a no-data payload often carries another country's source (each source pads the continent).
  assert.equal(m.mode, "Ethnicity");
});

test("classification modes (form of government) show the class without a share or a heading", () => {
  const gov = US_MODES.find((m) => m.key === "politics__regime_type")!;
  const m = tooltipModel({ name: "Germany", politics__regime_type: JSON.stringify({
    year: 2024, source_id: "world/prw_regimes", cats: [["Parliamentarism, republic", 1, 1]] }) }, gov);
  assert.equal(m.top.length, 1);
  assert.equal(m.top[0].share, "");
  assert.equal(m.topTitle, undefined);
});
