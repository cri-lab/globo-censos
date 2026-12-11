import { Map as MapLibreMap, Marker, Popup, addProtocol, setWorkerUrl, type ExpressionSpecification, type FilterSpecification, type MapGeoJSONFeature, type MapMouseEvent, type StyleSpecification } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
// Vite does not know on its own where the MapLibre worker ends up after the build (the
// URL MapLibre computes at runtime points to the wrong chunk and the browser receives
// index.html instead -> "Worker failed to load"). Importing it with `?url` makes Vite
// bundle it as its own asset with a real URL.
import maplibreWorkerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import { Protocol } from "pmtiles";
import "./style.css";
import { t, tMaybe, type MessageKey } from "./i18n";
import { DEFAULT_THRESHOLD, type ModePayload } from "./styling";
import { SHORTCUT_HELP, isTyping, shortcutFor, steppedYear, type ShortcutAction } from "./shortcuts";
import { compositionSegments, formatShare, panelModel, sharesOfPopulation, yearTrack, type PanelModel } from "./panel";
import { sourceKind, tooltipModel, type TooltipRow } from "./tooltip";
import { dataConfig, devAgeUnitsUrl, devGeojsonUrl, devModeUrl, devPropsUrl, devSearchUrl, devTilesUrl } from "./data-urls";
import { fold, parseIndex, search, variants as queryVariants, type IndexedRow } from "./search";
import { readState, writeState, type ViewState } from "./urlstate";
import { CLASSIFICATION_KEYS, MODE_GROUPS, MODE_KINDS, groupOfKind, paintFor, parsePayload, type MapMode } from "./modes";
import { candidateKeys, kindKeys } from "./unified";
import { familiesFor } from "./palette";
import { AREAS } from "./areas";
import {
  COVERED_BOUNDS,
  INITIAL_VIEW,
  SMALL_SCREEN_VIEW,
  WORLD_LEVELS,
  defaultWorldLevel,
  NEWEST_TIE_ORDER,
  layersFor,
  worldModes,
  type LayerSpec,
  type WorldLevel,
  type WorldMode,
} from "./world";
import { categoryLabel, modeVariable } from "./categories";
import { FOCUS_ZERO, focusColor, groupPublishedBy, groupShare, loadGroupIndex, searchGroups, type GroupEntry } from "./groups";
import { notesFor } from "./source-notes";
import { territoryChange } from "./territory-notes.ts";
import { versionFor } from "./versions";
import { dataGroup, resolveKeys } from "./unified";
import { continentalAppliesTo, homeContinentOf, isContinental, regroup, setContinental } from "./regroup";
import { START_YEAR, STALE_YEARS, ageLevel, coverageByYear, currentAllowed, drawableAt, payloadAsOf, regionYears, classPeriods, sliderRange, type CoverageYear } from "./timeline";
import { pickNewestLevels } from "./newest";
import { ageMarks, unitKey, type AgeUnitsFile } from "./agemarks";
import { AgeMarkLayers } from "./agemarks-map";
import { EMPTY_PAINT, PayloadCache, decodeHistory, decodeMode, type EncodedHistory, propsFromColumns, stateChanges, tileLayerExpressions, type EncodedMode, type FeaturePaint, type PropsFile } from "./devdata";
import { detectSoftwareRendering } from "./gpu";
import { OUTLINE_MINZOOM, SELECTED_OUTLINE, countryBorderPaint, regionOutlinePaint, worldOutlinePaint } from "./outline";
import sourcesData from "./generated/sources.json" with { type: "json" };
import { sourceAnchor, type SourcesFile } from "./sources-model";
import { nativeSpec, restLabel, wholePopulationPayload } from "./nonnative";
import { BASEMAP, BASEMAP_GROUPS, RELIEF_LAYER, addBasemapDepth, addBasemapLabels, addBasemapOver, addBasemapUnder, setBasemapGroupVisible, type BasemapGroup } from "./basemap";
import { LEGEND_SAMPLE, NATION_FAMILY_LABEL, colorFor, homeNationColor, nationName, nationsWithColors } from "./palette";
import {
  NODATA_BASE_COLOR,
  NODATA_HATCH_COLOR,
  NODATA_HATCH_LEVEL,
  NODATA_PATTERN_ID,
  NOT_COVERED_BASE_COLOR,
  NOT_COVERED_PATTERN_ID,
  drawHatch,
  PATTERN_RATIO,
  drawNoDataHatch,
  drawNotCoveredHatch,
} from "./hatch";
import { THRESHOLD_MAX, THRESHOLD_MIN, THRESHOLD_STEP, clampThreshold, formatPercent, hatchSteps } from "./legend";
import { icon, type IconName } from "./icons";
import { groupByKind, sheetAfterDrag, type SheetState } from "./ui";
import { supportLink } from "./support";
import { formatYearSpan, yearSpan } from "./years";
import { formatCount, populationFor, populationOf, populationShort, populationWhen } from "./population";
import type { ModeKind } from "./modes";

document.title = t("app.title");
setWorkerUrl(maplibreWorkerUrl);

// R7 layout (Zoom Earth style): full-screen map with floating translucent panels —
// top bar (title, current mode, detail level), left rail of variable types with a flyout of
// their modes, collapsible legend card at the bottom left, and a region panel that slides in
// from the right (a bottom sheet on small screens). Theme tokens live at the top of style.css.
const mapBox = document.getElementById("map")!;
const topBar = document.getElementById("topbar")!;
const modesBox = document.getElementById("modes")!;
const legendCard = document.getElementById("legend-card")!;
const detailBox = document.getElementById("detail")!;
const timelineBox = document.createElement("section");
timelineBox.id = "timeline";
mapBox.setAttribute("aria-label", t("a11y.map"));
modesBox.setAttribute("aria-label", t("a11y.controls"));
legendCard.setAttribute("aria-label", t("legend.heading"));
detailBox.setAttribute("aria-label", t("a11y.detail"));
detailBox.tabIndex = -1;

const SMALL_SCREEN = window.matchMedia("(max-width: 640px)");
const NO_HOVER = window.matchMedia("(hover: none)");

/** Element creation helper: tag, optional text and class. */
function el<K extends keyof HTMLElementTagNameMap>(tag: K, text?: string, cls?: string): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

/** An icon-only button with an accessible name (and the same text as hover hint). */
/**
 * Notice when the browser draws WebGL without the graphics card (gpu.ts): the map is then slow whatever the page
 * does, and the visitor can fix it in the browser settings. Dismissing it is remembered in this browser only.
 */
const SOFTWARE_NOTICE_KEY = "orbis.softwareNoticeDismissed";
function showSoftwareNotice(): void {
  try {
    if (localStorage.getItem(SOFTWARE_NOTICE_KEY) === "1") return;
  } catch {
    // storage blocked: show it
  }
  if (!detectSoftwareRendering()) return;
  const box = el("div", undefined, "sw-notice glass");
  box.setAttribute("role", "status");
  const text = el("div");
  text.append(el("strong", t("notice.software.title")), el("p", t("notice.software.body")));
  const close = iconButton("close", t("notice.dismiss"), "icon-btn");
  close.addEventListener("click", () => {
    box.remove();
    try {
      localStorage.setItem(SOFTWARE_NOTICE_KEY, "1");
    } catch {
      // not remembered: it shows again next time
    }
  });
  box.append(text, close);
  document.body.append(box);
}

function iconButton(name: IconName, label: string, cls: string): HTMLButtonElement {
  const b = el("button", undefined, cls);
  b.type = "button";
  b.setAttribute("aria-label", label);
  b.title = label;
  b.append(icon(name, 18));
  return b;
}

// Region panel: closed / peek / full ("peek" and "full" differ only in the bottom sheet).
let sheetState: SheetState = "closed";
function setSheet(state: SheetState): void {
  sheetState = state;
  detailBox.dataset.state = state;
  detailBox.inert = state === "closed";
  detailBox.setAttribute("aria-hidden", String(state === "closed"));
  // The legend gives way to the panel (it widened under it on mid-size windows); after the module has loaded.
  requestAnimationFrame(() => fitLegend());
}
setSheet("closed");

// Element focused before the detail panel opened, to return focus when it closes.
let focusBeforeDetail: HTMLElement | null = null;
function closeDetail(): void {
  if (sheetState === "closed") return;
  selected = markFeature(selected, null, "sel");
  placePin?.remove();
  placePin = null;
  openRegion = undefined;
  syncUrl();
  setSheet("closed");
  focusBeforeDetail?.focus();
  focusBeforeDetail = null;
}
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (helpDialog?.open) return;
  if (sheetState !== "closed") closeDetail();
  else if (openKind) setFlyout(null);
  else if (legendPinned) setLegendHighlight(null);
});

// pmtiles:// protocol so MapLibre can read the .pmtiles files generated by
// pipeline/build_tiles.py directly (no tile server).
const protocol = new Protocol();
addProtocol("pmtiles", protocol.tile);

// Until a real PMTiles exists (Docker/tippecanoe, see PROGRESS.md) the data comes from a
// development GeoJSON built by pipeline/build_dev_geojson.py (git-ignored).
// R4: one Mercator world map. The world background (Natural Earth admin-0: "not covered" and covered
// countries without a data layer yet) sits below one source per drawn (area, level) layer.
const WORLD_SOURCE = "world";
const WORLD_FILE = "world_admin0";
// Lakes (Natural Earth 1:10m + Europe / North America supplements) drawn as water above every region: census
// divisions, NUTS regions and counties include inland water (2026-11-28, user report: Canada's lakes missing).
const LAKES_SOURCE = "lakes";
const LAKES_FILE = "world_lakes";
const LAKES_LAYER = "lakes-fill";
// Water (user request 2026-11-29: "make the lakes and the oceans have a certain blue tone"): a deep sea blue, lakes a
// shade lighter as on painted maps. Design decision, easy to change (also --ocean in style.css and sources.css).
const WATER_COLOR = "#1d3f62";
const LAKE_COLOR = "#28537c";
// Country borders (world_borders, pipeline/build_dev_geojson.py): land borders of every covered country.
const BORDERS_SOURCE = "borders";
const BORDERS_FILE = "world_borders";
/** Source layer of the level tiles (pipeline/build_dev_tiles.py). */
const TILE_LAYER = "regions";
// Data locations (data-urls.ts). DATA.tilesBase (VITE_TILES_URL) is set in deployment builds; the
// switch from the development GeoJSON to those PMTiles is the pending Phase 4 tiles task.
const DATA = dataConfig(import.meta.env);

const style: StyleSpecification = {
  version: 8,
  projection: { type: "mercator" },
  glyphs: BASEMAP.glyphs,
  sources: {},
  layers: [{ id: "background", type: "background", paint: { "background-color": WATER_COLOR } }],
};

