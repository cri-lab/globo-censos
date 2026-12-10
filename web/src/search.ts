/**
 * Place search (find "my town" by name). Pure module: parsing of `<file>.search.json`
 * (pipeline/build_search_index.py) and ranking of matches; the box itself is in main.ts.
 *
 * Matching ignores case, accents and punctuation ("munchen" finds München, "sao" finds São), on the display name
 * and the official name. Text after a comma narrows by place: "Springfield, Illinois" keeps the Springfields whose
 * context (parent unit, country) contains "illinois". Order: exact name, then whole words of the name, then the
 * start of the name, a word of the name starting with it, the name containing it (whole words before parts of
 * words: "München" finds "München, Landeshauptstadt" before "Münchendorf", "Rome" finds "Province of Rome" before
 * "Romery"); ties go to the region drawn now, the shorter name, the clearly larger unit, then the index order.
 */

export interface SearchRow {
  /** Feature index = tile feature id = index in `<file>.props.json`. */
  i: number;
  name: string;
  /** Official name when it differs from `name` (searched, shown in smaller type). */
  other: string;
  /** Parent unit and country, to tell apart regions with the same name. */
  context: string;
  /** [west, south, east, north] in degrees. */
  bbox: [number, number, number, number];
}

export interface IndexedRow extends SearchRow {
  file: string;
  folded: string;
  foldedOther: string;
  foldedContext: string;
}

type RawRow = [number, string, string, number, number, number, number, number];
export interface IndexFile {
  v: number;
  /** Distinct contexts; each row holds an index into this list. */
  contexts: string[];
  rows: RawRow[];
}

/** Letters that do not decompose into a base letter + accent under NFD. */
const SPECIAL: Record<string, string> = { ß: "ss", ł: "l", đ: "d", ð: "d", ø: "o", æ: "ae", œ: "oe", þ: "th", ı: "i", ħ: "h" };

/** Lower case, without accents, punctuation reduced to single spaces. */
export function fold(s: string): string {
  return s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[ßłđðøæœþıħ]/g, (c) => SPECIAL[c] ?? c)
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim();
}

export function parseIndex(file: string, json: IndexFile): IndexedRow[] {
  if (json.v !== 2) throw new Error(`${file}: unknown search index version ${json.v}`);
  const contexts = json.contexts.map((c) => [c, fold(c)] as const);
  return json.rows.map(([i, name, other, c, w, s, e, n]) => ({
    i, name, other, context: contexts[c][0], bbox: [w, s, e, n], file,
    folded: fold(name), foldedOther: fold(other), foldedContext: contexts[c][1],
  }));
}

/**
 * Lower is better: whole name, whole leading word(s), whole later word(s), start of the name, start of a later word,
 * inside. Whole words come before parts of words: "Rome" finds "Province of Rome" before "Romery".
 */
export function score(name: string, q: string): number {
  if (!name) return -1;
  if (name === q) return 0;
  if (name.startsWith(`${q} `)) return 1;
  if (` ${name} `.includes(` ${q} `)) return 2;
  if (name.startsWith(q)) return 3;
  if (name.includes(` ${q}`)) return 4;
  if (name.includes(q)) return 5;
  return -1;
}

/** Rough size of a row's bounding box (degrees², longitude scaled by latitude), only to order ties. */
function area(r: SearchRow): number {
  const [w, s, e, n] = r.bbox;
  return (e - w) * Math.cos((((s + n) / 2) * Math.PI) / 180) * (n - s);
}

/** Negative when `a` is clearly larger than `b` (four times or more), positive when clearly smaller, else 0. */
function larger(a: SearchRow, b: SearchRow): number {
  const x = area(a), y = area(b);
  return x >= 4 * y ? -1 : y >= 4 * x ? 1 : 0;
}

/** Whole-query abbreviations people type for a country (navigation aids, not names of any region). */
const ABBREVIATIONS: Record<string, string> = {
  uk: "united kingdom", gb: "united kingdom", "great britain": "united kingdom", britain: "united kingdom",
  us: "united states", usa: "united states", "u s": "united states", "u s a": "united states", america: "united states",
};
/** Leading words written short ("St Petersburg", "Ste-Foy"). */
const LEADING: [RegExp, string][] = [[/^st /, "saint "], [/^ste /, "sainte "], [/^mt /, "mount "], [/^ft /, "fort "]];
/** Generic words the index leaves out of U.S. and Canadian unit names ("Cook County" is indexed as "Cook"). */
const TRAILING = / (county|parish|borough|census area|city and borough|municipality|division)$/;

/** Folded spellings of a query: as typed, then the forms above (each is tried; the best match wins). */
export function variants(q: string): string[] {
  const out = [q];
  const add = (v: string) => { if (v && !out.includes(v)) out.push(v); };
  if (ABBREVIATIONS[q]) add(ABBREVIATIONS[q]);
  for (const [re, to] of LEADING) if (re.test(q)) add(q.replace(re, to));
  for (const v of [...out]) if (TRAILING.test(v)) add(v.replace(TRAILING, ""));
  return out;
}

/** Best matches of `query` among `rows`, at most `limit`; `preferred` rows win ties of the same match quality. */
export function search(rows: IndexedRow[], query: string, limit = 8, preferred: (r: IndexedRow) => boolean = () => true): IndexedRow[] {
  const [head, ...rest] = query.split(",");
  const q = fold(head);
  const where = rest.map(fold).filter(Boolean);
  if (!q) return [];
  const qs = variants(q);
  const found: [number, number, IndexedRow][] = [];
  for (const r of rows) {
    if (!where.every((w) => r.foldedContext.includes(w))) continue;
    let s = -1;
    for (const v of qs) {
      for (const t of [score(r.folded, v), score(r.foldedOther, v)]) if (t >= 0 && (s < 0 || t < s)) s = t;
    }
    // A country's name also lists its own parts ("United Kingdom" -> England, Scotland...): after every name match,
    // or before partial names when the query was an abbreviation of that country ("UK" -> England before "Ukk").
    if (s < 0 && qs.some((v) => r.foldedContext === v)) s = qs.indexOf(r.foldedContext) > 0 && ABBREVIATIONS[q] ? 1.5 : 6;
    if (s < 0) continue;
    found.push([s, preferred(r) ? 0 : 1, r]);
  }
  // Ties: drawn now, shorter name, then the larger unit (the state of Texas before Texas County, Missouri).
  // A country's parts go largest first (England, Scotland... before the local authorities).
  const parts = (s: number) => s === 1.5 || s === 6;
  found.sort((x, y) => x[0] - y[0] || x[1] - y[1]
    || (parts(x[0]) ? area(y[2]) - area(x[2]) : x[2].name.length - y[2].name.length || larger(x[2], y[2])));
  // The same place twice (same name and context in two files of a level) is listed once.
  const seen = new Set<string>();
  const out: IndexedRow[] = [];
  for (const [, , r] of found) {
    const key = `${r.folded}|${r.foldedContext}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(r);
    if (out.length === limit) break;
  }
  return out;
}
