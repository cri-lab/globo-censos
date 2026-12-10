import { test } from "node:test";
import assert from "node:assert/strict";
import { fold, parseIndex, search, type IndexFile } from "../src/search.ts";

/** Index file from rows written with their context as text. */
function index(rows: [number, string, string, string, number, number, number, number][]): IndexFile {
  const contexts: string[] = [];
  return {
    v: 2,
    contexts,
    rows: rows.map(([i, n, o, c, ...b]) => {
      if (!contexts.includes(c)) contexts.push(c);
      return [i, n, o, contexts.indexOf(c), ...b] as IndexFile["rows"][number];
    }),
  };
}

const rows = parseIndex("f", index([
  [0, "Munich", "München", "Upper Bavaria, Germany", 11, 48, 12, 49],
  [1, "Springfield", "", "Illinois, United States", -90, 39, -89, 40],
  [2, "Springfield", "", "Missouri, United States", -94, 37, -93, 38],
  [3, "West Springfield", "", "Massachusetts, United States", -73, 42, -72, 43],
  [4, "São Paulo do Norte", "", "Portugal", -8, 40, -7, 41],
  [5, "Łódź", "", "Poland", 19, 51, 20, 52],
]));

test("fold drops case, accents, special letters and punctuation", () => {
  assert.equal(fold("São-Paulo"), "sao paulo");
  assert.equal(fold("Łódź"), "lodz");
  assert.equal(fold("Straße"), "strasse");
});

test("the context list is read back and the bbox kept", () => {
  assert.equal(rows[2].context, "Missouri, United States");
  assert.deepEqual(rows[0].bbox, [11, 48, 12, 49]);
  assert.throws(() => parseIndex("x", { v: 1, contexts: [], rows: [] }));
});

test("official and display names both match, accents ignored", () => {
  assert.deepEqual(search(rows, "munchen").map((r) => r.i), [0]);
  assert.deepEqual(search(rows, "MUNICH").map((r) => r.i), [0]);
  assert.deepEqual(search(rows, "lodz").map((r) => r.i), [5]);
  assert.deepEqual(search(rows, "sao").map((r) => r.i), [4]);
});

test("exact and prefix matches come before word and substring matches", () => {
  assert.deepEqual(search(rows, "springfield").map((r) => r.i), [1, 2, 3]);
  assert.deepEqual(search(rows, "field").map((r) => r.i), [1, 2, 3]);
});

test("whole words come before word starts", () => {
  const r = parseIndex("h", index([
    [0, "Münchendorf", "", "", 0, 0, 1, 1],
    [1, "München, Landeshauptstadt", "", "", 0, 0, 1, 1],
    [2, "Municipiul Cluj-Napoca", "", "", 0, 0, 1, 1],
    [3, "Clujeni", "", "", 0, 0, 1, 1],
  ]));
  assert.deepEqual(search(r, "münchen").map((x) => x.i), [1, 0]);
  assert.deepEqual(search(r, "cluj").map((x) => x.i), [2, 3]);
});

test("text after a comma narrows by context", () => {
  assert.deepEqual(search(rows, "springfield, missouri").map((r) => r.i), [2]);
  assert.deepEqual(search(rows, "springfield, texas"), []);
});

test("limit, preferred rows, empty query and duplicates", () => {
  assert.equal(search(rows, "s", 2).length, 2);
  assert.deepEqual(search(rows, "springfield", 8, (r) => r.i !== 1).map((r) => r.i), [2, 1, 3]);
  assert.deepEqual(search(rows, "  ,x"), []);
  const twice = [...rows, ...parseIndex("g", index([[9, "Munich", "München", "Upper Bavaria, Germany", 0, 0, 1, 1]]))];
  assert.equal(search(twice, "munich").length, 1);
});

test("abbreviations, short leading words and U.S. county suffixes", () => {
  const r = parseIndex("u", index([
    [0, "England", "", "United Kingdom", -6, 50, 2, 56],
    [1, "Kent", "", "United Kingdom", 0, 51, 1.5, 51.5],
    [2, "Ukk", "", "Veszprém County, Hungary", 17, 47, 17.1, 47.1],
    [3, "Saint Petersburg", "", "Russia", 29, 59, 31, 61],
    [4, "Cook", "", "Illinois, United States", -88, 41, -87, 42],
    [5, "United States", "", "", -125, 25, -66, 49],
  ]));
  assert.deepEqual(search(r, "uk").map((x) => x.i), [0, 1, 2]);
  assert.deepEqual(search(r, "United Kingdom").map((x) => x.i), [0, 1]);
  assert.deepEqual(search(r, "St Petersburg").map((x) => x.i), [3]);
  assert.deepEqual(search(r, "Cook County").map((x) => x.i), [4]);
  assert.deepEqual(search(r, "USA").map((x) => x.i)[0], 5);
});

test("of two equal names the clearly larger unit comes first", () => {
  const r = parseIndex("t", index([
    [0, "Texas", "", "Missouri, United States", -92, 37, -91.5, 37.5],
    [1, "Texas", "", "United States", -106, 26, -93, 36],
  ]));
  assert.deepEqual(search(r, "texas").map((x) => x.i), [1, 0]);
});