const startView = SMALL_SCREEN.matches ? SMALL_SCREEN_VIEW : INITIAL_VIEW;
// A link with its own position (MapLibre hash "map") keeps it; otherwise wider screens fit the covered area.
const LINKED_POSITION = /(?:^#|&)map=/.test(location.hash);
const map = new MapLibreMap({
  container: "map", style, center: startView.center, zoom: startView.zoom, minZoom: 0,
  attributionControl: { compact: true }, // the basemap credits (basemap.ts) stay one click away
  hash: "map", // position in the address bar (urlstate.ts keeps the other view parameters beside it)
  // Right/ctrl drag tilts and rotates the map (MapLibre defaults, kept on by user request 2026-12-10); the Home
  // button (frameDefaultView) brings it back flat and north up.
});

// Default framing: the covered area clear of the top bar and the mode rail (their sizes before they are built:
// style.css); small screens use their fixed start view.
const DEFAULT_FRAME_PADDING = { top: 72, bottom: 16, left: 248, right: 16 };
function frameDefaultView(animate: boolean): void {
  if (SMALL_SCREEN.matches) {
    map.flyTo({ center: startView.center, zoom: startView.zoom, bearing: 0, pitch: 0, animate });
  } else {
    map.fitBounds(COVERED_BOUNDS, { padding: DEFAULT_FRAME_PADDING, bearing: 0, pitch: 0, animate, duration: 900 });
  }
}
if (!LINKED_POSITION && !SMALL_SCREEN.matches) frameDefaultView(false);

const MODES: WorldMode[] = worldModes();
let currentLevel: WorldLevel = defaultWorldLevel();
// First listed mode: Eurostat country of birth (Europe), with the U.S./Canada/UK birthplace modes beside it.
// One map mode per variable (Q47): the mode is a kind; `variants` holds the variable picked inside it
// (null = each country's main variable, unified-modes.json).
let currentKind: ModeKind = MODE_KINDS[0];
const variants: Partial<Record<ModeKind, string | null>> = {};
const currentVariant = (): string | null => variants[currentKind] ?? null;
// A shared or bookmarked link reopens its view: mode, variant, level and open region (urlstate.ts).
const DEFAULT_VIEW = { mode: MODE_KINDS[0], level: currentLevel.id };
const VALID_VIEW = {
  modes: MODE_KINDS,
  variants: (kind: string) => MODES.filter((m) => m.kind === kind).map((m) => m.key),
  levels: WORLD_LEVELS.map((l) => l.id),
};
const linkedView: ViewState = readState(location.hash, VALID_VIEW);
if (linkedView.mode) {
  currentKind = linkedView.mode as ModeKind;
  if (linkedView.variant) variants[currentKind] = linkedView.variant;
}
if (linkedView.level) currentLevel = WORLD_LEVELS.find((l) => l.id === linkedView.level) ?? currentLevel;
/** Region whose panel is open, for the address bar. */
let openRegion: ViewState["region"];
/** Timeline (Q84): whether its bar is open, and the year picked (null = newest figures, the right end). */
let timelineOpen = linkedView.year !== undefined;
let asOf: number | null = typeof linkedView.year === "number" ? linkedView.year : null;
function syncUrl(): void {
  const year = timelineOpen ? asOf ?? "latest" : undefined;
  const hash = writeState(location.hash, { mode: currentKind, variant: currentVariant() ?? undefined, level: currentLevel.id, region: openRegion, year }, DEFAULT_VIEW);
  if (hash !== location.hash) history.replaceState(history.state, "", `${location.pathname}${location.search}${hash}`);
}
let threshold = DEFAULT_THRESHOLD;
/**
 * A loaded level (R6): version info and the properties of every feature (`<file>.props.json`, feature i = tile
 * feature id i); the geometry is drawn from `<file>.pmtiles` and the breakdowns are fetched per mode.
 */
interface LoadedCollection {
  file: string;
  /** Overlapping boundary versions (European NUTS: 2021 for Eurostat, 2024 national); see versions.ts. */
  meta: { default_version?: string; mode_versions?: Record<string, string>; features: [] };
  split: { payloads: Record<string, unknown>[] };
  cache: PayloadCache;
  /** Modes with a breakdown file, and the ones already fetched into `split.payloads`. */
  modes: Set<string>;
  loadedModes: Map<string, Promise<void>>;
  /** Timeline (Q84): modes with older years, the ones fetched, and per mode the older payloads of each feature. */
  historyModes: Set<string>;
  loadedHistory: Map<string, Promise<void>>;
  history: Map<string, (ModePayload[] | undefined)[]>;
}
/** Level properties per file stem, loaded once and kept (switching back is instant). */
const collections = new Map<string, Promise<LoadedCollection>>();
function loadCollection(file: string): Promise<LoadedCollection> {
  let p = collections.get(file);
  if (!p) {
    p = fetch(devPropsUrl(file, DATA))
      .then((r) => r.json() as Promise<PropsFile>)
      .then((col) => ({
        file,
        meta: { default_version: col.default_version, mode_versions: col.mode_versions, features: [] as [] },
        split: { payloads: propsFromColumns(col) },
        cache: new PayloadCache(),
        modes: new Set(col.modes ?? []),
        loadedModes: new Map(),
        historyModes: new Set(col.history ?? []),
        loadedHistory: new Map(),
        history: new Map(),
      }));
    collections.set(file, p);
  }
  return p;
}

// Country of the single-country collections, whose features carry no `country` property (file name prefix).
const COLLECTION_COUNTRY: Record<string, string> = { us: "US", canada: "CA", uk: "GB" };

/** Country code of a feature (region-code prefix such as "EL"), for the merged born-in-the-country category. */
function countryOfProps(props: Record<string, unknown> | undefined, file?: string): string | null {
  if (props && typeof props.country === "string") return props.country;
  return (file && COLLECTION_COUNTRY[file.split("_")[0]]) ?? null;
}

/** Fetch one mode's breakdowns of a collection (once) into its payloads, before painting that mode. */
function ensureMode(col: LoadedCollection, key: string): Promise<void> {
  if (!col.modes.has(key)) return Promise.resolve();
  let p = col.loadedModes.get(key);
  if (!p) {
    p = fetch(devModeUrl(col.file, key, DATA))
      .then((r) => r.json() as Promise<EncodedMode>)
      .then((enc) => {
        decodeMode(enc).forEach((payload, i) => {
          if (payload) col.split.payloads[i][key] = regroup(payload, key, countryOfProps(col.split.payloads[i], col.file));
        });
      });
    col.loadedModes.set(key, p);
  }
  return p;
}
/** Fetch one mode's older years of a collection (once), for the timeline. */
function ensureHistory(col: LoadedCollection, key: string): Promise<void> {
  if (!col.historyModes.has(key)) return Promise.resolve();
  let p = col.loadedHistory.get(key);
  if (!p) {
    p = fetch(devModeUrl(col.file, `${key}.history`, DATA))
      .then((r) => r.json() as Promise<EncodedHistory>)
      .then((enc) => void col.history.set(key, decodeHistory(enc).map((list, i) =>
        list?.map((p) => regroup(p, key, countryOfProps(col.split.payloads[i], col.file)) as ModePayload))));
    col.loadedHistory.set(key, p);
  }
  return p;
}

/**
 * Breakdown of feature i for a mode at the timeline year: its newest figures up to that year, else (start of the
 * timeline) its earliest figures up to LATER_CENSUS_CUTOFF, else today's.
 */
function payloadAt(col: LoadedCollection, i: number, key: string): ModePayload | null {
  const current = col.cache.get(i, key, col.split.payloads[i][key]);
  return asOf === null ? current : payloadAsOf(current, col.history.get(key)?.[i], asOf);
}

/** Feature properties with a mode's breakdown at the timeline year (tooltip and panel read them). */
function propsAt(col: LoadedCollection, i: number, key: string | null): Record<string, unknown> {
  const props = col.split.payloads[i];
  if (key === null || asOf === null || !col.history.has(key)) return props;
  return { ...props, [key]: payloadAt(col, i, key) };
}

/** A layer on the map: MapLibre source id (also the prefix of its layer ids), spec, data and the paint the worker holds. */
interface DrawnLayer {
  id: string;
  spec: LayerSpec;
  data: LoadedCollection;
  state: FeaturePaint[];
  /** Mode key drawn by each feature in the current mode (null = not drawn), see unified.ts. */
  keys: (string | null)[];
  /** Reference year drawn by each feature in the current mode (null = not drawn or no data), F1. */
  years?: (number | null)[];
  /**
   * Timeline: features whose drawn key has figures only after the timeline year (drawn as "no data yet"), except the
   * nearest later census of the start-of-timeline fallback (timeline.ts LATER_CENSUS_CUTOFF), which is drawn.
   */
  future?: boolean[];
  /** Signature of the hatch layer's filter and pattern expressions. */
  hatchSig?: string;
  /** Features that have a feature-state entry in the fill / hatch source (see applyPaint). */
  stateSet?: { fill: Uint8Array; hatch: Uint8Array };
  /** Whether its sources and layers are on the map (only while it draws at least one feature, see syncLayer). */
  onMap?: boolean;
}
// R6 measurements: with ?perf in the URL, timings go to the console and window.measureFps() is available.
const PERF = new URLSearchParams(location.search).has("perf");
if (PERF) (window as unknown as { perfMap: MapLibreMap }).perfMap = map;
const SOURCE_TITLES = new Map((sourcesData as SourcesFile).data_sources.map((s) => [s.source_id, s.title]));
let drawn: DrawnLayer[] = [];
if (PERF) (window as unknown as { perfDrawn: () => DrawnLayer[] }).perfDrawn = () => drawn;
const registered = new Set<string>();

function ensurePattern(id: string, color: string, level: number): void {
  if (registered.has(id) || map.hasImage(id)) return;
  map.addImage(id, drawHatch(color, level), { pixelRatio: PATTERN_RATIO });
  registered.add(id);
}

/** A tiled feature outlined through feature-state (outline.ts): the region whose panel is open, the hovered one. */
type Marked = { source: string; id: number } | null;
let selected: Marked = null;
let hovered: Marked = null;
/** Hides the hover tooltip (set once the map loads): a redraw would otherwise leave it showing the old figures. */
let hideTooltip: () => void = () => {};
function markFeature(prev: Marked, next: Marked, key: "sel" | "hover"): Marked {
  if (prev && next && prev.source === next.source && prev.id === next.id) return prev;
  if (key === "sel") {
    if (prev && map.getLayer(`${prev.source}-mark`)) map.setFilter(`${prev.source}-mark`, ["==", ["id"], -1]);
    if (next && map.getLayer(`${next.source}-mark`)) {
      map.setFilter(`${next.source}-mark`, ["==", ["id"], next.id]);
      map.moveLayer(`${next.source}-mark`);
    }
  }
  if (prev && map.getSource(prev.source)) map.setFeatureState({ source: prev.source, sourceLayer: TILE_LAYER, id: prev.id }, { [key]: false });
  if (next) {
    map.setFeatureState({ source: next.source, sourceLayer: TILE_LAYER, id: next.id }, { [key]: true });
    // The outlines of finer levels drawn above would cover the selected region's light outline on shared borders:
    // bring its level's outline layer to the top (draw order only, the tiles are not parsed again). The hover
    // outline does not move layers, so it never covers the selection.
    // (getLayersOrder: ids only; getStyle() would serialize the whole style on every click.)
    if (key === "sel" && map.getLayersOrder().at(-1) !== `${next.source}-outline`) map.moveLayer(`${next.source}-outline`);
  }
  return next;
}

const HATCH_OPACITY: ExpressionSpecification = ["number", ["coalesce", ["feature-state", "hatchOpacity"], 0]];

/** Official region code of a feature (partly-native categories are looked up by it in the non-native view). */
function regionIdOf(props: Record<string, unknown>): string | undefined {
  return typeof props.region_id === "string" ? props.region_id : undefined;
}

/** Mode key and reference year drawn by every feature of one layer in the current mode (d.keys, d.years). */
function resolveLayer(d: DrawnLayer): void {
  const { payloads } = d.data.split;
  const payloadOf = (key: string, i: number) => payloadAt(d.data, i, key);
  d.keys = resolveKeys({
    props: payloads,
    keys: candidateKeys(currentKind, d.spec.area, currentVariant()),
    // Today's view never draws figures older than FIRST_CURRENT_YEAR (they are kept for the timeline).
    hasData: (key, i) => {
      const p = payloadOf(key, i);
      return !!p && !p.nodata && currentAllowed(typeof p.year === "number" ? p.year : null, asOf);
    },
    hasPayload: (key, i) => payloadOf(key, i) !== null,
    versionOf: (key) => versionFor(d.data.meta, key),
    asOf,
    yearOf: (key, i) => {
      const p = payloadOf(key, i);
      return p && typeof p.year === "number" ? p.year : null;
    },
    priorityFirst: currentVariant() !== null,
  });
  d.future = d.keys.map(() => false);
  d.years = d.keys.map((key, i) => {
    const payload = key === null ? null : payloadOf(key, i);
    const year = payload && !payload.nodata && typeof payload.year === "number" ? payload.year : null;
    if (year !== null && (!drawableAt(year, asOf) || !currentAllowed(year, asOf))) {
      d.future![i] = true;
      return null;
    }
    return year;
  });
}

/**
 * Message of a region drawn as "no data" for its figures' year: published after the timeline year, or (today's view)
 * older than FIRST_CURRENT_YEAR and shown only in the timeline.
 */
function notYetText(year: unknown, later: MessageKey, older: MessageKey): string {
  return asOf === null
    ? t(older).replace("{year}", typeof year === "number" ? String(year) : "")
    : t(later).replace("{year}", String(asOf));
}

/** Reference year of the data age colours (user decision 2026-12-07): the timeline year, else the current year. */
const CURRENT_YEAR = new Date().getFullYear();
function ageRef(): number {
  return timelineOpen && asOf !== null ? asOf : CURRENT_YEAR;
}

/** Country code of every feature of a collection, built once (newest.ts caches its group keys by this array). */
const COUNTRIES = new WeakMap<LoadedCollection, (string | null)[]>();
function countriesOf(data: LoadedCollection): (string | null)[] {
  let c = COUNTRIES.get(data);
  if (!c) COUNTRIES.set(data, (c = data.split.payloads.map((p) => (typeof p.country === "string" ? p.country : null))));
  return c;
}

/** Official code of every feature of a collection, built once. */
const REGION_IDS = new WeakMap<LoadedCollection, (string | undefined)[]>();
function regionIdsOf(data: LoadedCollection): (string | undefined)[] {
  let r = REGION_IDS.get(data);
  if (!r) REGION_IDS.set(data, (r = data.split.payloads.map((p) => regionIdOf(p))));
  return r;
}

/**
 * Resolve every drawn layer; in the "Newest data" level (F3) keep each country only at the level with
 * its newest figures in the current mode (newest.ts), the other levels of that country are not drawn.
 */
function resolveAll(): void {
  for (const d of drawn) resolveLayer(d);
  if (!currentLevel.newest) {
    hideCoveredAlways();
    hideEmptyUpperLayers();
    return;
  }
  const { keep } = pickNewestLevels(
    drawn.map((d) => ({
      area: d.spec.area,
      levelId: d.spec.level.id,
      countries: countriesOf(d.data),
      keys: d.keys,
      years: d.years ?? [],
      regionIds: regionIdsOf(d.data),
    })),
    NEWEST_TIE_ORDER,
  );
  drawn.forEach((d, j) => {
    d.keys = d.keys.map((k, i) => (keep[j][i] ? k : null));
    d.years = (d.years ?? []).map((y, i) => (keep[j][i] ? y : null));
    d.future = (d.future ?? []).map((f, i) => keep[j][i] && f);
  });
}

/**
 * The first-level regions drawn under every Detail option (GeoLevel `always`: Russian subjects, Belarus oblasts...)
 * are never drawn where another layer of the same area has a unit for their whole country (user requests 2026-12-07
 * and 2026-12-10: at the Countries level Russia, Belarus and Ukraine are one country each, never their subjects or
 * oblasts, in every mode). Where that country unit has no figures for the mode or year it is drawn as "no data".
 */
function hideCoveredAlways(): void {
  for (const d of drawn) {
    if (!d.spec.level.always) continue;
    const own = new Set(countriesOf(d.data).filter((c): c is string => !!c));
    const whole = new Set<string>();
    const fallback = candidateKeys(currentKind, d.spec.area, currentVariant())[0] ?? null;
    for (const o of drawn) {
      if (o === d || o.spec.area !== d.spec.area || o.spec.level.always) continue;
      countriesOf(o.data).forEach((c, i) => {
        if (!c || !own.has(c)) return;
        whole.add(c);
        // A country unit without figures for the mode (no payload: left undrawn by resolveKeys) shows as "no data".
        if (o.keys[i] === null && fallback !== null) o.keys[i] = fallback;
      });
    }
    if (!whole.size) continue;
    countriesOf(d.data).forEach((c, i) => {
      if (c && whole.has(c)) {
        d.keys[i] = null;
        if (d.years) d.years[i] = null;
        if (d.future) d.future[i] = false;
      }
    });
  }
}

/**
 * Levels drawn on top of each other (Europe's municipalities over NUTS 3, world.ts): a country with no figures at all
 * in an upper layer for the current mode (Czechia's and Hungary's municipalities in Country of birth) is not drawn
 * there, so its figures of the layer below show instead of being covered by "no data".
 */
function hideEmptyUpperLayers(): void {
  drawn.forEach((d, j) => {
    if (d.spec.level.always) return;
    const below = new Set<string>();
    for (const o of drawn.slice(0, j)) {
      if (o.spec.area !== d.spec.area) continue;
      countriesOf(o.data).forEach((c, i) => {
        if (c && o.keys[i] !== null && ((o.years?.[i] ?? null) !== null || o.future?.[i])) below.add(c);
      });
    }
    if (!below.size) return;
    const here = new Set<string>();
    countriesOf(d.data).forEach((c, i) => {
      if (c && d.keys[i] !== null && ((d.years?.[i] ?? null) !== null || d.future?.[i])) here.add(c);
    });
    countriesOf(d.data).forEach((c, i) => {
      if (c && below.has(c) && !here.has(c)) d.keys[i] = null;
    });
  });
}

/** Paint of every feature of one resolved layer for the current mode and threshold. */
/**
 * Group view (groups.ts): after a group is picked in the search box, each region is painted by that group's share in
 * the current mode instead of by its majority. Cleared by picking a mode or variant, or the legend's button.
 */
let focus: { kind: ModeKind; label: string; group: GroupEntry; color: string; max: number } | null = null;
/** Per layer and feature: the group's share and colour (undefined = not drawn or no data; null = not published). */
let focusShares: ({ share: number; color: string } | null | undefined)[][] = [];

function computeFocus(): void {
  focusShares = [];
  if (!focus || focus.kind !== currentKind) return;
  const f = focus;
  let max = 0;
  let color = "";
  focusShares = drawn.map((d) => {
    const { payloads } = d.data.split;
    return d.keys.map((key, i) => {
      if (key === null) return undefined;
      const raw = payloadAt(d.data, i, key);
      const p = parsePayload(wholePopulationPayload(raw, key, populationFor(payloads[i], parsePayload(raw))?.value));
      if (!p || p.nodata || !p.cats) return undefined;
      const variable = modeVariable(key);
      const g = groupShare(p.cats as [string, number, number | null][], (c) => categoryLabel(p.source_id, variable, c), f.label,
        groupPublishedBy(f.group, p.source_id, variable));
      if (!g) return null;
      const c = g.category ? colorFor(key, g.category, p.source_id, regionIdOf(payloads[i])) : "";
      if (g.share > max) max = g.share;
      if (c && !color) color = c;
      return { share: g.share, color: c };
    });
  });
  f.max = max;
  f.color = color || f.color;
}

function paintLayer(d: DrawnLayer): FeaturePaint[] {
  const shares = focus && focus.kind === currentKind ? focusShares[drawn.indexOf(d)] : undefined;
  if (shares) {
    return d.keys.map((key, i) => {
      if (key === null) return { ...EMPTY_PAINT };
      const s = shares[i];
      if (!s) return { fill: NODATA_BASE_COLOR, pattern: NODATA_PATTERN_ID, hatchOpacity: 1, v: 1 };
      return { fill: focusColor(focus!.color, s.share, focus!.max), pattern: "", hatchOpacity: 0, v: 1 };
    });
  }
  const { payloads } = d.data.split;
  const payloadOf = (key: string, i: number) => payloadAt(d.data, i, key);
  // An area with no variable at all in this mode (the United States and Canada in Elections) is "no data", not left
  // transparent over the sea colour (user report 2026-12-10). Painted once, on the area's first drawn layer.
  const areaWithout = kindKeys(currentKind, d.spec.area).length === 0 && drawn.find((o) => o.spec.area === d.spec.area) === d;
  return d.keys.map((key, i) => {
    if (key === null && areaWithout) return { fill: NODATA_BASE_COLOR, pattern: NODATA_PATTERN_ID, hatchOpacity: 1, v: 1 };
    if (key === null) return { ...EMPTY_PAINT };
    if (d.future?.[i]) return { fill: NODATA_BASE_COLOR, pattern: NODATA_PATTERN_ID, hatchOpacity: 1, v: 1 };
    // Whole population (user decision 2026-11-29): foreign-only tables ranked over the region's total population.
    const rawPayload = payloadOf(key, i);
    const payload = wholePopulationPayload(rawPayload, key, populationFor(payloads[i], parsePayload(rawPayload))?.value);
    const p = paintFor(payload, threshold, key, regionIdOf(payloads[i]));
    if (p.pattern && p.hatchColor) ensurePattern(p.pattern, p.hatchColor, p.hatchLevel);
    return { fill: p.fill, pattern: p.pattern, hatchOpacity: p.hatchOpacity, v: 1 };
  });
}

/** Fetch the breakdowns of every variable the current mode may draw in these layers (R6, Q47). */
function ensureKind(layers: { data: LoadedCollection; area: LayerSpec["area"] }[], kind: ModeKind): Promise<unknown> {
  return Promise.all(layers.flatMap((l) => kindKeys(kind, l.area).map((key) => ensureMode(l.data, key))));
}

/** Recompute the paint properties of every feature for the current mode and threshold. */
function repaint(): void {
  nationLegendDirty = true;
  hideTooltip();
  const t0 = performance.now();
  const key = `${currentKind}/${currentVariant() ?? "main"}`;
  let changed = 0;
  resolveAll();
  computeFocus();
  const t1 = performance.now();
  let tPaint = 0;
  for (const d of drawn) {
    const tp = performance.now();
    const next = paintLayer(d);
    tPaint += performance.now() - tp;
    changed += syncLayer(d, next);
  }
  updateTimeline();
  if (PERF) {
    const total = performance.now() - t0;
    console.info(`[perf] repaint ${key}: ${changed} features changed, ${total.toFixed(1)} ms ` +
      `(resolve ${(t1 - t0).toFixed(0)}, paint ${tPaint.toFixed(0)}, apply ${(total - (t1 - t0) - tPaint).toFixed(0)})`);
  }
  updateYears();
  updateAgeMarks();
}

/** F1 (Q58.2): span of the reference years drawn in the current mode and level, in the top bar and legend. */
const yearsLabel = el("span", "", "current-years");
const yearsLegendRow = el("div", undefined, "legend-row legend-text legend-years");
function updateYears(): void {
  const span = yearSpan(drawn.flatMap((d) => d.years ?? []));
  const text = span ? t("years.inview").replace("{years}", formatYearSpan(span)) : "";
  const differ = !!span && span.count > 1;
  yearsLabel.textContent = text;
  yearsLabel.title = differ ? t("years.differ") : "";
  yearsLegendRow.hidden = !span;
  // In the legend too: the top-bar line is hidden on narrower screens. The explanation only as a hint (no long text).
  yearsLegendRow.replaceChildren(el("strong", text));
  yearsLegendRow.title = differ ? t("years.differ") : "";
}

/**
 * Timeline bar (Q84) at the bottom of the map. Closed: one button. Open: the year picked, a slider from the oldest to
 * the newest reference year of the current mode, and above it a strip with, for each year, how many countries have
 * figures valid then (the darker part: at most STALE_YEARS old). The right end is today's view (newest figures).
 */
let timelineRange: { min: number; max: number } | null = null;
let coverage: CoverageYear[] = [];
let coverageSig = "";
/** Countries with figures in the current mode at some year. */
let coverageTotal = 0;
const tlToggle = el("button", undefined, "tl-toggle glass");
const tlPanel = el("div", undefined, "tl-panel glass");
const tlYear = el("output", undefined, "tl-year");
const tlInfo = el("span", undefined, "tl-info");
const tlSlider = el("input", undefined, "tl-slider") as HTMLInputElement;
const tlStrip = el("div", undefined, "tl-strip");
const tlMin = el("span", undefined, "tl-end");
const tlMax = el("span", undefined, "tl-end");
const tlLatest = el("button", t("timeline.latest"), "tl-latest");

function buildTimeline(): void {
  tlToggle.type = "button";
  tlToggle.append(icon("clock", 18), el("span", t("timeline.open")));
  tlToggle.title = t("timeline.open_hint");
  tlToggle.addEventListener("click", () => setTimelineOpen(true));
  tlSlider.type = "range";
  tlSlider.step = "1";
  tlSlider.setAttribute("aria-label", t("timeline.slider"));
  tlSlider.addEventListener("input", () => setAsOf(Number(tlSlider.value)));
  tlLatest.type = "button";
  tlLatest.addEventListener("click", () => setAsOf(null));
  const close = iconButton("close", t("timeline.close"), "icon-btn");
  close.addEventListener("click", () => setTimelineOpen(false));
  const head = el("div", undefined, "tl-head");
  head.append(tlYear, tlInfo, tlLatest, close);
  const track = el("div", undefined, "tl-track");
  track.append(tlStrip, tlSlider);
  const ends = el("div", undefined, "tl-ends");
  ends.append(tlMin, tlMax);
  tlPanel.append(head, track, ends);
  tlPanel.setAttribute("role", "group");
  tlPanel.setAttribute("aria-label", t("timeline.heading"));
  timelineBox.append(tlToggle, tlPanel);
  document.body.append(timelineBox);
  syncTimelineBox();
}

function syncTimelineBox(): void {
  tlToggle.hidden = timelineOpen;
  tlPanel.hidden = !timelineOpen;
  timelineBox.classList.toggle("open", timelineOpen);
}

function setTimelineOpen(open: boolean): void {
  if (open === timelineOpen) return;
  timelineOpen = open;
  if (!open) asOf = null;
  syncTimelineBox();
  syncUrl();
  scheduleRepaint();
  refreshDetail();
  if (open) tlSlider.focus({ preventScroll: true });
}

/** Timeline year picked (null = newest figures). */
function setAsOf(year: number | null): void {
  const next = year !== null && timelineRange && year >= timelineRange.max ? null : year;
  if (next === asOf) return;
  asOf = next;
  syncUrl();
  renderTimelineHead();
  scheduleRepaint();
  refreshDetailSoon();
}

/** Reference years each country has in the current mode (every variable it may draw), keyed by area and country. */
function countryYears(): Map<string, Set<number>> {
  const out = new Map<string, Set<number>>();
  for (const d of drawn) {
    const { payloads } = d.data.split;
    const keys = kindKeys(currentKind, d.spec.area).filter((k) => d.data.modes.has(k));
    payloads.forEach((props, i) => {
      for (const key of keys) {
        const current = d.data.cache.get(i, key, props[key]);
        for (const p of [current, ...(d.data.history.get(key)?.[i] ?? [])]) {
          if (!p || p.nodata || typeof p.year !== "number") continue;
          const g = `${d.spec.area}|${dataGroup(props)}`;
          let set = out.get(g);
          if (!set) out.set(g, (set = new Set()));
          set.add(p.year);
        }
      }
    });
  }
  return out;
}

function updateTimeline(): void {
  if (!timelineOpen) return;
  ensureTimelineData();
  const sig = `${currentKind}|${currentLevel.id}|${drawn.map((d) => `${d.data.file}:${d.data.loadedModes.size}:${d.data.history.size}`).join(",")}`;
  if (sig !== coverageSig) {
    coverageSig = sig;
    const groups = [...countryYears().values()];
    const before = timelineRange?.max;
    timelineRange = sliderRange(groups.flatMap((g) => [...g]));
    // At "newest" old figures fade relative to the newest year in the mode, known only now.
    if (asOf === null && timelineRange?.max !== before) scheduleRepaint();
    coverage = timelineRange ? coverageByYear(groups, timelineRange.min, timelineRange.max) : [];
    coverageTotal = groups.length;
    const total = groups.length || 1;
    tlStrip.replaceChildren(...coverage.map((c) => {
      const bar = el("span", undefined, "tl-bar");
      bar.style.setProperty("--h", `${(c.covered / total) * 100}%`);
      bar.style.setProperty("--r", `${c.covered ? (c.recent / c.covered) * 100 : 0}%`);
      bar.dataset.year = String(c.year);
      return bar;
    }));
    if (timelineRange) {
      tlSlider.min = String(timelineRange.min);
      tlSlider.max = String(timelineRange.max);
      tlMin.textContent = String(timelineRange.min);
      tlMax.textContent = String(timelineRange.max);
    }
    tlSlider.disabled = !timelineRange || timelineRange.min === timelineRange.max;
  }
  renderTimelineHead();
}

/** Older years of the current mode in the drawn levels, fetched once the timeline is open; repaint when they arrive. */
function ensureTimelineData(): void {
  const missing = drawn.flatMap((d) => kindKeys(currentKind, d.spec.area)
    .filter((k) => d.data.historyModes.has(k) && !d.data.loadedHistory.has(k))
    .map((k) => ensureHistory(d.data, k)));
  if (missing.length) void Promise.all(missing).then(() => {
    scheduleRepaint();
    refreshDetail();
  });
}

function renderTimelineHead(): void {
  const range = timelineRange;
  const year = asOf ?? range?.max ?? null;
  if (range && year !== null) tlSlider.value = String(Math.max(range.min, Math.min(range.max, year)));
  tlYear.textContent = asOf === null ? t("timeline.latest_label") : String(asOf);
  tlLatest.hidden = asOf === null;
  const c = year === null ? undefined : coverage.find((x) => x.year === year) ?? (year < (range?.min ?? 0) ? undefined : coverage.at(-1));
  const total = coverageTotal;
  tlInfo.textContent = !range
    ? t("timeline.none")
    : t("timeline.coverage").replace("{n}", String(c?.covered ?? 0)).replace("{total}", String(total))
        .replace("{old}", String(c ? c.covered - c.recent : 0)).replace("{stale}", String(STALE_YEARS));
  for (const bar of tlStrip.children) (bar as HTMLElement).classList.toggle("now", Number((bar as HTMLElement).dataset.year) === year);
}

/** The open region panel, rebuilt for the new timeline year (without moving the keyboard focus). */
function refreshDetail(): void {
  if (!openRegion || sheetState === "closed") return;
  const want = openRegion;
  requestAnimationFrame(() => {
    for (const d of drawn) {
      if (d.data.file !== want.file) continue;
      const i = d.data.split.payloads.findIndex((p, k) => String(p.region_id) === want.id && d.keys[k] != null);
      if (i >= 0) return showDetail(d.data.split.payloads[i], d, i, undefined, true);
    }
  });
}
let detailTimer = 0;
function refreshDetailSoon(): void {
  clearTimeout(detailTimer);
  detailTimer = window.setTimeout(refreshDetail, 120);
}

// Performance: dragging the threshold slider fires many input events; repaint at most once per animation frame.
let repaintQueued = false;
function scheduleRepaint(): void {
  if (repaintQueued) return;
  repaintQueued = true;
  requestAnimationFrame(() => {
    repaintQueued = false;
    repaint();
  });
}

/**
 * Paint of a tiled layer (R6). Fill colour, outline and hatch opacity live in feature-state, so a mode switch
 * never re-parses the fill tiles. The hatch pattern cannot read feature-state: the hatch layer (its own source
 * of the same tiles, `<id>-h`) gets a filter and pattern as id expressions, sent only when they change, so only
 * the hatched features are laid out again. Layers are never hidden or shown: in MapLibre any layout change
 * (visibility included) re-parses every tile of the source. Returns the number of features whose paint changed.
 */
function applyPaint(d: DrawnLayer, next: FeaturePaint[]): number {
  const changed = stateChanges(d.state, next);
  // MapLibre copies a source's whole feature-state table into every tile it loads (initializeTileState), and an
  // entry once set is never dropped: a feature that was never drawn gets no entry (the layers' coalesce defaults
  // already paint it transparent), else panning over the municipalities copied ~86k entries per tile (R6).
  const st = (d.stateSet ??= { fill: new Uint8Array(next.length), hatch: new Uint8Array(next.length) });
  for (const i of changed) {
    const p = d.state[i];
    if (p.v === 1 || st.fill[i]) {
      st.fill[i] = 1;
      map.setFeatureState({ source: d.id, sourceLayer: TILE_LAYER, id: i }, { fill: p.fill, v: p.v });
    }
    if (p.hatchOpacity > 0 || st.hatch[i]) {
      st.hatch[i] = 1;
      map.setFeatureState({ source: `${d.id}-h`, sourceLayer: TILE_LAYER, id: i }, { hatchOpacity: p.hatchOpacity });
    }
  }
  const ex = tileLayerExpressions(d.state);
  if (ex.signature !== d.hatchSig) {
    d.hatchSig = ex.signature;
    map.setFilter(`${d.id}-hatch`, ex.hatched as FilterSpecification);
    map.setPaintProperty(`${d.id}-hatch`, "fill-pattern", (ex.pattern || NODATA_PATTERN_ID) as ExpressionSpecification);
  }
  return changed.length;
}

function addRegionLayers(d: DrawnLayer): void {
  const id = d.id;
  // Geometry from the level's vector tiles: only the tiles in view are fetched, already simplified per zoom.
  const url = devTilesUrl(d.data.file, DATA, location.origin);
  map.addSource(id, { type: "vector", url });
  map.addSource(`${id}-h`, { type: "vector", url });
  // Every level's fills and hatches go below every level's outlines, so a region's outline (the selected one in
  // white, outline.ts) is never covered by the fill of a finer level drawn above it in "Newest data".
  const lakes = map.getLayer(LAKES_LAYER) ? LAKES_LAYER : undefined;
  // Fills go under the basemap's relief shading (basemap.ts); hatches and outlines above it, so the stripes of the
  // second group stay crisp over mountains (Switzerland, review 2026-11-30: the shading drowned them).
  const outlines = drawn.map((x) => `${x.id}-outline`).find((l) => map.getLayer(l)) ?? lakes;
  const below = map.getLayer(RELIEF_LAYER) ? RELIEF_LAYER : outlines;
  map.addLayer({
    id: `${id}-fill`,
    type: "fill",
    source: id,
    "source-layer": TILE_LAYER,
    // fill-antialias off: the antialiased edge is a second pass along every polygon border, undrawn (transparent)
    // features included; the outline layer above draws the borders anyway (GPU cost, 2026-11-28).
    paint: { "fill-color": ["to-color", ["coalesce", ["feature-state", "fill"], "rgba(0,0,0,0)"]], "fill-antialias": false },
  }, below);
  // The paint (feature-state, hatch expressions) goes in before the hatch layer exists, so its first layout
  // already has the right filter and the tiles are parsed once.
  const next = d.state;
  d.state = [];
  d.stateSet = undefined; // new sources start with an empty feature-state table
  const ex = tileLayerExpressions(next);
  d.hatchSig = ex.signature;
  map.addLayer({
    id: `${id}-hatch`,
    type: "fill",
    source: `${id}-h`,
    "source-layer": TILE_LAYER,
    filter: ex.hatched as FilterSpecification,
    paint: {
      "fill-pattern": (ex.pattern || NODATA_PATTERN_ID) as ExpressionSpecification,
      "fill-opacity": HATCH_OPACITY,
      "fill-antialias": false,
    },
  }, outlines);
  map.addLayer({
    id: `${id}-outline`,
    type: "line",
    source: id,
    "source-layer": TILE_LAYER,
    minzoom: OUTLINE_MINZOOM[d.spec.level.id] ?? 0,
    paint: regionOutlinePaint(true),
  }, lakes);
  // Below that zoom a level without outlines (municipalities) still shows which region is selected (user review
  // 2026-12-03: a clicked municipality looked unselectable): one light outline, filtered to that feature alone.
  const minzoom = OUTLINE_MINZOOM[d.spec.level.id];
  if (minzoom) {
    map.addLayer({
      id: `${id}-mark`,
      type: "line",
      source: id,
      "source-layer": TILE_LAYER,
      maxzoom: minzoom,
      filter: ["==", ["id"], selected && selected.source === id ? selected.id : -1],
      paint: { "line-color": SELECTED_OUTLINE.color, "line-width": SELECTED_OUTLINE.width, "line-opacity": SELECTED_OUTLINE.opacity },
    });
  }
  applyPaint(d, next);
  if (legendHighlightShown) legendHighlightPaint(d);
}

/**
 * Performance: a level that draws no feature in the current mode is not on the map at all. In "Newest data" up to
 * ten levels are stacked, and several draw nothing in a mode (U.S. states, U.K. ITL 1; Europe's ~86 000
 * municipalities in Ethnicity and Religion), yet their tiles were fetched, parsed and drawn (transparent) every frame.
 * Adding a level back costs only its tiles in view, as when changing level. Returns the features whose paint changed.
 */
function syncLayer(d: DrawnLayer, next: FeaturePaint[]): number {
  const draws = next.some((p) => p.v === 1 || p.hatchOpacity > 0);
  if (draws && !d.onMap) {
    d.state = next;
    addRegionLayers(d);
    d.onMap = true;
    return next.length;
  }
  if (!draws) {
    if (d.onMap) {
      removeRegionLayers(d);
      if (selected?.source === d.id) selected = null;
      if (hovered?.source === d.id) hovered = null;
    }
    d.onMap = false;
    d.state = [];
    d.stateSet = undefined;
    d.hatchSig = undefined;
    return 0;
  }
  return applyPaint(d, next);
}

function removeRegionLayers(d: DrawnLayer): void {
  for (const suffix of ["mark", "outline", "hatch", "fill"]) if (map.getLayer(`${d.id}-${suffix}`)) map.removeLayer(`${d.id}-${suffix}`);
  for (const src of [d.id, `${d.id}-h`]) if (map.getSource(src)) map.removeSource(src);
}

/** Draw every area at the equivalent level(s) of a world level (R4), replacing the previous layers. */
let levelSeq = 0;
async function loadLevel(level: WorldLevel): Promise<void> {
  currentLevel = level;
  openRegion = undefined; // the panel's region belongs to the previous level
  syncUrl();
  const seq = ++levelSeq;
  const t0 = performance.now();
  const specs = layersFor(level);
  const datas = await Promise.all(specs.map((s) => loadCollection(s.level.file)));
  if (seq !== levelSeq) return; // a later click won
  let kind: ModeKind | null = null;
  while (kind !== currentKind) {
    // Only the current mode's breakdowns are needed to draw; re-check if the mode changed meanwhile.
    kind = currentKind;
    await ensureKind(datas.map((data, i) => ({ data, area: specs[i].area })), kind);
    if (seq !== levelSeq) return;
  }
  const t1 = performance.now();
  for (const d of drawn) removeRegionLayers(d);
  hideTooltip();
  selected = hovered = null; // their sources are gone
  drawn = specs.map((spec, i) => ({
    id: `regions-${spec.area}-${spec.level.id}`,
    spec,
    data: datas[i],
    state: [] as FeaturePaint[],
    keys: [] as (string | null)[],
  }));
  resolveAll();
  for (const d of drawn) syncLayer(d, paintLayer(d));
  updateYears(); // the span of years drawn belongs to the new level
  updateTimeline();
  updateAgeMarks();
  if (PERF) {
    map.once("idle", () =>
      console.info(`[perf] level ${level.id}: data ${(t1 - t0).toFixed(0)} ms, drawn ${(performance.now() - t0).toFixed(0)} ms`),
    );
  }
}

// ---------------------------------------------------------------------------------------------
// R7 controls
// ---------------------------------------------------------------------------------------------

// ---------------------------------------------------------------------------------------------
// Place search: find a region of the current level by name, fly to it and open its panel (search.ts).
// ---------------------------------------------------------------------------------------------

const REDUCED_MOTION = window.matchMedia("(prefers-reduced-motion: reduce)");
const searchIndexes = new Map<string, Promise<IndexedRow[]>>();
function loadSearchIndex(file: string): Promise<IndexedRow[]> {
  let p = searchIndexes.get(file);
  if (!p) {
    p = fetch(devSearchUrl(file, DATA))
      .then((r) => (r.ok ? r.json() : { v: 2, contexts: [], rows: [] }))
      .then((j) => parseIndex(file, j))
      .catch(() => [] as IndexedRow[]);
    searchIndexes.set(file, p);
  }
  return p;
}

/** Every level file of every area: a place is found whatever level is shown (the drawn region holding it opens). */
const SEARCH_FILES = [...new Set(WORLD_LEVELS.flatMap((l) => layersFor(l).map((s) => s.level.file)))];

/** The drawn layer that shows a search row in the current mode (null = not drawn now). */
function layerOfRow(r: IndexedRow): DrawnLayer | null {
  return drawn.find((d) => d.data.file === r.file && d.keys[r.i] != null) ?? null;
}

/**
 * Fly to a place found by the search and open a panel; the panel's side of the screen is kept clear. A place not
 * drawn at the current level in this mode (its country's newest figures are at another level) opens the panel of
 * the drawn region under its centre once the map has arrived, if there is one.
 */
let placePin: Marker | null = null;
function goToRegion(r: IndexedRow): void {
  placePin?.remove();
  placePin = null;
  const layer = layerOfRow(r);
  if (layer) showDetail(layer.data.split.payloads[r.i], layer, r.i);
  else {
    // A pin marks the place itself, since its own boundary is not drawn in this mode.
    const centre: [number, number] = [(r.bbox[0] + r.bbox[2]) / 2, (r.bbox[1] + r.bbox[3]) / 2];
    placePin = new Marker({ color: "#ffd479" }).setLngLat(centre).addTo(map);
    placePin.getElement().setAttribute("aria-label", r.name);
    placePin.getElement().setAttribute("role", "img");
    map.once("moveend", () => {
      map.once("idle", () => {
        const hit = regionAt(map.project(centre));
        if (hit) showDetail(hit.props, hit.layer, hit.id, r.name);
      });
    });
  }
  const [w, s, e, n] = r.bbox;
  const box = mapBox.getBoundingClientRect();
  const pad = { top: topBar.getBoundingClientRect().bottom + 24, bottom: 32, left: 32, right: 32 };
  if (!SMALL_SCREEN.matches) pad.left = modesBox.getBoundingClientRect().right + 24; // clear of the mode rail
  if (SMALL_SCREEN.matches) pad.bottom = Math.round(box.height * 0.46) + 16;
  else pad.right = (detailBox.getBoundingClientRect().width || 360) + 32;
  if (pad.left + pad.right > box.width - 80 || pad.top + pad.bottom > box.height - 80) {
    pad.top = pad.bottom = pad.left = pad.right = 16;
  }
  map.fitBounds([[w, s], [e, n]], { padding: pad, maxZoom: layer ? 10 : 8, duration: REDUCED_MOTION.matches ? 0 : 1200 });
}

/**
 * Show a group's share in its mode. The main variable of each area is kept when it publishes the group; otherwise the
 * variant that does is picked (Italian: the U.S. ancestry table, not its race table), other areas keep their main one.
 */
function pickGroup(g: GroupEntry): void {
  const kind = g.kind as ModeKind;
  let variant: string | null = null;
  for (const a of AREAS) {
    const keys = kindKeys(kind, a.id);
    if (!keys.length || g.variables.has(modeVariable(keys[0]))) continue;
    const k = keys.find((x) => g.variables.has(modeVariable(x)));
    if (k) {
      variant = k;
      break;
    }
  }
  variants[kind] = variant;
  focus = { kind, label: g.label, group: g, color: "", max: 0 };
  selectKind(kind);
}

type SearchOption = { group: GroupEntry } | { place: IndexedRow };

function buildSearch(): HTMLElement {
  const wrap = el("div", undefined, "search");
  wrap.setAttribute("role", "search");
  const field = el("label", undefined, "search-field");
  field.append(icon("search", 16));
  const input = el("input");
  input.type = "search";
  input.id = "place-search";
  input.placeholder = t("search.placeholder");
  input.autocomplete = "off";
  input.spellcheck = false;
  input.setAttribute("aria-label", t("search.label"));
  input.setAttribute("role", "combobox");
  input.setAttribute("aria-autocomplete", "list");
  input.setAttribute("aria-expanded", "false");
  input.setAttribute("aria-controls", "search-results");
  input.setAttribute("aria-describedby", "search-help");
  field.append(input);
  const list = el("ul", undefined, "search-results glass");
  list.id = "search-results";
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", t("search.results"));
  list.hidden = true;
  const status = el("p", "", "sr-only");
  status.setAttribute("aria-live", "polite");
  const help = el("p", t("search.help"), "sr-only");
  help.id = "search-help";
  wrap.append(field, list, status, help);

  let results: SearchOption[] = [];
  let active = -1;
  let seq = 0;
  const setActive = (i: number): void => {
    active = i;
    list.querySelectorAll<HTMLElement>("[role=option]").forEach((o, k) => o.setAttribute("aria-selected", String(k === i)));
    const opt = i >= 0 ? (list.children[i] as HTMLElement | undefined) : undefined;
    if (opt) {
      input.setAttribute("aria-activedescendant", opt.id);
      opt.scrollIntoView({ block: "nearest" });
    } else input.removeAttribute("aria-activedescendant");
  };
  const close = (): void => {
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    setActive(-1);
  };
  const pick = (o: SearchOption): void => {
    close();
    if ("group" in o) {
      input.value = o.group.label;
      pickGroup(o.group);
      return;
    }
    input.value = o.place.name;
    goToRegion(o.place);
  };
  const render = (q: string): void => {
    list.replaceChildren();
    results.forEach((o, k) => {
      const li = el("li", undefined, "group" in o ? "search-option search-group" : "search-option");
      li.id = `search-opt-${k}`;
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", "false");
      if ("group" in o) {
        li.append(el("span", o.group.label, "search-name"),
          el("span", t("search.group").replace("{kind}", t(`kind.${o.group.kind as ModeKind}`)), "search-context"));
      } else {
        const r = o.place;
        const title = el("span", r.name, "search-name");
        if (r.other) title.append(el("span", ` ${r.other}`, "search-other"));
        li.append(title);
        const where = layerOfRow(r) ? r.context : [r.context, t("search.within")].filter(Boolean).join(" · ");
        if (where) li.append(el("span", where, "search-context"));
      }
      // mousedown, not click: the input keeps the focus (no blur closing the list before the pick).
      li.addEventListener("mousedown", (e) => {
        e.preventDefault();
        pick(o);
      });
      list.append(li);
    });
    if (!results.length && q) list.append(el("li", t("search.none"), "search-empty"));
    list.hidden = !q;
    input.setAttribute("aria-expanded", String(!list.hidden && results.length > 0));
    status.textContent = q ? (results.length ? t("search.count").replace("{n}", String(results.length)) : t("search.none")) : "";
    setActive(results.length ? 0 : -1);
  };
  const run = async (): Promise<void> => {
    const q = input.value.trim();
    const mySeq = ++seq;
    if (!q) {
      results = [];
      render("");
      return;
    }
    const [rows, groupList] = await Promise.all([Promise.all(SEARCH_FILES.map(loadSearchIndex)).then((r) => r.flat()), loadGroupIndex()]);
    if (mySeq !== seq) return;
    const groups = searchGroups(groupList, q, 4, [currentKind, ...MODE_KINDS]).map((group) => ({ group }));
    const places = search(rows, q, 8 - Math.min(groups.length, 3), (r) => layerOfRow(r) !== null).map((place) => ({ place }));
    // A place named exactly as typed ("Bavaria", "Germany") comes before the groups, which otherwise lead the list.
    const typed = queryVariants(fold(q.split(",")[0]));
    const exact = (o: { place: IndexedRow }): boolean => typed.includes(o.place.folded) || typed.includes(o.place.foldedOther);
    results = [...places.filter(exact), ...groups, ...places.filter((o) => !exact(o))];
    render(q);
  };
  input.addEventListener("input", () => void run());
  input.addEventListener("focus", () => {
    for (const f of SEARCH_FILES) void loadSearchIndex(f); // ready by the first letter
    void loadGroupIndex();
    if (input.value.trim()) void run();
  });
  input.addEventListener("blur", close);
  // With the top bar folded the open box is wide and shrinks on blur: a press on another top-bar control (Sources &
  // methodology, Detail) would blur it, the control would slide away under the pointer and the click be lost (user
  // report 2026-12-10). The press keeps the focus here, so nothing moves; the box closes once the click is done.
  document.addEventListener("mousedown", (e) => {
    const target = e.target as Element | null;
    if (document.activeElement !== input || !target || wrap.contains(target) || !topBar.contains(target)) return;
    e.preventDefault();
    document.addEventListener("click", () => input.blur(), { once: true });
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (list.hidden) return void run();
      if (!results.length) return;
      const step = e.key === "ArrowDown" ? 1 : -1;
      setActive((active + step + results.length) % results.length);
    } else if (e.key === "Enter") {
      e.preventDefault();
      const r = results[active] ?? results[0];
      if (r && !list.hidden) pick(r);
    } else if (e.key === "Escape") {
      // First Escape closes the list, the second clears the box; the panel's own Escape stays for the map.
      e.stopPropagation();
      if (!list.hidden) close();
      else if (input.value) input.value = "";
      else input.blur();
    }
  });
  // "/" anywhere (outside a text field) jumps to the search box, as on many map and search sites.
  document.addEventListener("keydown", (e) => {
    const target = e.target as HTMLElement | null;
    if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey) return;
    if (target && (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))) return;
    e.preventDefault();
    input.focus();
    input.select();
  });
  return wrap;
}

