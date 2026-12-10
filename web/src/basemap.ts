/**
 * Reference basemap drawn over the census colours (user request 2026-11-29: "replicate Zoom Earth's temperature
 * view... topography, cities, rivers, lagoons, lakes and roads, in every map mode"): a discreet monochrome layer on
 * top of the region fills, as Zoom Earth lays its relief, water, roads and place names over the temperature field.
 *
 *   below the region outlines   relief shading (hillshade), built-up areas
 *   above the lakes             water bodies, rivers, roads
 *   on top of everything        country and place names
 *
 * Sources (no API key; attributions shown by MapLibre and on the sources page):
 *   - OpenFreeMap vector tiles (OpenMapTiles schema, OpenStreetMap data, ODbL): water, waterways, roads, land use,
 *     place names.
 *   - Label glyphs: Inter (OFL-1.1), the interface's own font, built by pipeline/build_map_glyphs.py into
 *     web/public/fonts (user request 2026-12-09: place names in the same letters as the map-mode names).
 *   - Terrain Tiles on AWS Open Data (Mapzen terrarium encoding: SRTM, GMTED2010, ETOPO1 and others): elevation for
 *     the relief shading.
 * They are only a visual reference: no figure of the map comes from them. Every colour, width and zoom range is a
 * design decision (CLAUDE.md, Q8), gathered here to be easy to change.
 */
import type { ExpressionSpecification, Map as MapLibreMap } from "maplibre-gl";
import { t } from "./i18n.ts";

/** Self-hosted glyphs; MapLibre wants an absolute URL template (the braces must stay unencoded). */
const appBase = (import.meta.env?.BASE_URL ?? "/").replace(/\/?$/, "/");
const origin = typeof location === "undefined" ? "" : location.origin;

export const BASEMAP = {
  glyphs: `${origin}${appBase}fonts/{fontstack}/{range}.pbf`,
  vectorTileJson: "https://tiles.openfreemap.org/planet",
  demTiles: "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",
  demMaxZoom: 12,
  fontRegular: ["Inter-SemiBold"], // same weight as the map-mode names (style.css .rail-label)
  fontBold: ["Inter-Bold"],
  fontItalic: ["Inter-MediumItalic"],
  relief: {
    exaggeration: 0.5,
    shadow: "rgba(0, 0, 0, 0.6)",
    highlight: "rgba(255, 255, 255, 0.22)",
    accent: "rgba(0, 0, 0, 0.3)",
  },
  urban: { color: "#0b1118", opacity: [[8, 0.05], [11, 0.12], [14, 0.16]] as [number, number][] },
  /** Open sea over the relief (the elevation tiles also shade the sea floor): the map's water colour (main.ts). */
  sea: "#1d3f62",
  /**
   * Sea depth (user request 2026-12-10: "the ocean is too empty and dull"): the elevation tiles' sea floor
   * (ETOPO1 and others) coloured from light shelf water to the dark abyss, drawn under the land. Metres -> colour.
   */
  depth: [
    [-8000, "#0c2138"], [-5000, "#122c49"], [-3500, "#17365a"], [-2000, "#1d3f62"],
    // Flat from -150 m up: the elevation tiles are noisy near sea level (shallow inland seas such as the northern
    // Caspian came out in visible blocks, user report 2026-12-10); the coastal glow gives the light edge instead.
    [-1000, "#22486e"], [-400, "#28537c"], [-150, "#2e5e8b"], [0, "#2e5e8b"],
  ] as [number, string][],
  /** Soft light band of water along every coast (world outline drawn wide and blurred under the land, main.ts). */
  coastGlow: {
    color: "#7fb4e0",
    opacity: 0.5,
    width: [[0, 6], [3, 12], [6, 20], [8, 24]] as [number, number][],
  },
  water: "#28537c",
  river: "#2f5f8d",
  road: "rgba(12, 17, 24, 0.27)",
  // Labels: white text with a soft, wide, translucent shadow instead of a hard dark outline (design 2026-12-09).
  label: { color: "#ffffff", halo: "rgba(4, 10, 20, 0.38)", countryColor: "rgba(255, 255, 255, 0.78)", waterColor: "#a9cbe8" },
};

