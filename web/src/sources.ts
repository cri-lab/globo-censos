/** "Sources & methodology" page: methodology text from i18n/en.json, sources from generated/sources.json. */
import "./sources.css";
import { t, type MessageKey } from "./i18n";
import { DEFAULT_THRESHOLD, FULL_INTENSITY_SHARE } from "./styling";
import { THRESHOLD_MAX, THRESHOLD_MIN, formatPercent } from "./legend";
import sourcesData from "./generated/sources.json" with { type: "json" };
import { fill, linkify, sourceAnchor, sourceLink, variableLabel, type SourceEntry, type SourcesFile } from "./sources-model";
import freshnessData from "./generated/freshness.json" with { type: "json" };
import { MODE_KINDS } from "./modes";
import { countryName, freshnessCell, type FreshnessFile } from "./freshness";
import { supportSection } from "./support";

const sources = sourcesData as SourcesFile;
document.title = `${t("about.title")} · ${t("app.title")}`;

function el<K extends keyof HTMLElementTagNameMap>(tag: K, text?: string, cls?: string): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function richText(parent: HTMLElement, text: string): void {
  for (const part of linkify(text)) {
    if (part.href) {
      const a = el("a", part.text);
      a.href = part.href;
      a.rel = "noopener noreferrer";
      parent.append(a);
    } else {
      parent.append(part.text);
    }
  }
}

function section(id: string, heading: MessageKey, body: string): HTMLElement {
  const s = el("section");
  s.setAttribute("aria-labelledby", id);
  const h = el("h2", t(heading));
  h.id = id;
  s.append(h, el("p", body));
  return s;
}

function field(dl: HTMLDListElement, label: MessageKey, value: string | Node | undefined): void {
  dl.append(el("dt", t(label)));
  const dd = el("dd");
  if (value === undefined || value === "") dd.textContent = t("about.missing");
  else if (typeof value === "string") richText(dd, value);
  else dd.append(value);
  dl.append(dd);
}

function sourceCard(entry: SourceEntry): HTMLElement {
  const card = el("article", undefined, "source");
  card.id = sourceAnchor(entry.source_id);
  card.append(el("h3", entry.title));
  const dl = el("dl");
  if (entry.variables) field(dl, "about.field.variables", entry.variables.map(variableLabel).join(", "));
  if (entry.levels) field(dl, "about.field.levels", entry.levels.join(", "));
  if (entry.years) field(dl, "about.field.years", entry.years.join(", "));
  if (entry.boundary_versions) field(dl, "about.field.boundaries", entry.boundary_versions.join(", "));
  field(dl, "about.field.reference", entry.reference);
  field(dl, "about.field.downloaded", entry.downloaded);
  field(dl, "about.field.licence", entry.licence);
  const link = sourceLink(entry);
  if (link) field(dl, "about.field.link", link);
  if (entry.raw_versioned !== undefined) {
    field(dl, "about.field.raw", t(entry.raw_versioned ? "about.raw.yes" : "about.raw.no"));
  }
  const code = el("code", entry.source_id);
  field(dl, "about.field.id", code);
  card.append(dl);
  return card;
}

function sourceList(id: string, heading: MessageKey, help: MessageKey, entries: SourceEntry[]): HTMLElement {
  const s = section(id, heading, t(help));
  s.append(el("p", fill(t("about.count"), { n: String(entries.length) }), "count"));
  for (const entry of entries) s.append(sourceCard(entry));
  return s;
}

/** F1 (Q58.2): year and kind of source of each mode's main variable, per country (generated/freshness.json). */
function freshnessTable(): HTMLElement {
  const s = section("freshness-h", "about.freshness.heading", t("about.freshness.help"));
  const wrap = el("div", undefined, "table-wrap");
  const table = el("table", undefined, "freshness");
  const head = el("tr");
  head.append(el("th", t("about.freshness.country")), ...MODE_KINDS.map((k) => el("th", t(`kind.${k}` as MessageKey))));
  table.append(el("thead"));
  table.tHead!.append(head);
  const body = el("tbody");
  const countries = (freshnessData as FreshnessFile).countries;
  const rows = Object.keys(countries).map((code) => [code, countryName(code)] as const)
    .sort((a, b) => a[1].localeCompare(b[1], "en"));
  for (const [code, name] of rows) {
    const tr = el("tr");
    tr.append(el("th", name));
    for (const kind of MODE_KINDS) {
      const td = el("td");
      const entries = countries[code][kind] ?? [];
      if (entries.length === 0) td.textContent = t("about.freshness.none");
      entries.forEach((e, i) => {
        if (i) td.append(el("br"));
        const a = el("a", freshnessCell(e));
        a.href = `#${sourceAnchor(e.source_id)}`;
        a.title = `${variableLabel(e.variable)} · ${e.levels}`;
        td.append(a);
      });
      tr.append(td);
    }
    body.append(tr);
  }
  table.append(body);
  wrap.append(table);
  s.append(wrap);
  return s;
}

/** U3: for each mode, the covered countries with no official data for it on the map (generated/freshness.json),
 *  with a short explanation of why such gaps exist (many censuses do not ask the question). */
function gapsSection(): HTMLElement {
  const s = section("gaps-h", "about.gaps.heading", t("about.gaps.body"));
  const countries = (freshnessData as FreshnessFile).countries;
  const dl = el("dl", undefined, "gaps");
  for (const kind of MODE_KINDS) {
    const missing = Object.keys(countries).filter((code) => (countries[code][kind] ?? []).length === 0)
      .map(countryName).sort((a, b) => a.localeCompare(b, "en"));
    dl.append(el("dt", t(`kind.${kind}` as MessageKey)),
      el("dd", missing.length ? missing.join(", ") : t("about.gaps.none")));
  }
  s.append(dl);
  return s;
}

const main = document.getElementById("page")!;
const header = el("header");
const back = el("a", t("nav.map"), "back");
back.href = "./";
// Work-in-progress notice, as on the map page: fixed in the top-right corner on wide screens, at the right of
// the back link's row where the text column reaches that corner (sources.css).
const wip = el("span", t("wip.badge"), "wip-badge");
wip.title = t("wip.help");
wip.setAttribute("role", "note");
const headRow = el("div", undefined, "head-row");
headRow.append(back, wip);
header.append(headRow, el("h1", t("about.title")), el("p", t("about.intro"), "intro"));

const pct = (x: number) => formatPercent(x);
main.append(
  header,
  section("modes-h", "about.modes.heading", t("about.modes.body")),
  section("colours-h", "about.colours.heading", fill(t("about.colours.body"), {
    threshold: pct(DEFAULT_THRESHOLD),
    min: pct(THRESHOLD_MIN),
    max: pct(THRESHOLD_MAX),
    full: pct(FULL_INTENSITY_SHARE),
  })),
  section("levels-h", "about.levels.heading", t("about.levels.body")),
  section("years-h", "about.years.heading", t("about.years.body")),
  freshnessTable(),
  gapsSection(),
  section("categories-h", "about.categories.heading", t("about.categories.body")),
  section("dual-h", "about.dual.heading", t("about.dual.body")),
  section("updates-h", "about.updates.heading", t("about.updates.body")),
  sourceList("sources-h", "about.sources.heading", "about.sources.help", sources.data_sources),
  sourceList("reference-h", "about.reference.heading", "about.reference.help", sources.reference_sources),
);
const support = supportSection(); // only when web/src/support.json has a donation page
if (support) header.after(support); // right under the introduction, before the methodology