/** Follow a hash changed from outside (pasted link, edited address): mode, variant, level, open region. */
let hashSeq = 0;
async function applyHash(): Promise<void> {
  const seq = ++hashSeq;
  const v = readState(location.hash, VALID_VIEW);
  const level = WORLD_LEVELS.find((l) => l.id === (v.level ?? DEFAULT_VIEW.level)) ?? currentLevel;
  const kind = (v.mode ?? DEFAULT_VIEW.mode) as ModeKind;
  const variant = v.mode ? v.variant ?? null : null;
  const regionKey = (r: ViewState["region"]): string => (r ? `${r.file}:${r.id}` : "");
  const sameRegion = regionKey(v.region) === regionKey(openRegion);
  // Timeline year first: the level and mode changes below repaint and write the address bar with it.
  const year = v.year === undefined ? undefined : v.year === "latest" ? null : v.year;
  if ((year !== undefined) !== timelineOpen || (year ?? null) !== asOf) {
    timelineOpen = year !== undefined;
    asOf = year ?? null;
    syncTimelineBox();
    scheduleRepaint();
  }
  if (level.id !== currentLevel.id) {
    document.querySelectorAll<HTMLButtonElement>("#levels button[data-level]").forEach((x) =>
      x.setAttribute("aria-pressed", String(x.dataset.level === level.id)),
    );
    revealPressedLevel();
    await loadLevel(level);
  }
  if (seq !== hashSeq) return;
  if (kind !== currentKind || variant !== currentVariant()) {
    focus = null;
    variants[kind] = variant;
    await selectKind(kind);
  }
  if (seq !== hashSeq || (sameRegion && regionKey(v.region) === regionKey(openRegion))) return;
  if (!v.region) return closeDetail();
  linkedView.region = v.region;
  reopenLinkedRegion();
}