const VECTOR = "basemap";
const DEM = "basemap-dem";
/** First basemap layer: every region fill and hatch goes below it (main.ts addRegionLayers). */
export const RELIEF_LAYER = "basemap-relief";
const UNDER = ["basemap-depth", "basemap-coast-glow", RELIEF_LAYER, "basemap-urban"];
const OVER = ["basemap-water", "basemap-rivers", "basemap-roads"];
const LABELS = ["basemap-seas", "basemap-countries", "basemap-city-dots", "basemap-places"];
export const BASEMAP_LAYERS = [...UNDER, ...OVER, ...LABELS];

const zoomRamp = (stops: [number, number][]): ExpressionSpecification =>
  ["interpolate", ["linear"], ["zoom"], ...stops.flat()] as unknown as ExpressionSpecification;
const name: ExpressionSpecification = ["coalesce", ["get", "name:en"], ["get", "name_en"], ["get", "name"]];
const classIn = (...classes: string[]): ExpressionSpecification => ["in", ["get", "class"], ["literal", classes]];

/** Retries of the vector TileJSON when the tile host does not answer the first time (seen once in a few loads). */
const TILEJSON_RETRIES = [2000, 6000, 15000];

function addSources(map: MapLibreMap): void {
  if (map.getSource(VECTOR)) return;
  let attempt = 0;
  map.on("error", (e: { sourceId?: string; error?: { message?: string } }) => {
    if (e.sourceId !== VECTOR || attempt >= TILEJSON_RETRIES.length) return;
    if (!String(e.error?.message ?? "").includes(BASEMAP.vectorTileJson)) return; // tile errors retry by themselves
    setTimeout(() => {
      const src = map.getSource(VECTOR) as { setUrl?: (url: string) => void } | undefined;
      src?.setUrl?.(BASEMAP.vectorTileJson);
    }, TILEJSON_RETRIES[attempt++]);
  });
  map.addSource(VECTOR, { type: "vector", url: BASEMAP.vectorTileJson, attribution: t("attribution.basemap") });
  map.addSource(DEM, {
    type: "raster-dem",
    tiles: [BASEMAP.demTiles],
    tileSize: 256,
    encoding: "terrarium",
    maxzoom: BASEMAP.demMaxZoom,
    attribution: t("attribution.terrain"),
  });
}

export const DEPTH_LAYER = "basemap-depth";
/** Sea depth colours: the lowest basemap layer, right above the background and below every land fill. */
export function addBasemapDepth(map: MapLibreMap, before?: string): void {
  addSources(map);
  map.addLayer({
    id: DEPTH_LAYER,
    type: "color-relief",
    source: DEM,
    paint: {
      "color-relief-color": ["interpolate", ["linear"], ["elevation"], ...BASEMAP.depth.flat()] as unknown as ExpressionSpecification,
    },
  }, before);
}

/** Relief and built-up areas: call before the region layers' anchor (lakes) exists, right above the world layers. */
export function addBasemapUnder(map: MapLibreMap, before?: string): void {
  addSources(map);
  const r = BASEMAP.relief;
  map.addLayer({
    id: RELIEF_LAYER,
    type: "hillshade",
    source: DEM,
    minzoom: 3,
    paint: {
      "hillshade-exaggeration": r.exaggeration,
      "hillshade-shadow-color": r.shadow,
      "hillshade-highlight-color": r.highlight,
      "hillshade-accent-color": r.accent,
      "hillshade-illumination-anchor": "map",
    },
  }, before);
  map.addLayer({
    id: "basemap-urban",
    type: "fill",
    source: VECTOR,
    "source-layer": "landuse",
    minzoom: 8,
    filter: classIn("residential", "suburb", "neighbourhood", "commercial", "industrial", "retail"),
    paint: { "fill-color": BASEMAP.urban.color, "fill-opacity": zoomRamp(BASEMAP.urban.opacity), "fill-antialias": false },
  }, before);
}

