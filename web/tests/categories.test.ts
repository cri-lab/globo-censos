import { test } from "node:test";
import assert from "node:assert/strict";
import { categoryLabel, universalCountry, universalName } from "../src/categories.ts";

// Universal names (user request 2026-12-10), from config/category_groups.yaml via generated/category_canon.json.
test("one group reads the same in every census: spellings, wrappers and, for citizenship, demonyms", () => {
  assert.equal(universalName("country_of_birth", "Russian Federation"), "Russia");
  assert.equal(universalName("country_of_birth", "Czech Republic"), "Czechia");
  assert.equal(universalName("citizenship_country", "Citizens of Germany"), "Germany");
  assert.equal(universalName("citizenship_country", "Mexican"), "Mexico");
  assert.equal(universalName("ethnicity", "Russians"), "Russian");
  // ambiguous bare names stay as published (Statistics Norway's "Congo" is the Democratic Republic)
  assert.equal(universalName("citizenship_country", "Congo"), "Congo");
  // a variable of no people mode is never renamed
  assert.equal(universalName("national_election", "Greens"), "Greens");
});

test("countries the web names itself take the universal name too", () => {
  assert.equal(universalCountry("Bosnia & Herzegovina"), "Bosnia and Herzegovina");
  assert.equal(categoryLabel("x", "country_of_birth", "__home__:Bosnia & Herzegovina"), "Bosnia and Herzegovina");
  assert.equal(categoryLabel("x", "country_of_birth", "__continent__:Asian"), "Asian");
});