/** The region panel a shared link had open, if that region is drawn in the link's mode and level. */
function reopenLinkedRegion(): void {
  const want = linkedView.region;
  if (!want) return;
  for (const d of drawn) {
    if (d.data.file !== want.file) continue;
    const i = d.data.split.payloads.findIndex((p, k) => String(p.region_id) === want.id && d.keys[k] != null);
    if (i >= 0) return showDetail(d.data.split.payloads[i], d, i);
  }
}

/** Title block (logo, name, work-in-progress tag): heads the menu card on wide screens, the top bar on small ones. */
function buildBrand(extraClass: string): HTMLElement {
  const brand = el("div", undefined, `brand ${extraClass}`);
  brand.append(el("span", undefined, "brand-mark"), el("h1", t("app.title")));
  const wipTag = el("span", t("wip.badge"), "wip-tag");
  wipTag.title = t("wip.help");
  brand.append(wipTag);
  return brand;
}

/** Top bar: detail level (segmented control, foldable), place search and the sources link. */
let currentModeLabel: HTMLElement | null = null;
const LEVELS_FOLDED_KEY = "orbis.levelsFolded";
function buildTopBar(): void {
  topBar.replaceChildren();
  const brand = buildBrand("brand-top");
  // Work-in-progress notice: a badge in the top-right corner; where the top bar reaches that corner
  // (narrower screens) the badge is hidden and the compact tag next to the title takes over (style.css).
  if (!document.getElementById("wip-badge")) {
    const badge = el("div", t("wip.badge"), "glass");
    badge.id = "wip-badge";
    badge.title = t("wip.help");
    badge.setAttribute("role", "note");
    document.body.append(badge);
  }
  const levels = el("div", undefined, "segmented");
  levels.id = "levels";
  levels.setAttribute("role", "group");
  levels.setAttribute("aria-label", t("levels.heading"));
  levels.setAttribute("aria-describedby", "levels-help");
  levels.title = t("levels.help");
  // Fold button (user request 2026-12-09): folded, the whole top bar shrinks with an animation: only the selected
  // level stays, the search and the sources link become icons.
  const fold = el("button", undefined, "segmented-fold");
  fold.type = "button";
  const setFolded = (folded: boolean): void => {
    levels.classList.toggle("folded", folded);
    topBar.classList.toggle("folded", folded); // the search and the sources link shrink to their icons too
    fold.setAttribute("aria-expanded", String(!folded));
    fold.title = t(folded ? "levels.unfold" : "levels.fold");
    fold.setAttribute("aria-label", fold.title);
    localStorage.setItem(LEVELS_FOLDED_KEY, folded ? "1" : "0");
    requestAnimationFrame(edges);
  };
  fold.append(icon("chevron", 16));
  fold.addEventListener("click", () => setFolded(!levels.classList.contains("folded")));
  levels.append(el("span", t("levels.heading"), "segmented-label"), fold);
  for (const level of WORLD_LEVELS) {
    const b = el("button", t(level.label));
    b.type = "button";
    b.dataset.level = level.id;
    if (level.priority) {
      b.classList.add("priority");
      b.title = `${t(level.label)} ${t("levels.priority")}`;
    }
    b.setAttribute("aria-pressed", String(level.id === currentLevel.id));
    b.addEventListener("click", async () => {
      levels.querySelectorAll<HTMLButtonElement>("button[data-level]").forEach((x) =>
        x.setAttribute("aria-pressed", String(x.dataset.level === level.id)),
      );
      revealPressedLevel();
      await loadLevel(level);
    });
    levels.append(b);
  }
  // Small screens scroll the level buttons sideways: fade the edge that has more buttons behind it.
  const edges = (): void => {
    levels.classList.toggle("more-right", levels.scrollLeft + levels.clientWidth < levels.scrollWidth - 2);
    levels.classList.toggle("more-left", levels.scrollLeft > 2);
  };
  levels.addEventListener("scroll", edges, { passive: true });
  window.addEventListener("resize", edges);
  new ResizeObserver(edges).observe(levels); // also after the web font arrives or a fold
  setFolded(localStorage.getItem(LEVELS_FOLDED_KEY) === "1");
  requestAnimationFrame(() => {
    revealPressedLevel();
    edges();
  });
  const help = el("p", t("levels.help"), "sr-only");
  help.id = "levels-help";

  const about = el("a", undefined, "about-link");
  about.setAttribute("aria-label", t("nav.sources")); // its text is hidden on narrower screens
  about.title = t("nav.sources");
  about.href = "./sources.html";
  about.append(icon("info", 18), el("span", t("nav.sources")));
  topBar.append(brand, levels, help, buildSearch(), about);
  const support = supportLink(); // only when web/src/support.json has a donation page
  if (support) topBar.append(support);
}

/** When the level buttons scroll sideways (narrow top bar), keep the selected one in view. */
function revealPressedLevel(): void {
  const levels = document.getElementById("levels");
  const b = levels?.querySelector<HTMLElement>('button[aria-pressed="true"]');
  if (!levels || !b || levels.scrollWidth <= levels.clientWidth) return;
  const left = b.offsetLeft - levels.offsetLeft;
  if (left < levels.scrollLeft || left + b.offsetWidth > levels.scrollLeft + levels.clientWidth) {
    levels.scrollTo({ left: Math.max(0, left - (levels.clientWidth - b.offsetWidth) / 2), behavior: "smooth" });
  }
}

/** Left rail: one icon button per variable type; the flyout lists that type's modes. */
const MODES_BY_KIND = groupByKind(MODES, MODE_KINDS);
let openKind: ModeKind | null = null;
const flyout = el("div", undefined, "flyout glass");
flyout.id = "mode-flyout";

function setFlyout(kind: ModeKind | null): void {
  openKind = kind;
  modesBox.querySelectorAll<HTMLButtonElement>("button[data-kind]").forEach((b) =>
    b.setAttribute("aria-expanded", String(b.dataset.kind === kind)),
  );
  flyout.hidden = kind === null;
  if (kind) renderFlyout(kind);
  if (cardsOverlap()) setLegendOpen(false); // the card the user just opened wins
}

/** Areas that publish a mode, for the subtitle of its button. */
function modeAreas(mode: WorldMode): string {
  return AREAS.filter((a) => mode.byArea[a.id]).map((a) => t(a.label)).join(" · ");
}

function renderFlyout(kind: ModeKind): void {
  flyout.replaceChildren();
  const head = el("div", undefined, "flyout-head");
  const title = el("h2", t(`kind.${kind}`));
  title.id = "flyout-title";
  const hide = iconButton("close", t("controls.hide"), "icon-btn");
  hide.addEventListener("click", () => setFlyout(null));
  head.append(title, hide);
  const list = el("div", undefined, "mode-list");
  list.setAttribute("role", "group");
  list.setAttribute("aria-labelledby", title.id);
  const modes = MODES_BY_KIND.get(kind) ?? [];
  if (modes.length === 0) list.append(el("p", t("kind.none"), "help"));
  // First button: each country's main variable (Q47); then every exact variable as a variant.
  const variant = variants[kind] ?? null;
  const main = el("button", undefined, "mode-btn");
  main.type = "button";
  main.dataset.mode = "";
  main.title = mainTitle(kind);
  main.setAttribute("aria-pressed", String(kind === currentKind && variant === null));
  main.append(el("span", t("mode.main"), "mode-name"), el("span", t("mode.main.help"), "mode-areas"));
  main.addEventListener("click", () => selectVariant(kind, null));
  // The exact census variables are extras (user review 2026-12-03): folded away under one discreet toggle, open only
  // while one of them is drawn, so the panel shows the general view of the mode first.
  const extras = el("details", undefined, "mode-extras");
  extras.open = variant !== null;
  const summary = el("summary", t("mode.extras").replace("{n}", String(modes.length)), "help variants-label");
  extras.append(summary);
  if (modes.length) list.append(main, extras);
  for (const mode of modes) {
    const b = el("button", undefined, "mode-btn mode-btn-extra");
    b.type = "button";
    b.title = modeTitle(mode);
    b.dataset.mode = mode.key;
    b.setAttribute("aria-pressed", String(kind === currentKind && mode.key === variant));
    b.append(el("span", t(mode.label), "mode-name"), el("span", modeAreas(mode), "mode-areas"));
    b.addEventListener("click", () => selectVariant(kind, mode.key));
    extras.append(b);
  }
  flyout.append(head, list);
}

/** Top-bar text: the mode, plus the variant when one is picked. */
function modeLabel(): string {
  const v = currentVariant();
  const mode = v ? MODES.find((m) => m.key === v) : undefined;
  return mode ? `${t(`kind.${currentKind}`)} · ${t(mode.label)}` : t(`kind.${currentKind}`);
}