/** Water bodies, rivers and roads, above the region outlines and the lakes. */
export function addBasemapOver(map: MapLibreMap, before?: string): void {
  addSources(map);
  map.addLayer({
    id: "basemap-water",
    type: "fill",
    source: VECTOR,
    "source-layer": "water",
    minzoom: 5,
    // The open sea is the map background; OpenStreetMap's lakes, reservoirs, lagoons and wide rivers go over the regions.
    filter: ["!=", ["get", "class"], "ocean"],
    paint: { "fill-color": BASEMAP.water },
  }, before);
  map.addLayer({
    id: "basemap-rivers",
    type: "line",
    source: VECTOR,
    "source-layer": "waterway",
    minzoom: 5,
    filter: ["all", ["!=", ["get", "brunnel"], "tunnel"],
      ["any", ["==", ["get", "class"], "river"],
        ["all", ["==", ["get", "class"], "canal"], [">=", ["zoom"], 9]],
        ["all", ["==", ["get", "class"], "stream"], [">=", ["zoom"], 11]]]],
    layout: { "line-join": "round", "line-cap": "round" },
    paint: {
      "line-color": BASEMAP.river,
      "line-width": ["interpolate", ["linear"], ["zoom"],
        5, ["match", ["get", "class"], "river", 0.6, 0.3],
        10, ["match", ["get", "class"], "river", 1.4, 0.6],
        14, ["match", ["get", "class"], "river", 3, 1.2]],
    },
  }, before);
  map.addLayer({
    id: "basemap-roads",
    type: "line",
    source: VECTOR,
    "source-layer": "transportation",
    minzoom: 5,
    filter: ["any",
      classIn("motorway", "trunk"),
      ["all", ["==", ["get", "class"], "primary"], [">=", ["zoom"], 7]],
      ["all", ["==", ["get", "class"], "secondary"], [">=", ["zoom"], 9]],
      ["all", ["==", ["get", "class"], "tertiary"], [">=", ["zoom"], 10]],
      ["all", classIn("minor", "service"), [">=", ["zoom"], 12]]],
    layout: { "line-join": "round", "line-cap": "round" },
    paint: {
      "line-color": BASEMAP.road,
      "line-width": ["interpolate", ["linear"], ["zoom"],
        5, ["match", ["get", "class"], ["motorway", "trunk"], 0.4, 0.25],
        10, ["match", ["get", "class"], ["motorway", "trunk"], 1, "primary", 0.8, 0.5],
        14, ["match", ["get", "class"], ["motorway", "trunk"], 2.2, "primary", 1.8, ["secondary", "tertiary"], 1.2, 0.6]],
    },
  }, before);
}