/** Hint of the main-variable button: the variable each area draws first. */
function mainTitle(kind: ModeKind): string {
  const lines = AREAS.filter((a) => kindKeys(kind, a.id).length).map((a) => {
    const m = areaMode(a.id, kindKeys(kind, a.id)[0]);
    return `${t(a.label)}: ${m ? t(m.variableLabel) : ""}`;
  });
  return [t("mode.variables"), ...lines].join("\n");
}

/** Stand-in when a region has no variable for the current mode: labelled with the mode itself. */
function fallbackMode(): MapMode {
  const first = MODES.find((m) => m.kind === currentKind);
  return { key: "", kind: currentKind, label: `kind.${currentKind}`, variableLabel: first?.byArea ? Object.values(first.byArea)[0]!.variableLabel : `kind.${currentKind}` };
}

/** An area's own definition of a mode key (label, exact variable, note). */
function areaMode(area: LayerSpec["area"], key: string | null): MapMode | undefined {
  return key ? AREAS.find((a) => a.id === area)?.modes.find((m) => m.key === key) : undefined;
}

function selectVariant(kind: ModeKind, variant: string | null): void {
  focus = null;
  variants[kind] = variant;
  selectKind(kind);
  if (SMALL_SCREEN.matches) setFlyout(null);
}

let selectSeq = 0;
/** Resolves once the mode is painted (or a later selection took over). */
function selectKind(kind: ModeKind): Promise<void> {
  currentKind = kind;
  // A mode of another group (URL, search, group switch): show that group's modes in the menu.
  if (railGroup !== null && groupOfKind(kind).id !== railGroup) buildModeRail();
  syncUrl();
  const variant = currentVariant();
  const seq = ++selectSeq;
  modesBox.querySelectorAll<HTMLButtonElement>("button[data-kind]").forEach((x) => {
    x.classList.toggle("active", x.dataset.kind === kind);
    x.setAttribute("aria-current", String(x.dataset.kind === kind)); // the drawn mode, for screen readers
  });
  if (openKind === kind) renderFlyout(kind);
  if (currentModeLabel) currentModeLabel.textContent = modeLabel();
  syncContinentalVisibility();
  // The mode's breakdowns are fetched on first use; repaint once they are in (a later click wins).
  const layers = drawn;
  return ensureKind(layers.map((d) => ({ data: d.data, area: d.spec.area })), kind).then(() => {
    if (seq !== selectSeq || drawn !== layers || currentVariant() !== variant) return;
    repaint();
    renderLegend(legendBox);
  });
}

/** Button hint: the exact census variable of each area that publishes the mode. */
function modeTitle(mode: WorldMode): string {
  const lines = AREAS.filter((a) => mode.byArea[a.id]).map((a) => `${t(a.label)}: ${t(mode.byArea[a.id]!.variableLabel)}`);
  return [t("mode.variables"), ...lines].join("\n");
}

const MENU_FOLDED_KEY = "orbis.menuFolded";
/** Group whose modes the menu lists (null until the menu is built). */
let railGroup: string | null = null;
function buildModeRail(): void {
  modesBox.replaceChildren();
  // Menu card (user request 2026-12-09, Zoom Earth style): a translucent dark card that unfolds from the logo.
  const card = el("div", undefined, "menu-card glass");
  const head = el("button", undefined, "menu-head");
  head.type = "button";
  head.setAttribute("aria-controls", "mode-menu-body");
  const chevron = icon("chevron", 16);
  chevron.classList.add("menu-chevron");
  head.append(buildBrand("brand-menu"), chevron);
  const body = el("div", undefined, "menu-body");
  body.id = "mode-menu-body";
  const setFolded = (folded: boolean): void => {
    card.classList.toggle("folded", folded);
    head.setAttribute("aria-expanded", String(!folded));
    head.title = t(folded ? "menu.unfold" : "menu.fold");
    localStorage.setItem(MENU_FOLDED_KEY, folded ? "1" : "0");
    if (folded) setFlyout(null);
    fitLegend();
  };
  head.addEventListener("click", () => setFolded(!card.classList.contains("folded")));
  const current = el("div", undefined, "current-mode");
  current.setAttribute("aria-live", "polite");
  current.append(el("span", t("controls.current"), "current-label"));
  currentModeLabel = el("strong", modeLabel());
  current.append(currentModeLabel, yearsLabel);
  // Group switch above the modes (user decision 2026-12-09): People | Politics; a group without modes is disabled.
  const groupSwitch = el("div", undefined, "seg-control group-switch");
  groupSwitch.setAttribute("role", "radiogroup");
  groupSwitch.setAttribute("aria-label", t("groups.label"));
  const activeGroup = groupOfKind(currentKind);
  railGroup = activeGroup.id;
  for (const g of MODE_GROUPS) {
    const b = el("button", t(`group.${g.id}`));
    b.type = "button";
    b.setAttribute("role", "radio");
    b.setAttribute("aria-checked", String(g.id === activeGroup.id));
    if (g.kinds.length === 0) {
      b.disabled = true;
      b.title = t(`group.${g.id}.soon`);
    }
    // Picking a group draws its first mode (its main variable) and lists the group's modes.
    b.addEventListener("click", () => {
      if (g.id === railGroup || g.kinds.length === 0) return;
      setFlyout(null);
      selectVariant(g.kinds[0], null);
    });
    groupSwitch.append(b);
  }
  const rail = el("div", undefined, "rail");
  rail.setAttribute("role", "group");
  rail.setAttribute("aria-label", t("controls.rail"));
  for (const kind of activeGroup.kinds) {
    const b = el("button", undefined, "rail-btn");
    b.type = "button";
    b.dataset.kind = kind;
    b.setAttribute("aria-controls", flyout.id);
    b.setAttribute("aria-expanded", "false");
    b.classList.toggle("active", kind === currentKind);
    b.setAttribute("aria-current", String(kind === currentKind));
    if ((MODES_BY_KIND.get(kind) ?? []).length === 0) b.classList.add("empty");
    const n = activeGroup.kinds.indexOf(kind) + 1;
    b.title = `${t("controls.rail.more").replace("{kind}", t(`kind.${kind}`))} (${n})`;
    if (n <= 9) b.setAttribute("aria-keyshortcuts", String(n));
    b.append(icon(kind as IconName, 22), el("span", t(`kind.${kind}`), "rail-label"));
    b.addEventListener("click", () => {
      // Paradox style: the icon switches the map mode at once, to its general view (user review 2026-12-03: no
      // panel in the way); clicking the active icon again opens or closes the panel with the mode's extra variables.
      if (kind !== currentKind || focus) {
        focus = null;
        selectVariant(kind, null);
        setFlyout(null);
      } else setFlyout(openKind === kind ? null : kind);
    });
    rail.append(b);
  }
  body.append(groupSwitch, rail, current);
  card.append(head, body);
  modesBox.append(card, flyout);
  setFolded(localStorage.getItem(MENU_FOLDED_KEY) === "1");
  // Desktop: the flyout of the current mode starts open; small screens start with the map clear.
  setFlyout(null); // the map comes first; the variants open from the mode buttons
}

/**
 * Bottom-left corner (user decision 2026-12-07): two round buttons, legend and settings, each opening its own window
 * above them. Both can be open at once: they sit side by side, the legend first, so opening one moves the other to
 * the right instead of covering it. `collapsed` on the card = legend closed; `settings-open` = settings open.
 */
const legendBox = el("div");
legendBox.id = "legend";
const legendPanel = el("div", undefined, "corner-panel glass");
const settingsPanel = el("div", undefined, "corner-panel glass settings");
const hatchLegendBox = el("div", undefined, "hatch-legend");
let legendBtn: HTMLButtonElement;
let settingsBtn: HTMLButtonElement;
let homeBtn: HTMLButtonElement;
function setLegendOpen(open: boolean): void {
  legendCard.classList.toggle("collapsed", !open);
  legendPanel.hidden = !open;
  if (open) updateNationLegend();
  else setLegendHighlight(null);
  legendBtn?.setAttribute("aria-expanded", String(open));
  legendBtn?.classList.toggle("active", open);
  fitLegend();
}
function setSettingsOpen(open: boolean): void {
  legendCard.classList.toggle("settings-open", open);
  settingsPanel.hidden = !open;
  settingsBtn?.setAttribute("aria-expanded", String(open));
  settingsBtn?.classList.toggle("active", open);
  fitLegend();
}

/**
 * The legend has no inner scrollbar (user request 2026-12-07), so a long list of families (Ethnicity has about 50)
 * would run off the top of the window: while it is taller than the room between the mode rail (the top bar on small
 * screens) and the corner buttons, it gets more columns and grows sideways, as far as the window allows.
 */
const LEGEND_COLUMN_W = 150;
function fitLegend(): void {
  legendPanel.style.removeProperty("--legend-cols");
  legendPanel.style.removeProperty("width");
  if (legendPanel.hidden) return;
  const gap = SMALL_SCREEN.matches ? 8 : 12;
  const buttons = legendCard.querySelector(".corner-buttons")?.getBoundingClientRect();
  const above = (SMALL_SCREEN.matches ? document.getElementById("topbar") : modesBox.querySelector(".menu-card"))?.getBoundingClientRect();
  if (!buttons || !above) return;
  const panel = legendPanel.getBoundingClientRect();
  // Small screens: the windows hang below the top bar and must end above the bottom rail.
  const room = SMALL_SCREEN.matches
    ? window.innerHeight - above.bottom - gap - (modesBox.querySelector(".rail")?.getBoundingClientRect().height ?? 0) - 3 * gap
    : buttons.top - 8 - above.bottom - gap;
  const settingsW = settingsPanel.hidden ? 0 : settingsPanel.getBoundingClientRect().width + 8;
  // Wide screens: the open region panel is the right edge (UI review 2026-12-10: the legend grew under it).
  const right = !SMALL_SCREEN.matches && sheetState !== "closed" ? detailBox.offsetLeft : window.innerWidth;
  const maxW = right - panel.left - gap - settingsW;
  for (let cols = 3; legendPanel.offsetHeight > room && cols <= 6; cols++) {
    const width = cols * LEGEND_COLUMN_W + 28;
    if (width > maxW) break;
    legendPanel.style.setProperty("--legend-cols", String(cols));
    legendPanel.style.width = `${width}px`;
  }
}
window.addEventListener("resize", fitLegend);

function cornerButton(name: IconName, label: string): HTMLButtonElement {
  const b = el("button", undefined, "corner-btn glass");
  b.type = "button";
  b.title = label;
  b.setAttribute("aria-label", label);
  b.append(icon(name, 20));
  return b;
}

function buildLegendCard(): void {
  legendCard.replaceChildren();
  legendCard.classList.remove("glass");
  const panels = el("div", undefined, "corner-panels");
  legendPanel.replaceChildren(legendBox);
  legendPanel.id = "legend-body";
  settingsPanel.replaceChildren(el("h2", t("settings.heading")));
  settingsPanel.id = "settings-body";
  buildContinentalControl(settingsPanel);
  buildThresholdControl(settingsPanel);
  settingsPanel.append(hatchLegendBox);
  buildAgeMarksControl(settingsPanel);
  buildBasemapControl(settingsPanel);
  const keysBtn = el("button", undefined, "shortcuts-link");
  keysBtn.type = "button";
  keysBtn.append(el("span", t("shortcuts.heading")), el("kbd", "?"));
  keysBtn.addEventListener("click", showShortcutHelp);
  settingsPanel.append(keysBtn);
  panels.append(legendPanel, settingsPanel);
  const buttons = el("div", undefined, "corner-buttons");
  legendBtn = cornerButton("legend", t("legend.heading"));
  legendBtn.setAttribute("aria-controls", "legend-body");
  legendBtn.addEventListener("click", () => {
    setLegendOpen(legendCard.classList.contains("collapsed"));
    if (cardsOverlap()) setFlyout(null); // the window the user just opened wins
  });
  settingsBtn = cornerButton("settings", t("settings.heading"));
  settingsBtn.setAttribute("aria-controls", "settings-body");
  settingsBtn.addEventListener("click", () => {
    setSettingsOpen(!legendCard.classList.contains("settings-open"));
    if (cardsOverlap()) setFlyout(null);
  });
  // Back to the default view (user request 2026-12-09): the covered area, north up, flat.
  homeBtn = cornerButton("home", t("view.reset"));
  homeBtn.addEventListener("click", () => frameDefaultView(true));
  buttons.append(legendBtn, settingsBtn, homeBtn);
  legendCard.append(panels, buttons);
  renderLegend(legendBox);
  renderHatchLegend();
  setSettingsOpen(false);
  setLegendOpen(false);
}

/** True when the mode flyout and the open legend card cover each other (short windows). */
function cardsOverlap(): boolean {
  if (flyout.hidden) return false;
  const a = flyout.getBoundingClientRect();
  return [legendPanel, settingsPanel].some((panel) => {
    if (panel.hidden) return false;
    const b = panel.getBoundingClientRect();
    return a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  });
}

function swatch(image: ImageData, base: string): HTMLCanvasElement {
  const c = document.createElement("canvas");
  c.width = image.width;
  c.height = image.height;
  c.className = "swatch";
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = base;
  ctx.fillRect(0, 0, c.width, c.height);
  const layer = document.createElement("canvas");
  layer.width = image.width;
  layer.height = image.height;
  layer.getContext("2d")!.putImageData(image, 0, 0);
  ctx.drawImage(layer, 0, 0);
  return c;
}

// Reference basemap layers on/off by group (basemap.ts BASEMAP_GROUPS), remembered per viewer when the browser
// allows it. The former single switch ("orbis.basemap" = "off") turns every group off.
const BASEMAP_KEY = "orbis.basemap";
const basemapOn = ((): Record<BasemapGroup, boolean> => {
  const out = Object.fromEntries(Object.keys(BASEMAP_GROUPS).map((g) => [g, true])) as Record<BasemapGroup, boolean>;
  try {
    const old = localStorage.getItem(BASEMAP_KEY);
    for (const g of Object.keys(out) as BasemapGroup[]) {
      const v = localStorage.getItem(`${BASEMAP_KEY}.${g}`);
      out[g] = v === null ? old !== "off" : v !== "off";
    }
  } catch {
    /* storage blocked: everything on */
  }
  return out;
})();
function applyBasemap(): void {
  for (const g of Object.keys(basemapOn) as BasemapGroup[]) setBasemapGroupVisible(map, g, basemapOn[g]);
}

function buildBasemapControl(parent: HTMLElement): void {
  parent.append(el("h3", t("basemap.heading")));
  const grid = el("div", undefined, "toggle-grid");
  parent.append(grid);
  for (const g of Object.keys(BASEMAP_GROUPS) as BasemapGroup[]) {
    const label = el("label", undefined, "switch small");
    const box = el("input");
    box.type = "checkbox";
    box.checked = basemapOn[g];
    box.addEventListener("change", () => {
      basemapOn[g] = box.checked;
      try {
        localStorage.setItem(`${BASEMAP_KEY}.${g}`, box.checked ? "on" : "off");
      } catch {
        /* private window: the choice lasts for this visit */
      }
      setBasemapGroupVisible(map, g, box.checked);
    });
    label.append(box, el("span", undefined, "switch-track"), el("span", t(`basemap.${g}` as const)));
    label.title = t("basemap.help");
    grid.append(label);
  }
}

// Data-age marks (user request 2026-12-10, agemarks.ts): coloured outline of every country with old figures in
// the current mode, on unless the viewer turns them off in the settings (remembered when the browser allows it).
const AGE_MARKS_KEY = "orbis.agemarks";
let ageMarksOn = ((): boolean => {
  try {
    return localStorage.getItem(AGE_MARKS_KEY) !== "off";
  } catch {
    return true;
  }
})();
const ageLayers = new AgeMarkLayers(map, TILE_LAYER, (file) => devTilesUrl(file, DATA, location.origin));

async function loadAgeMarks(): Promise<void> {
  try {
    const file = (await (await fetch(devAgeUnitsUrl(DATA))).json()) as AgeUnitsFile;
    // Above the country borders, below the reference map's labels (sea names are the first of them).
    ageLayers.add(file.units, "basemap-seas");
  } catch {
    return; // no age_units.json (pipeline/build_age_units.py not run): the map works without the marks
  }
  updateAgeMarks();
}

/**
 * Reference years drawn per country unit: in each area only the topmost layer drawing that country counts (Europe's
 * municipalities cover NUTS 3 where they have figures), so the outline follows the year the viewer actually sees.
 */
function drawnYearsByUnit(): Map<string, number[]> {
  const out = new Map<string, number[]>();
  const owner = new Map<string, DrawnLayer>();
  for (const d of [...drawn].reverse()) {
    if (!d.onMap || !d.years) continue;
    const payloads = d.data.split.payloads;
    d.years.forEach((y, i) => {
      if (y === null || d.keys[i] === null) return;
      const k = unitKey(d.spec.area, payloads[i]);
      if (!k) return;
      const o = owner.get(k);
      if (o && o !== d) return;
      owner.set(k, d);
      let ys = out.get(k);
      if (!ys) out.set(k, (ys = []));
      ys.push(y);
    });
  }
  return out;
}

function updateAgeMarks(): void {
  if (!ageLayers.ready) return;
  ageLayers.update(ageMarksOn ? ageMarks(drawnYearsByUnit(), ageRef()) : new Map());
}

function buildAgeMarksControl(parent: HTMLElement): void {
  parent.append(el("h3", t("agemarks.heading")));
  const label = el("label", undefined, "switch small");
  const box = el("input");
  box.type = "checkbox";
  box.checked = ageMarksOn;
  box.addEventListener("change", () => {
    ageMarksOn = box.checked;
    try {
      localStorage.setItem(AGE_MARKS_KEY, box.checked ? "on" : "off");
    } catch {
      /* private window: the choice lasts for this visit */
    }
    updateAgeMarks();
  });
  label.append(box, el("span", undefined, "switch-track"), el("span", t("agemarks.switch")));
  label.title = t("agemarks.help");
  parent.append(label);
}

// Continental view (user decision 2026-12-07, Q144; regroup.ts), remembered per viewer when the browser allows it.
const CONTINENTAL_KEY = "orbis.continental";
try {
  setContinental(localStorage.getItem(CONTINENTAL_KEY) === "on");
} catch {
  /* storage blocked: off */
}

// The switch is shown only in the modes it changes (country of birth, nationality).
let continentalBox: HTMLElement | null = null;
function syncContinentalVisibility(): void {
  if (continentalBox) continentalBox.hidden = !continentalAppliesTo(currentKind);
}

function buildContinentalControl(parent: HTMLElement): void {
  const wrap = el("div", undefined, "continental-control");
  continentalBox = wrap;
  parent.append(wrap);
  parent = wrap;
  const heading = el("h3", t("continental.heading"));
  heading.id = "continental-heading";
  parent.append(heading);
  // Two-option segmented control (user request 2026-12-09: a modern control instead of a checkbox); the long
  // explanation stays a tooltip (user request 2026-12-07).
  const group = el("div", undefined, "seg-control");
  group.setAttribute("role", "radiogroup");
  group.setAttribute("aria-labelledby", heading.id);
  group.title = t("continental.help");
  const options: [boolean, string][] = [[false, t("continental.by_country")], [true, t("continental.by_continent")]];
  const buttons = options.map(([on, text]) => {
    const b = el("button", text);
    b.type = "button";
    b.setAttribute("role", "radio");
    b.addEventListener("click", () => {
      if (isContinental() === on) return;
      setContinental(on);
      try {
        localStorage.setItem(CONTINENTAL_KEY, on ? "on" : "off");
      } catch {
        /* private window: the choice lasts for this visit */
      }
      sync();
      renderLegend(legendBox);
      scheduleRepaint();
      refreshDetailSoon();
    });
    return [on, b] as const;
  });
  const sync = () => { for (const [on, b] of buttons) b.setAttribute("aria-checked", String(isContinental() === on)); };
  sync();
  group.append(...buttons.map(([, b]) => b));
  parent.append(group);
  syncContinentalVisibility();
}

function buildThresholdControl(parent: HTMLElement): void {
  const heading = el("h3", t("threshold.heading"));
  heading.id = "threshold-heading";
  const label = el("label", undefined, "range");
  const slider = el("input");
  slider.setAttribute("aria-labelledby", heading.id);
  slider.setAttribute("aria-description", t("threshold.help"));
  slider.type = "range";
  slider.min = String(THRESHOLD_MIN);
  slider.max = String(THRESHOLD_MAX);
  slider.step = String(THRESHOLD_STEP);
  slider.value = String(threshold);
  const out = el("output", formatPercent(threshold));
  slider.addEventListener("input", () => {
    threshold = clampThreshold(Number(slider.value));
    out.textContent = formatPercent(threshold);
    slider.setAttribute("aria-valuetext", out.textContent);
    renderHatchLegend();
    scheduleRepaint();
  });
  slider.setAttribute("aria-valuetext", out.textContent ?? "");
  label.append(slider, out);
  label.title = t("threshold.help");
  parent.append(heading, label);
}

/** Colour families of every variable drawn now (one mode mixes several census variables, Q47). */
function legendFamilies(): [string, string][] {
  const used = new Set<string>();
  for (const d of drawn) for (const k of d.keys) if (k) used.add(k);
  if (used.size === 0) for (const a of AREAS) kindKeys(currentKind, a.id).forEach((k) => used.add(k));
  const seen = new Map<string, string>();
  for (const k of used) for (const [label, color] of familiesFor(k)) if (!seen.has(label)) seen.set(label, color);
  return [...seen.entries()].sort((a, b) => a[0].localeCompare(b[0]));
}

/**
 * Legend section naming the countries whose own colour is on screen now (people born there or holding its
 * citizenship, or the country itself in a country-of-birth list), e.g. Canada's pink: the largest areas of the map
 * use these colours, which the family list alone cannot name. Rebuilt when the map settles, while the legend is open.
 */
const nationLegend = el("div", undefined, "legend-nations");
/** Colour families of the current mode (renderLegend); only those on screen are listed (updateNationLegend). */
const familyLegend = el("div", undefined, "legend-families");
let familyItems: [string, string][] = [];
const NATION_LEGEND_MAX = 8;
let nationLegendKey = "";
// Set by a pan, zoom, mode or level change: the next "idle" recounts the colours on screen. Hover highlights also
// end in "idle", and recounting every rendered feature there made the map lag under the mouse.
let nationLegendDirty = true;
function updateNationLegend(): void {
  if (legendCard.classList.contains("collapsed")) return;
  const layers = drawn.filter((d) => d.onMap && map.getLayer(`${d.id}-fill`));
  // How much each colour is on screen: regions filled with it count 1, regions hatched with it 0.5.
  const weight = new Map<string, number>();
  const add = (c: string, w: number): void => void weight.set(c, (weight.get(c) ?? 0) + w);
  if (layers.length) {
    const byLayer = new Map(layers.map((d) => [`${d.id}-fill`, d]));
    for (const f of map.queryRenderedFeatures({ layers: [...byLayer.keys()] })) {
      const st = typeof f.id === "number" ? byLayer.get(f.layer.id)?.state[f.id] : undefined;
      if (!st || !st.v) continue;
      add(st.fill.toLowerCase(), 1);
      const hatch = st.pattern.match(/^hatch:(#[0-9a-f]{6}):/i);
      if (hatch) add(hatch[1].toLowerCase(), 0.5);
    }
  }
  // Families: only those whose colour is on screen (about 50 in Ethnicity would not fit without a scrollbar); all of
  // them while nothing is drawn yet.
  const shownFamilies = familyItems.filter(([, color]) => weight.has(color.toLowerCase()));
  const families = weight.size && shownFamilies.length ? shownFamilies : familyItems;
  // Most present first; the long tail of a world view is folded ("zoom in to see them").
  const all = nationsWithColors(new Set(weight.keys())).sort((a, b) => (weight.get(b[1]) ?? 0) - (weight.get(a[1]) ?? 0));
  const nations = all.slice(0, NATION_LEGEND_MAX);
  const more = all.length - nations.length;
  const key = nations.map(([id]) => id).join(",") + `+${more}|` + families.map(([label]) => label).join(",");
  if (key === nationLegendKey) return;
  nationLegendKey = key;
  familyLegend.replaceChildren(...families.map(([label, color]) => {
    const d = el("div", undefined, "legend-row");
    const sw = el("span", undefined, "swatch");
    sw.style.background = color;
    d.append(sw, el("span", label));
    return highlightRow(d, color, label);
  }));
  nationLegend.replaceChildren();
  nationLegend.hidden = nations.length === 0;
  if (!nations.length) {
    fitLegend();
    return;
  }
  nationLegend.append(el("p", t("legend.nations"), "legend-text"));
  const grid = el("div", undefined, "legend-families");
  for (const [id, color] of nations) {
    const d = el("div", undefined, "legend-row");
    const sw = el("span", undefined, "swatch");
    sw.style.background = color;
    const name = nationName(id, tMaybe(`nation.${id}`));
    d.append(sw, el("span", name));
    grid.append(highlightRow(d, color, name));
  }
  nationLegend.append(grid);
  if (more > 0) nationLegend.append(el("p", t("legend.nations_more").replace("{n}", String(more)), "legend-text"));
  fitLegend();
}

/**
 * Interactive legend (UI review 2026-12-10): hovering a colour dims every region not filled with it, a click keeps
 * it (click again, Escape or another mode to let go). Only fill opacity changes: colours, data and hatching rules
 * stay as they are, and hatches are only dimmed so the highlighted fills stand out.
 */
let legendHover: string | null = null;
let legendPinned: string | null = null;
let legendHighlightShown: string | null = null;
function legendHighlightPaint(d: DrawnLayer): void {
  const c = legendHighlightShown;
  if (!map.getLayer(`${d.id}-fill`)) return;
  map.setPaintProperty(`${d.id}-fill`, "fill-opacity",
    c ? ["case", ["==", ["downcase", ["to-string", ["coalesce", ["feature-state", "fill"], ""]]], c], 1, LEGEND_DIM] : 1);
  if (map.getLayer(`${d.id}-hatch`)) map.setPaintProperty(`${d.id}-hatch`, "fill-opacity", c ? ["*", LEGEND_DIM, HATCH_OPACITY] : HATCH_OPACITY);
}
const LEGEND_DIM = 0.18;
function syncLegendHighlight(): void {
  const next = legendHover ?? legendPinned;
  if (next === legendHighlightShown) return;
  legendHighlightShown = next;
  for (const d of drawn) if (d.onMap) legendHighlightPaint(d);
  for (const row of legendBox.querySelectorAll<HTMLElement>(".legend-row[data-color]")) {
    row.classList.toggle("lit", row.dataset.color === next);
    row.setAttribute("aria-pressed", String(row.dataset.color === legendPinned));
  }
}
function setLegendHighlight(color: string | null): void {
  legendHover = null;
  legendPinned = color;
  syncLegendHighlight();
}
function highlightRow(row: HTMLElement, color: string, label: string): HTMLElement {
  const c = color.toLowerCase();
  row.dataset.color = c;
  row.classList.add("interactive");
  row.tabIndex = 0;
  row.setAttribute("role", "button");
  row.setAttribute("aria-pressed", String(legendPinned === c));
  row.setAttribute("aria-label", label);
  row.title = t("legend.pin");
  row.classList.toggle("lit", legendHighlightShown === c);
  row.addEventListener("pointerenter", () => { legendHover = c; syncLegendHighlight(); });
  row.addEventListener("pointerleave", () => { legendHover = null; syncLegendHighlight(); });
  const toggle = (): void => { legendPinned = legendPinned === c ? null : c; syncLegendHighlight(); };
  row.addEventListener("click", toggle);
  row.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" && e.key !== " ") return;
    e.preventDefault();
    toggle();
  });
  return row;
}

function renderLegend(legend: HTMLElement): void {
  setLegendHighlight(null);
  legend.replaceChildren();
  legend.append(el("h2", t("legend.heading")));
  const row = (text: string, ...swatches: HTMLElement[]): void => {
    const d = el("div", undefined, swatches.length ? "legend-row" : "legend-row legend-text");
    d.append(...swatches, el("span", text));
    legend.append(d);
  };
  if (focus && focus.kind === currentKind) {
    // Group view: a ramp from 0 % to the largest share drawn, and the way back to the majority view.
    const f = focus;
    legend.append(el("p", t("focus.title").replace("{group}", f.label), "legend-focus-title"));
    const ramp = el("div", undefined, "legend-focus-ramp");
    ramp.style.background = `linear-gradient(90deg, ${FOCUS_ZERO}, ${[0.05, 0.25, 0.5, 1].map((x) => focusColor(f.color, x * f.max, f.max)).join(", ")})`;
    const scale = el("div", undefined, "legend-focus-scale");
    scale.append(el("span", "0 %"), el("span", formatShare(f.max)));
    legend.append(ramp, scale);
    row(t("focus.notlisted_legend"), swatch(drawNoDataHatch(), NODATA_BASE_COLOR));
    const back = el("button", t("focus.clear"), "legend-focus-clear");
    back.type = "button";
    back.addEventListener("click", () => {
      focus = null;
      selectKind(currentKind);
    });
    legend.append(back);
    fitLegend();
    return;
  }
  legend.append(yearsLegendRow);
  row(t("legend.majority"));
  // The generic "own colour" swatch is replaced by the actual countries in view (nationLegend below).
  familyItems = legendFamilies().filter(([label]) => label !== NATION_FAMILY_LABEL);
  familyLegend.replaceChildren();
  legend.append(familyLegend, nationLegend);
  nationLegendKey = "";
  updateNationLegend();
  // "No data" and "not covered" side by side (short legend, no inner scrollbar: user request 2026-12-07).
  const grey = el("div", undefined, "legend-families legend-grey");
  for (const [text, sw] of [[t("legend.nodata"), swatch(drawNoDataHatch(), NODATA_BASE_COLOR)],
    [t("legend.notcovered"), swatch(drawNotCoveredHatch(), NOT_COVERED_BASE_COLOR)]] as const) {
    const d = el("div", undefined, "legend-row");
    d.append(sw, el("span", text));
    grey.append(d);
  }
  legend.append(grey);
  fitLegend();
}

/** Hatch legend of the settings window: how the hatching grows with the threshold picked (updates live). */
function renderHatchLegend(): void {
  hatchLegendBox.replaceChildren();
  const ramp = el("div", undefined, "legend-ramp");
  ramp.title = t("legend.hatch").replace("{share}", formatPercent(threshold));
  for (const step of hatchSteps(threshold)) {
    const wrap = el("figure");
    wrap.style.opacity = String(step.opacity);
    wrap.append(swatch(drawHatch(LEGEND_SAMPLE.hatch, step.level), LEGEND_SAMPLE.fill), el("figcaption", formatPercent(step.fromShare)));
    ramp.append(wrap);
  }
  hatchLegendBox.append(ramp);
}

/**
 * Keyboard shortcuts (shortcuts.ts, user request 2026-12-10): number keys pick the modes of the current group as the
 * rail lists them, letters open the timeline, legend, settings, search and this help window.
 */
let helpDialog: HTMLDialogElement | null = null;
function showShortcutHelp(): void {
  if (!helpDialog) {
    const d = document.createElement("dialog");
    d.className = "shortcut-help glass";
    d.setAttribute("aria-labelledby", "shortcut-help-title");
    const head = el("div", undefined, "shortcut-help-head");
    const title = el("h2", t("shortcuts.heading"));
    title.id = "shortcut-help-title";
    const close = iconButton("close", t("panel.close"), "icon-btn");
    close.addEventListener("click", () => d.close());
    head.append(title, close);
    const list = el("dl");
    for (const [keys, text] of SHORTCUT_HELP) {
      const dt = el("dt");
      keys.forEach((k, i) => {
        if (i) dt.append(" ");
        dt.append(k === "…" ? el("span", "…", "kbd-sep") : el("kbd", k));
      });
      list.append(dt, el("dd", t(text as MessageKey)));
    }
    d.append(head, list);
    // A click on the backdrop (outside the window's box) closes it.
    d.addEventListener("click", (e) => {
      const r = d.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close();
    });
    document.body.append(d);
    helpDialog = d;
  }
  if (helpDialog.open) helpDialog.close();
  else helpDialog.showModal();
}

function runShortcut(a: ShortcutAction): boolean {
  switch (a.type) {
    case "mode": {
      const kind = groupOfKind(currentKind).kinds[a.index];
      if (!kind) return false;
      if (kind !== currentKind || focus) {
        focus = null;
        selectVariant(kind, null);
        setFlyout(null);
      }
      return true;
    }
    case "group": {
      const i = MODE_GROUPS.findIndex((g) => g.id === railGroup);
      for (let k = 1; k < MODE_GROUPS.length; k++) {
        const g = MODE_GROUPS[(i + k) % MODE_GROUPS.length];
        if (!g.kinds.length) continue;
        setFlyout(null);
        selectVariant(g.kinds[0], null);
        return true;
      }
      return false;
    }
    case "year": {
      // The slider's range is worked out only while the timeline is open: open it first (at the newest year).
      const from = timelineOpen ? asOf : null;
      if (!timelineOpen) {
        setTimelineOpen(true);
        updateTimeline();
      }
      if (timelineRange && timelineRange.min < timelineRange.max) setAsOf(steppedYear(from, a.step, timelineRange));
      return true;
    }
    case "timeline":
      setTimelineOpen(!timelineOpen);
      return true;
    case "legend":
      legendBtn?.click();
      return true;
    case "settings":
      settingsBtn?.click();
      return true;
    case "home":
      homeBtn?.click();
      return true;
    case "search": {
      const input = document.querySelector<HTMLInputElement>("#topbar .search-field input");
      if (!input) return false;
      input.focus();
      input.select();
      return true;
    }
    case "help":
      showShortcutHelp();
      return true;
  }
}
document.addEventListener("keydown", (e) => {
  if (e.defaultPrevented || e.repeat && !(e.key === "," || e.key === "." || e.key === "[" || e.key === "]")) return;
  if (helpDialog?.open && e.key !== "?") return;
  const action = shortcutFor(e, isTyping(e.target as HTMLElement | null));
  if (action && runShortcut(action)) e.preventDefault();
});

/** Region panel: slides in from the right; on small screens a bottom sheet with a drag handle. */
function buildDetailHandle(): HTMLButtonElement {
  const handle = el("button", undefined, "sheet-handle");
  handle.type = "button";
  handle.setAttribute("aria-label", t("panel.handle"));
  handle.title = t("panel.handle");
  let startY: number | null = null;
  handle.addEventListener("pointerdown", (e) => {
    startY = e.clientY;
    handle.setPointerCapture(e.pointerId);
  });
  handle.addEventListener("pointerup", (e) => {
    if (startY === null) return;
    const next = sheetAfterDrag(sheetState, e.clientY - startY);
    startY = null;
    if (next === "closed") closeDetail();
    else setSheet(next);
  });
  handle.addEventListener("pointercancel", () => void (startY = null));
  // Keyboard: Enter/Space toggles peek/full (a pointer tap does the same through pointerup).
  handle.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" && e.key !== " ") return;
    e.preventDefault();
    setSheet(sheetAfterDrag(sheetState, 0));
  });
  return handle;
}

/**
 * Long variable descriptions (up to eight lines) pushed the breakdown out of view, worst in the mobile sheet: show two
 * lines and a toggle for the rest (visual review 2026-11-28). The full text stays in the DOM for screen readers.
 */