/** Country, sea and place names, on top of every layer. */
export function addBasemapLabels(map: MapLibreMap): void {
  addSources(map);
  const l = BASEMAP.label;
  const halo = { "text-halo-color": l.halo, "text-halo-width": 1.6, "text-halo-blur": 1.6 };
  map.addLayer({
    id: "basemap-seas",
    type: "symbol",
    source: VECTOR,
    "source-layer": "water_name",
    minzoom: 3,
    filter: ["any", classIn("ocean", "sea", "bay", "strait"), ["all", ["==", ["get", "class"], "lake"], [">=", ["zoom"], 8]]],
    layout: {
      "text-field": name,
      "text-font": BASEMAP.fontItalic,
      "text-size": zoomRamp([[3, 10], [8, 12.5]]),
      "text-letter-spacing": 0.08,
      "text-max-width": 6,
    },
    paint: { "text-color": l.waterColor, "text-opacity": 0.85, "text-halo-color": "rgba(4, 16, 30, 0.3)", "text-halo-width": 1.2, "text-halo-blur": 1.2 },
  });
  map.addLayer({
    id: "basemap-countries",
    type: "symbol",
    source: VECTOR,
    "source-layer": "place",
    minzoom: 2.5,
    maxzoom: 6.5,
    filter: ["==", ["get", "class"], "country"],
    layout: {
      "text-field": name,
      "text-font": BASEMAP.fontBold,
      "text-transform": "uppercase",
      "text-letter-spacing": 0.3,
      "text-size": zoomRamp([[3, 9], [6, 11.5]]),
      "text-max-width": 8,
      "text-padding": 6,
    },
    paint: { "text-color": l.countryColor, ...halo },
  });
  // Small dots mark the cities while their names sit beside them (overview zooms), as on modern web maps.
  const dots = ["all", ["==", ["get", "class"], "city"], ["<=", ["coalesce", ["get", "rank"], 99], 10]] as unknown as ExpressionSpecification;
  map.addLayer({
    id: "basemap-city-dots",
    type: "circle",
    source: VECTOR,
    "source-layer": "place",
    minzoom: 4,
    maxzoom: 9,
    filter: dots,
    paint: {
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, ["case", ["==", ["get", "capital"], 2], 2.8, 2], 8, ["case", ["==", ["get", "capital"], 2], 3.6, 2.8]],
      "circle-color": l.color,
      "circle-stroke-color": "rgba(4, 10, 20, 0.35)",
      "circle-stroke-width": 2,
      "circle-stroke-opacity": 0.6,
    },
  });
  map.addLayer({
    id: "basemap-places",
    type: "symbol",
    source: VECTOR,
    "source-layer": "place",
    minzoom: 4,
    filter: ["any",
      ["all", ["==", ["get", "class"], "city"], ["any", [">=", ["zoom"], 6], ["<=", ["coalesce", ["get", "rank"], 99], 4]]],
      ["all", ["==", ["get", "class"], "town"], [">=", ["zoom"], 8]],
      ["all", ["==", ["get", "class"], "village"], [">=", ["zoom"], 11]]],
    layout: {
      "text-field": name,
      "text-font": ["case",
        ["==", ["get", "capital"], 2], ["literal", BASEMAP.fontBold],
        ["literal", BASEMAP.fontRegular]],
      "text-size": ["interpolate", ["linear"], ["zoom"],
        4, ["match", ["get", "class"], "city", ["case", ["<=", ["coalesce", ["get", "rank"], 99], 2], 12, 10.5], 9],
        8, ["match", ["get", "class"], "city", ["case", ["<=", ["coalesce", ["get", "rank"], 99], 3], 15, 13], "town", 11.5, 10.5],
        12, ["match", ["get", "class"], "city", 18, "town", 14, 12]],
      "symbol-sort-key": ["+", ["match", ["get", "class"], "city", 0, "town", 100, 200], ["coalesce", ["get", "rank"], 99]],
      // Beside the dot while the dots are drawn, centred on the place afterwards.
      "text-variable-anchor": ["left", "right", "top", "bottom"],
      "text-radial-offset": ["step", ["zoom"], ["case", dots, 0.55, 0], 9, 0] as unknown as ExpressionSpecification,
      "text-justify": "auto",
      "text-max-width": 8,
      "text-padding": 4,
      "text-letter-spacing": 0.02,
    },
    paint: { "text-color": l.color, ...halo,
      "text-opacity": ["match", ["get", "class"], "village", 0.85, 1] },
  });
}

/** Basemap layers by the switch that shows them in the settings window (user decision 2026-12-07). */
export const BASEMAP_GROUPS = {
  terrain: [RELIEF_LAYER, "basemap-urban"],
  water: ["basemap-depth", "basemap-coast-glow", "basemap-water", "basemap-rivers", "basemap-seas"],
  roads: ["basemap-roads"],
  places: ["basemap-countries", "basemap-city-dots", "basemap-places"],
} as const;
export type BasemapGroup = keyof typeof BASEMAP_GROUPS;

export function setBasemapVisible(map: MapLibreMap, visible: boolean): void {
  for (const id of BASEMAP_LAYERS) {
    if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", visible ? "visible" : "none");
  }
}

/** Shows or hides one group of basemap layers. */
export function setBasemapGroupVisible(map: MapLibreMap, group: BasemapGroup, visible: boolean): void {
  for (const id of BASEMAP_GROUPS[group]) {
    if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", visible ? "visible" : "none");
  }
}