function clampLong(dd: HTMLElement): void {
  dd.classList.add("clamp");
  requestAnimationFrame(() => {
    if (dd.scrollHeight <= dd.clientHeight + 1) {
      dd.classList.remove("clamp");
      return;
    }
    const more = el("button", t("panel.more"), "more");
    more.type = "button";
    more.setAttribute("aria-expanded", "false");
    more.addEventListener("click", () => {
      const open = !dd.classList.toggle("clamp");
      more.textContent = t(open ? "panel.less" : "panel.more");
      more.setAttribute("aria-expanded", String(open));
    });
    const row = el("dd", undefined, "more-row");
    row.append(more);
    dd.after(row);
  });
}

/** Breakdowns longer than this get a filter box in the region panel. */
const FILTER_MIN_ROWS = 15;

/** Region panel; `foundPlace` = the searched place this region contains (search for a place drawn inside it). */
function showDetail(props: Record<string, unknown>, layer: DrawnLayer, id: number, foundPlace?: string, quiet = false): void {
  const box = detailBox;
  selected = markFeature(selected, { source: layer.id, id }, "sel");
  openRegion = props.region_id != null ? { file: layer.data.file, id: String(props.region_id) } : undefined;
  syncUrl();
  const key = layer.keys[id] ?? kindKeys(currentKind, layer.spec.area)[0] ?? "";
  const mode = areaMode(layer.spec.area, key) ?? fallbackMode();
  const variable = modeVariable(key);
  // Foreign-only sources: shares of the region's total population when it is known (user request 2026-11-26).
  // Timeline (Q84): the figures valid at the year picked; those published after it are not shown ("no data yet").
  const at = propsAt(layer.data, id, key);
  const parsed = parsePayload(at[key]);
  const future = !!layer.future?.[id];
  const regionPop = populationFor(props, parsed);
  const denominator = sharesOfPopulation(!!nativeSpec(parsed?.source_id, key)?.foreign_only, regionPop?.value);
  // The people the table does not cover get a figure (population minus those counted) only when the official
  // population has the same reference year as the table (user decision 2026-12-07).
  const restFigure = !!regionPop && typeof parsed?.year === "number" && regionPop.year === parsed.year;
  const model = panelModel(future ? null : at[key], (sid, c) => categoryLabel(sid, variable, c), denominator,
    restLabel(parsed?.source_id), restFigure, homeContinentOf(at[key]));
  box.replaceChildren();
  const head = el("div", undefined, "detail-head");
  const titles = el("div");
  const name = String(props.name_en || props.name || props.region_id);
  const title = el("h2", name);
  titles.append(title, el("p", t(mode.label), "detail-mode"));
  // Data age (user decisions 2026-12-07): the heading's background takes the age colour (green when less than two
  // years old), with a line saying how old the data is.
  const age = future ? null : ageLevel(model.year, ageRef());
  // Start-of-timeline fallback: figures newer than the timeline year (a 2001 census at 2000), said in a note below.
  const later = !future && timelineOpen && asOf !== null && model.year !== null && model.year > asOf;
  head.classList.toggle("aged", !!age);
  if (age) {
    head.style.setProperty("--age", age.color);
    // On the timeline the age is counted from the timeline year, so the sentence names it (a 2023 census seen at
    // 2023 is not "less than 2 years old" today). No sentence for figures that did not exist yet (the note says it).
    if (!later) {
      const sentence = timelineOpen && asOf !== null
        ? t(`${age.label}_asof` as MessageKey).replace("{year}", String(asOf))
        : t(age.label as MessageKey);
      titles.append(el("p", sentence, "detail-age"));
    }
  } else head.style.removeProperty("--age");
  if (foundPlace && foundPlace !== name) titles.append(el("p", t("search.found_in").replace("{place}", foundPlace), "detail-found"));
  const close = iconButton("close", t("panel.close"), "icon-btn");
  close.addEventListener("click", closeDetail);
  head.append(titles, close);
  box.append(buildDetailHandle(), head);
  const scroll = el("div", undefined, "detail-body");
  // Compact layout (user request 2026-11-30): the two key facts as cards, then variable and source in small
  // print (always visible), then the breakdown as one-line rows with the share bar behind each row.
  const facts = el("div", undefined, "detail-facts");
  const fact = (label: string, value: string | Node, sub?: string | Node): void => {
    const card = el("div", undefined, "fact");
    card.append(el("span", label, "fact-label"), el("span", undefined, "fact-value"));
    (card.lastElementChild as HTMLElement).append(value);
    if (sub !== undefined) {
      card.append(el("span", undefined, "fact-sub"));
      (card.lastElementChild as HTMLElement).append(sub);
    }
    facts.append(card);
  };
  const sourceLink = (sourceId: string, text: string): HTMLAnchorElement => {
    const link = el("a", text) as HTMLAnchorElement;
    link.setAttribute("href", `${import.meta.env.BASE_URL}sources.html#${sourceAnchor(sourceId)}`);
    link.setAttribute("target", "_blank");
    link.setAttribute("rel", "noopener");
    return link;
  };
  // F2 (Q58.3): total population from the official population statistic, its own year and source; for a
  // foreign-only table, the population of the table's own date when there is one (population_match).
  const pop = regionPop ?? populationOf(props);
  if (pop) fact(t("population.label"), formatCount(pop.value), sourceLink(pop.sourceId, populationWhen(pop)));
  if (model.year !== null) {
    fact(t("panel.year"), String(model.year), sourceKind(model.sourceId, model.year));
  }
  if (facts.childElementCount) scroll.append(facts);
  const regionIdForBar = typeof props.region_id === "string" ? props.region_id : undefined;
  if (!future && !model.noData && !CLASSIFICATION_KEYS.has(key)) {
    const bar = compositionBar(model, (r) => (r.rest
      ? homeNationColor(model.sourceId ?? undefined, regionIdForBar) ?? "transparent"
      : colorFor(key, r.raw ?? "", model.sourceId ?? undefined, regionIdForBar)));
    if (bar) scroll.append(bar);
  }
  const yearsRow = regionYearsRow(props, layer, model.year, key);
  if (yearsRow) scroll.append(yearsRow);
  // The region's older years live in the mode's history file, otherwise fetched only once the timeline opens: fetch
  // it now so the year list is complete from the first click (user report 2026-12-07), then redraw the panel.
  const pendingHistory = kindKeys(currentKind, layer.spec.area)
    .filter((k) => layer.data.historyModes.has(k) && !layer.data.loadedHistory.has(k));
  if (pendingHistory.length) void Promise.all(pendingHistory.map((k) => ensureHistory(layer.data, k))).then(refreshDetailSoon);
  const dl = el("dl", undefined, "detail-meta");
  dl.append(el("dt", t("panel.variable")), el("dd", t(mode.variableLabel)));
  clampLong(dl.lastElementChild as HTMLElement);
  if (model.sourceId) {
    // Readable title linked to the source's card on the sources page (the id stays in the link).
    const title = SOURCE_TITLES.get(model.sourceId) ?? model.sourceId;
    dl.append(el("dt", t("panel.source")), el("dd", undefined, "one-line"));
    (dl.lastElementChild as HTMLElement).title = title;
    (dl.lastElementChild as HTMLElement).append(sourceLink(model.sourceId, title));
  }
  const notes = notesFor(model.sourceId, variable, layer.spec.level.id, String(props.region_id ?? ""));
  if (mode.note && !notes.includes(mode.note)) notes.unshift(mode.note);
  if (model.ofPopulation && !model.noData) {
    notes.unshift(model.rows.some((r) => r.derived) ? "panel.ofpopulation_derived" : "panel.ofpopulation");
  }
  if (future) {
    scroll.append(el("p", notYetText(parsed?.year, "timeline.notyet_panel", "timeline.onlyold_panel"), "note"));
  } else if (model.noData) {
    scroll.append(el("p", t("panel.nodata"), "note"));
  } else {
    if (later) {
      scroll.append(el("p", t("timeline.after_panel").replace("{year}", String(asOf)).replace("{real}", String(model.year)), "note"));
    }
    // Figures on today's region whose territory then differed slightly (user decision 2026-12-10).
    const change = territoryChange(model.sourceId, String(props.region_id ?? ""), model.year);
    if (change) {
      scroll.append(el("p", t("panel.territory").replace("{year}", String(model.year)).replace("{change}", change), "note"));
    }
    // A historic unit: the region as the source published it, no longer one of today's regions.
    if (props.historic === true && model.year !== null) {
      scroll.append(el("p", t("panel.historic_unit").replace("{year}", String(model.year)), "note"));
    }
    // One line here; the full explanation goes first in "About this data".
    if (model.ofPopulation) {
      scroll.append(el("p", regionPop?.matched
        ? t("panel.ofpopulation_matched").replace("{when}", populationWhen(regionPop)).replace("{count}", formatCount(regionPop.value))
        : t("panel.ofpopulation_short"), "note"));
    }
    const table = el("table", undefined, "breakdown");
    const head = el("tr");
    const classOnly = CLASSIFICATION_KEYS.has(key);
    const cols = classOnly
      ? (["panel.category"] as const)
      : model.ofPopulation
      ? (["panel.category", "panel.share_population", "panel.share_counted", "panel.count"] as const)
      : (["panel.category", "panel.share", "panel.count"] as const);
    for (const key of cols) {
      const th = el("th", t(key));
      th.setAttribute("scope", "col");
      head.append(th);
    }
    table.append(head);
    const regionId = typeof props.region_id === "string" ? props.region_id : undefined;
    const rows: [HTMLElement, string][] = [];
    for (const r of model.rows) {
      const tr = el("tr", undefined, r.rest ? "rest-row" : undefined);
      // Category with its map colour; a bar of its share behind the row (complete breakdown, order as published).
      const color = r.rest
        ? homeNationColor(model.sourceId ?? undefined, regionId) ?? "transparent"
        : colorFor(key, r.raw ?? "", model.sourceId ?? undefined, regionId);
      tr.style.setProperty("--c", color);
      tr.style.setProperty("--w", `${Math.max(0, Math.min(1, r.fraction)) * 100}%`);
      const cat = el("td", undefined, "cat");
      cat.title = r.derived ? `${r.category}: ${t(r.rest ? "panel.rest_derived" : "panel.home_derived")}` : r.category;
      cat.append(el("span", undefined, "sw"), el("span", r.category, "name"));
      tr.append(cat);
      if (classOnly) {
        table.append(tr);
        rows.push([tr, fold(r.category)]);
        continue;
      }
      tr.append(el("td", r.share, "share"));
      if (r.groupShare !== undefined) tr.append(el("td", r.groupShare, "count"));
      tr.append(el("td", r.value, "count"));
      table.append(tr);
      rows.push([tr, fold(r.category)]);
    }
    // Long breakdowns (U.S. ancestry lists over a hundred groups): a filter box, nothing hidden by default.
    if (rows.length > FILTER_MIN_ROWS) {
      const filter = el("input", undefined, "breakdown-filter") as HTMLInputElement;
      filter.type = "search";
      filter.placeholder = t("panel.filter").replace("{n}", String(rows.length));
      filter.setAttribute("aria-label", filter.placeholder);
      const none = el("p", t("panel.filter_none"), "note");
      none.hidden = true;
      filter.addEventListener("input", () => {
        const q = fold(filter.value.trim());
        let shown = 0;
        for (const [tr, name] of rows) {
          const hit = !q || name.includes(q);
          tr.hidden = !hit;
          if (hit) shown++;
        }
        none.hidden = shown > 0;
      });
      scroll.append(filter, none);
    }
    scroll.append(table);
  }
  // Source notes after the breakdown, folded, so the figures come first (visual review 2026-11-24).
  if (notes.length) {
    const about = el("details", undefined, "about");
    about.append(el("summary", t("panel.about")));
    for (const note of notes) about.append(el("p", t(note), "note"));
    scroll.append(about);
  }
  // Variable and source last, under the breakdown and its notes (user request 2026-12-07).
  scroll.append(dl);
  box.append(scroll);
  if (sheetState === "closed") {
    const active = document.activeElement;
    focusBeforeDetail = active instanceof HTMLElement && active !== document.body ? active : null;
    setSheet("peek");
  }
  scroll.scrollTop = 0;
  if (!quiet) box.focus({ preventScroll: true });
}

/**
 * Timeline (Q84): the years with figures for this region in the current mode (every variable it may draw), as
 * buttons that move the timeline there; the year drawn now is marked. Absent when the region has a single year.
 */
function regionYearsRow(props: Record<string, unknown>, layer: DrawnLayer, shown: number | null, shownKey: string): HTMLElement | null {
  // The same region in every boundary version of the level (NUTS 2021 for the Eurostat census, NUTS 2024 national).
  const { payloads } = layer.data.split;
  const same = props.region_id == null ? [payloads.indexOf(props)]
    : payloads.flatMap((p, k) => (p.region_id === props.region_id ? [k] : []));
  const keys = kindKeys(currentKind, layer.spec.area);
  const all = same.flatMap((i) => keys.flatMap((k) => (i >= 0
    ? [layer.data.cache.get(i, k, payloads[i][k]), ...(layer.data.history.get(k)?.[i] ?? [])] : [])));
  const years = regionYears(all);
  if (years.length < 2) return null;
  const row = el("div", undefined, "detail-years");
  // Classification modes (form of government): the periods of each class, not every year (user report 2026-12-10).
  // Only the variable on screen: another classification of the same mode (a variant) has its own periods.
  const classKey = CLASSIFICATION_KEYS.has(shownKey) ? shownKey : undefined;
  const periods = classKey ? classPeriods(same.flatMap((i) => (i >= 0
    ? [layer.data.cache.get(i, classKey, payloads[i][classKey]), ...(layer.data.history.get(classKey)?.[i] ?? [])] : []))) : [];
  row.append(el("span", t(periods.length ? "timeline.region_periods" : "timeline.region_years"), "fact-label"));
  const sourceId = all.find((p) => p && !p.nodata)?.source_id ?? null;
  const chips = years.map((y) => ({ y, title: t("timeline.goto").replace("{year}", String(y)) }));
  row.classList.add("detail-years-track");
  if (!periods.length) {
    row.append(yearTrackElement(years, shown, chips));
    return row;
  }
  // Classification modes: the same year track, its line coloured by the class of each period (map colours), so a
  // change of regime shows as a change of colour; under it, the periods with their class (user request 2026-12-10).
  const regionId = typeof props.region_id === "string" ? props.region_id : undefined;
  const bands = periods.map((p) => ({
    ...p,
    label: categoryLabel(sourceId, modeVariable(classKey!), p.category),
    color: colorFor(classKey!, p.category, sourceId ?? undefined, regionId),
  }));
  row.append(yearTrackElement(years, shown, chips, bands));
  const list = el("div", undefined, "period-list");
  for (const b of bands) {
    const item = el("button", undefined, "period-item");
    item.type = "button";
    item.style.setProperty("--c", b.color);
    item.setAttribute("aria-pressed", String(shown !== null && shown >= b.from && shown <= b.to));
    item.title = t("timeline.goto").replace("{year}", String(b.to));
    item.append(el("span", undefined, "sw"), el("span", b.from === b.to ? String(b.from) : `${b.from}–${b.to}`, "period-years"),
      el("span", b.label, "period-name"));
    item.addEventListener("click", () => goToRegionYear(b.to, years[0]));
    list.append(item);
  }
  row.append(list);
  return row;
}

/** Move the timeline to a year of the open region; its newest year is today's view (age counted from now). */
function goToRegionYear(y: number, newest: number): void {
  if (y === newest) {
    setAsOf(null);
    refreshDetailSoon();
    return;
  }
  if (!timelineOpen) {
    timelineOpen = true;
    syncTimelineBox();
  }
  setAsOf(y);
  if (asOf === null) refreshDetailSoon();
}

/**
 * Years with figures as dots on one time axis (UI review 2026-12-10: the row of up to 26 year buttons pushed the
 * breakdown down): from the timeline's first year to today, the year drawn now labelled and highlighted. Every dot
 * stays a button with its year as name, so keyboard and screen readers reach each one as before.
 */
function yearTrackElement(years: number[], shown: number | null, chips: { y: number; title: string }[],
  bands: { from: number; to: number; label: string; color: string }[] = []): HTMLElement {
  const track = yearTrack(years, START_YEAR, new Date().getFullYear());
  const wrap = el("div", undefined, "year-track");
  const line = el("div", undefined, "year-track-line");
  wrap.append(line);
  // Coloured periods (classification modes): each band from its first year to the next period's first year (or
  // its own last year), with a tick where a new period starts.
  if (bands.length) {
    wrap.classList.add("banded");
    const sorted = [...bands].sort((a, b) => a.from - b.from);
    sorted.forEach((b, k) => {
      const end = sorted[k + 1]?.from ?? b.to;
      const band = el("span", undefined, k > 0 ? "year-band change" : "year-band");
      band.style.setProperty("--x", String(track.at(b.from)));
      band.style.setProperty("--w", String(Math.max(track.at(end) - track.at(b.from), 0.012)));
      band.style.setProperty("--c", b.color);
      band.title = `${b.from === b.to ? b.from : `${b.from}–${b.to}`} · ${b.label}`;
      line.append(band);
    });
  }
  const label = (y: number, cls: string): HTMLElement => {
    const s = el("span", String(y), `year-track-label ${cls}`);
    s.style.setProperty("--x", String(track.at(y)));
    s.setAttribute("aria-hidden", "true");
    return s;
  };
  for (const c of [...chips].sort((a, b) => a.y - b.y)) {
    const b = el("button", undefined, "year-dot");
    b.type = "button";
    b.style.setProperty("--x", String(track.at(c.y)));
    b.setAttribute("aria-label", String(c.y));
    b.setAttribute("aria-pressed", String(c.y === shown));
    b.title = `${c.y} · ${c.title}`;
    b.addEventListener("click", () => goToRegionYear(c.y, years[0]));
    line.append(b);
  }
  // The year drawn now is labelled under its dot; an end label it would overlap is left out.
  const now = shown !== null && years.includes(shown) ? track.at(shown) : null;
  // Coloured periods: the first year of each change is labelled under its tick, unless a label would overlap.
  const taken = [now].filter((x): x is number => x !== null);
  const free = (x: number) => taken.every((o) => Math.abs(o - x) > 0.13);
  if ((now === null || now > 0.14)) taken.push(0);
  if ((now === null || now < 0.86)) taken.push(1);
  const changes = [...bands].sort((a, b) => a.from - b.from).slice(1).map((b) => b.from)
    .filter((y) => y !== shown).filter((y) => {
      const x = track.at(y);
      if (!free(x)) return false;
      taken.push(x);
      return true;
    });
  if (now === null || now > 0.14) wrap.append(label(track.min, "start"));
  if (now === null || now < 0.86) wrap.append(label(track.max, "end"));
  for (const y of changes) wrap.append(label(y, "change"));
  if (now !== null) wrap.append(label(shown!, "now"));
  return wrap;
}

/** Composition bar of the region panel (panel.ts compositionSegments): each segment in its map colour. */
function compositionBar(model: PanelModel, colorOf: (r: PanelModel["rows"][number]) => string): HTMLElement | null {
  const { segments, small } = compositionSegments(model.rows);
  if (!segments.length) return null;
  const bar = el("div", undefined, "composition");
  bar.setAttribute("role", "img");
  const named = segments.slice(0, 3).map((s) => `${model.rows[s.row].category} ${model.rows[s.row].share}`);
  bar.setAttribute("aria-label", named.join(", "));
  for (const s of segments) {
    const r = model.rows[s.row];
    const seg = el("span", undefined, "composition-seg");
    seg.style.setProperty("--c", colorOf(r));
    seg.style.flexBasis = `${s.fraction * 100}%`;
    seg.title = `${r.category}: ${r.share}`;
    bar.append(seg);
  }
  if (small > 0) {
    const tail = el("span", undefined, "composition-seg composition-small");
    tail.style.flexBasis = `${small * 100}%`;
    tail.title = t("panel.composition_small").replace("{share}", formatShare(small));
    bar.append(tail);
  }
  return bar;
}

/** Whether a screen point is on a lake (drawn as water above the regions: no tooltip or panel there). */
function onLake(point: { x: number; y: number }): boolean {
  return !!map.getLayer(LAKES_LAYER) && map.queryRenderedFeatures([point.x, point.y], { layers: [LAKES_LAYER] }).length > 0;
}

/** Data region drawn under a point (the topmost drawn one), with its layer. */
function regionAt(point: { x: number; y: number }): { id: number; props: Record<string, unknown>; layer: DrawnLayer } | null {
  if (onLake(point)) return null;
  // Features not drawn in the current mode stay in the tiles (transparent, feature-state): skip them.
  const find = (layers: DrawnLayer[]) => {
    const ids = layers.map((d) => `${d.id}-fill`).filter((id) => map.getLayer(id));
    if (!ids.length) return null;
    for (const f of map.queryRenderedFeatures([point.x, point.y], { layers: ids })) {
      const l = layers.find((d) => f.layer.id === `${d.id}-fill`);
      if (!l || typeof f.id !== "number" || l.keys[f.id] == null) continue;
      // Full properties (names, breakdowns) stay on the main thread (R6).
      const props = l.data.split.payloads[f.id];
      if (props) return { id: f.id, props, layer: l };
    }
    return null;
  };
  // One query over every drawn layer: MapLibre returns the features top first, so where a coarser level is drawn
  // under a finer one (Spain's provinces under its municipalities, for the countries without municipal figures)
  // the region on top, the one the viewer sees, wins. (Checking the last layer hit first returned the province
  // under the municipality: user report 2026-12-07, Alcobendas.)
  return find(drawn);
}

function worldAt(point: { x: number; y: number }): MapGeoJSONFeature | undefined {
  if (onLake(point)) return undefined;
  return map.queryRenderedFeatures([point.x, point.y], { layers: ["world-fill"] })[0];
}

/** Start fetching a level's properties and one mode's breakdowns (no drawing). */
function prefetch(level: WorldLevel, kind: ModeKind): Promise<unknown> {
  return Promise.all(
    layersFor(level).map((spec) => loadCollection(spec.level.file).then((data) => ensureKind([{ data, area: spec.area }], kind))),
  );
}

/** Resolves when the browser is idle and the map is not moving (background work must not cost frames). */
function whenIdle(): Promise<void> {
  return new Promise((resolve) => {
    const wait = () => {
      if (map.isMoving()) {
        map.once("moveend", () => setTimeout(wait, 300));
        return;
      }
      if ("requestIdleCallback" in window) requestIdleCallback(() => resolve(), { timeout: 2000 });
      else setTimeout(resolve, 50);
    };
    wait();
  });
}

/**
 * Once the first map is drawn, fetch the other modes' breakdowns of the drawn levels (R6): one file at a time,
 * each when the browser is idle and the map still, so parsing a large file never lands in the middle of a pan.
 */
async function prefetchOtherKinds(): Promise<void> {
  for (const kind of MODE_KINDS) {
    if (kind === currentKind) continue;
    for (const d of [...drawn]) {
      for (const key of kindKeys(kind, d.spec.area)) {
        if (!d.data.modes.has(key) || d.data.loadedModes.has(key)) continue;
        await whenIdle();
        await ensureMode(d.data, key);
      }
    }
  }
}

// The page itself never scrolls (overflow: hidden), but focusing a control that sticks out of a narrow window (the
// search box in the top bar) still scrolled it sideways, shifting the whole map: put it back at once.
window.addEventListener("scroll", () => {
  if (window.scrollX || window.scrollY) window.scrollTo(0, 0);
});

// R6: the default level's data is fetched while the map style and world background load.
void prefetch(currentLevel, currentKind);

map.on("load", async () => {
  map.addImage(NODATA_PATTERN_ID, drawNoDataHatch(), { pixelRatio: PATTERN_RATIO });
  registered.add(NODATA_PATTERN_ID);
  map.addImage(NOT_COVERED_PATTERN_ID, drawNotCoveredHatch(), { pixelRatio: PATTERN_RATIO });
  registered.add(NOT_COVERED_PATTERN_ID);
  ensurePattern(`hatch:${NODATA_HATCH_COLOR}:${NODATA_HATCH_LEVEL}`, NODATA_HATCH_COLOR, NODATA_HATCH_LEVEL);
  // World background: "no data" for covered countries without a data layer, "not covered" elsewhere.
  map.addSource(WORLD_SOURCE, { type: "geojson", data: devGeojsonUrl(WORLD_FILE, DATA) });
  const covered: ExpressionSpecification = ["==", ["get", "coverage"], "no_data"];
  // Sea depth and a soft glow along the coasts, under every land fill (user request 2026-12-10, basemap.ts).
  // The glow is the world outline drawn wide and blurred: the land covers its inner half and the shared land borders.
  addBasemapDepth(map);
  const glow = BASEMAP.coastGlow;
  const glowWidth = ["interpolate", ["exponential", 1.4], ["zoom"], ...glow.width.flat()] as unknown as ExpressionSpecification;
  map.addLayer({
    id: "basemap-coast-glow",
    type: "line",
    source: WORLD_SOURCE,
    // Gone past zoom 8: the 1:10m world outline no longer matches the detailed coasts there, and the wide blurred line
    // over every coast is the costliest part of the sea to draw.
    maxzoom: 8,
    layout: { "line-join": "round" },
    paint: {
      "line-color": glow.color,
      "line-opacity": ["interpolate", ["linear"], ["zoom"], 6.5, glow.opacity, 8, 0] as unknown as ExpressionSpecification,
      "line-width": glowWidth,
      "line-blur": glowWidth,
    },
  });
  map.addLayer({
    id: "world-fill",
    type: "fill",
    source: WORLD_SOURCE,
    paint: { "fill-color": ["case", covered, NODATA_BASE_COLOR, NOT_COVERED_BASE_COLOR] },
  });
  map.addLayer({
    id: "world-hatch",
    type: "fill",
    source: WORLD_SOURCE,
    paint: { "fill-pattern": ["case", covered, NODATA_PATTERN_ID, NOT_COVERED_PATTERN_ID] },
  });
  map.addLayer({ id: "world-outline", type: "line", source: WORLD_SOURCE, paint: worldOutlinePaint() });
  // Reference basemap (Zoom Earth style, basemap.ts): relief and built-up areas over every region fill.
  addBasemapUnder(map);
  // Region layers are inserted below this one (addRegionLayers), so lakes stay on top of every level.
  map.addSource(LAKES_SOURCE, { type: "geojson", data: devGeojsonUrl(LAKES_FILE, DATA) });
  map.addLayer({ id: LAKES_LAYER, type: "fill", source: LAKES_SOURCE, paint: { "fill-color": LAKE_COLOR } });
  addBasemapOver(map);
  // Country borders above the lakes and every region level (those are inserted below the lakes).
  map.addSource(BORDERS_SOURCE, { type: "geojson", data: devGeojsonUrl(BORDERS_FILE, DATA) });
  map.addLayer({ id: "borders-casing", type: "line", source: BORDERS_SOURCE, layout: { "line-join": "round", "line-cap": "round" },
    paint: countryBorderPaint("casing") as never });
  map.addLayer({ id: "borders-core", type: "line", source: BORDERS_SOURCE, layout: { "line-join": "round", "line-cap": "round" },
    paint: countryBorderPaint("core") as never });
  addBasemapLabels(map);
  void loadAgeMarks();
  applyBasemap();
  // Credits stay folded into the (i) button until the viewer opens them: MapLibre unfolds them on every new
  // source credit (the basemap's arrive while it loads), so the open state is ours (`attrib-open`, style.css).
  const attrib = document.querySelector(".maplibregl-ctrl-attrib");
  attrib?.querySelector(".maplibregl-ctrl-attrib-button")?.addEventListener("click", () => attrib.classList.toggle("attrib-open"));
  map.on("click", (e) => {
    const hit = regionAt(e.point);
    if (hit) showDetail(hit.props, hit.layer, hit.id);
  });
  const hover = new Popup({ closeButton: false, closeOnClick: false, className: "region-tooltip", maxWidth: "320px" });
  // Performance: rebuild the tooltip only when the hovered region or the mode changes; otherwise just move it.
  // Its four lines are built once and only their text changes (no new DOM per region).
  let hoverKey = "";
  const tipBox = document.createElement("div");
  // Heading (region and mode), whose background shows the data age.
  const tipHead = document.createElement("div");
  tipHead.className = "tt-head";
  tipBox.append(tipHead);
  const tipLines = ["tt-region", "tt-mode", "tt-pop", "tt-detail", "tt-toptitle"].map((cls, i) => {
    const line = document.createElement("div");
    line.className = cls;
    (i < 2 ? tipHead : tipBox).append(line);
    return line;
  });
  // Largest groups (top 5 + "Other"), rebuilt per region, at the end.
  const tipTop = document.createElement("div");
  tipTop.className = "tt-top";
  tipLines[4].after(tipTop);
  hover.setDOMContent(tipBox);
  const showTop = (rows: TooltipRow[]): void => {
    tipTop.replaceChildren(...rows.map((r) => {
      const row = document.createElement("div");
      row.className = r.color ? "tt-row chip" : "tt-row";
      if (r.color) row.style.setProperty("--chip", r.color);
      const label = document.createElement("span");
      label.textContent = r.label;
      const share = document.createElement("span");
      share.className = "tt-share";
      share.textContent = r.share;
      row.append(label, share);
      return row;
    }));
    tipTop.hidden = rows.length === 0;
  };
  const showTooltip = (lines: [string, string][], at: Parameters<Popup["setLngLat"]>[0], chip?: string, ageColor?: string, top: TooltipRow[] = []): void => {
    for (const line of tipLines) {
      const text = lines.find(([cls]) => cls === line.className)?.[1];
      line.textContent = text ?? "";
      line.hidden = text === undefined;
    }
    // Colour of the largest group next to its name (same colour as on the map).
    const detailLine = tipLines[3];
    detailLine.classList.toggle("chip", !!chip);
    if (chip) detailLine.style.setProperty("--chip", chip);
    tipHead.classList.toggle("aged", !!ageColor);
    if (ageColor) tipHead.style.setProperty("--age", ageColor);
    showTop(top);
    hover.setLngLat(at);
    if (!hover.isOpen()) hover.addTo(map);
  };
  const clearHover = (): void => {
    hovered = markFeature(hovered, null, "hover");
    hoverKey = "";
    hover.remove();
  };
  hideTooltip = clearHover;
  // Performance: at most one lookup per frame (the latest pointer position; mice report up to 1000 moves/s), and
  // none while the map is dragged or zoomed (the tooltip would only trail the pointer, and every lookup decodes
  // tile features on the main thread). The hover comes back with the next move once the map stops.
  let pendingMove: MapMouseEvent | null = null;
  map.on("movestart", () => {
    pendingMove = null;
    clearHover();
    map.getCanvas().style.cursor = "";
  });
  map.on("mousemove", (e) => {
    // Touch-only screens: a tap opens the region panel (same details, year and source), so no hover tooltip
    // is left floating over the map behind it.
    if (NO_HOVER.matches || map.isMoving()) return;
    if (pendingMove === null) requestAnimationFrame(() => {
      const ev = pendingMove;
      pendingMove = null;
      if (ev && !map.isMoving()) onHover(ev);
    });
    pendingMove = e;
  });
  const onHover = (e: MapMouseEvent): void => {
    const hit = regionAt(e.point);
    hovered = markFeature(hovered, hit ? { source: hit.layer.id, id: hit.id } : null, "hover");
    const world = hit ? undefined : worldAt(e.point);
    const props = hit?.props ?? world?.properties;
    map.getCanvas().style.cursor = hit ? "pointer" : "";
    if (!props) {
      hoverKey = "";
      hover.remove();
      return;
    }
    const key = hit
      ? `${hit.layer.id}|${hit.id}|${hit.layer.keys[hit.id]}|${threshold}|${timelineOpen}|${asOf}|${isContinental()}`
      : `world|${String(props.adm0)}`;
    if (key === hoverKey && hover.isOpen()) {
      hover.setLngLat(e.lngLat);
      return;
    }
    hoverKey = key;
    if (hit) {
      const tipMode = areaMode(hit.layer.spec.area, hit.layer.keys[hit.id]) ?? fallbackMode();
      const future = !!hit.layer.future?.[hit.id];
      const at = propsAt(hit.layer.data, hit.id, hit.layer.keys[hit.id]);
      const m = tooltipModel(future ? { ...at, [tipMode.key]: null } : at, tipMode);
      if (future) m.detail = notYetText(parsePayload(at[tipMode.key])?.year, "timeline.notyet", "timeline.onlyold");
      const tipPayload = parsePayload(at[tipMode.key]);
      const age = future || !tipPayload || tipPayload.nodata ? null : ageLevel(tipPayload.year, ageRef());
      const fs = focus ? focusShares[drawn.indexOf(hit.layer)]?.[hit.id] : undefined;
      if (focus && fs !== undefined) {
        m.detail = fs ? t("focus.tooltip").replace("{group}", focus.label).replace("{share}", formatShare(fs.share))
          : t("focus.notlisted").replace("{group}", focus.label);
        m.color = fs ? focusColor(focus.color, fs.share, focus.max) : NODATA_BASE_COLOR;
      }
      const pop = populationOf(props);
      // With the top groups listed, the "Largest group" line is left out (it is the first row); focus mode keeps it.
      const listed = !focus && !future && m.top.length > 0;
      // Population right under the heading (user request 2026-12-07), then the largest groups.
      showTooltip([["tt-region", m.region], ["tt-mode", m.mode], ...(pop ? [["tt-pop", populationShort(pop)] as [string, string]] : []),
        ...(listed ? [] : [["tt-detail", m.detail] as [string, string]]),
        ...(listed && m.topTitle ? [["tt-toptitle", m.topTitle] as [string, string]] : [])], e.lngLat, listed ? undefined : m.color,
        age?.color, listed ? m.top : []);
    } else {
      const status = props.coverage === "no_data" ? t("legend.nodata") : t("tooltip.notcovered");
      showTooltip([["tt-region", String(props.name ?? "")], ["tt-detail", status]], e.lngLat);
    }
  };
  map.on("mouseout", () => {
    pendingMove = null;
    clearHover();
  });
  buildTopBar();
  buildModeRail();
  buildLegendCard();
  buildTimeline();
  showSoftwareNotice();
  await loadLevel(currentLevel);
  reopenLinkedRegion();
  // A link opened in a tab already showing the map only changes the hash (no reload): apply its mode, level and
  // region too, not just the position MapLibre reads (our own updates use replaceState, which fires no event).
  window.addEventListener("hashchange", () => void applyHash());
  // After every pan, zoom, mode or level change, once the tiles are drawn (not after hover repaints).
  map.on("moveend", () => void (nationLegendDirty = true));
  map.on("idle", () => {
    if (!nationLegendDirty) return;
    nationLegendDirty = false;
    updateNationLegend();
  });
  map.once("idle", () => void prefetchOtherKinds());
  if (PERF) {
    // Frames per second while panning 60 degrees east for 3 s (R6 measurement).
    (window as unknown as { measureFps: () => Promise<number> }).measureFps = () =>
      new Promise((resolve) => {
        let frames = 0;
        const count = (): void => void frames++;
        map.on("render", count);
        const start = map.getCenter();
        map.easeTo({ center: [start.lng + 60, start.lat], duration: 3000, easing: (x) => x });
        map.once("moveend", () => {
          map.off("render", count);
          const fps = frames / 3;
          console.info(`[perf] ${fps.toFixed(1)} fps while panning`);
          map.jumpTo({ center: start });
          resolve(fps);
        });
      });
  }
});
