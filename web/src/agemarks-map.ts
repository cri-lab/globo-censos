/**
 * Map layers of the data-age marks (agemarks.ts): a coloured outline around every country with old figures, drawn
 * from the country-level vector tiles through feature-state, and a badge with the year at the country's badge point.
 * The outlines sit above the country borders and below the reference map's labels; the badges above everything.
 */
import type { ExpressionSpecification, GeoJSONSource, Map as MapLibreMap } from "maplibre-gl";
import { AGE_MARKS, type AgeMark, type AgeUnit } from "./agemarks.ts";

const BADGE_SOURCE = "age-badges";
const BADGE_LAYER = "age-badges";
const PILL_RATIO = 2;

/** Rounded badge background in one colour, stretchable around the text (icon-text-fit). */
function pillImage(color: string): { data: ImageData; options: Record<string, unknown> } {
  const r = 7 * PILL_RATIO;
  const w = 4 * r;
  const h = 2 * r + 2;
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const ctx = c.getContext("2d")!;
  const lw = 1.5 * PILL_RATIO;
  ctx.beginPath();
  ctx.roundRect(lw / 2, lw / 2, w - lw, h - lw, r - lw / 2);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.lineWidth = lw;
  ctx.strokeStyle = AGE_MARKS.casing_color;
  ctx.stroke();
  return {
    data: ctx.getImageData(0, 0, w, h),
    options: { pixelRatio: PILL_RATIO, stretchX: [[r, w - r]], stretchY: [[r, h - r]], content: [r, r / 2, w - r, h - r / 2] },
  };
}

export class AgeMarkLayers {
  private units: AgeUnit[] = [];
  private files: string[] = [];
  /** Per file: feature index -> colour currently set in feature-state. */
  private state = new Map<string, Map<number, string>>();

  private map: MapLibreMap;
  private tileLayer: string;
  private tilesUrl: (file: string) => string;
  private font: string[];

  constructor(map: MapLibreMap, tileLayer: string, tilesUrl: (file: string) => string, font: string[]) {
    this.map = map;
    this.tileLayer = tileLayer;
    this.tilesUrl = tilesUrl;
    this.font = font;
  }

  get ready(): boolean {
    return this.units.length > 0;
  }

  private sourceId(file: string): string {
    return `age-${file}`;
  }

  /** Add the layers (once, after the style has loaded), below `before` when it exists. */
  add(units: AgeUnit[], before?: string): void {
    this.units = units;
    this.files = [...new Set(units.flatMap((u) => u.members.map((m) => m[0])))];
    const map = this.map;
    const at = before && map.getLayer(before) ? before : undefined;
    const stops = (extra: number) => AGE_MARKS.outline_width.flatMap(([z, w]) => [z, w + extra]);
    const aged: ExpressionSpecification = ["boolean", ["feature-state", "aged"], false];
    for (const file of this.files) {
      const id = this.sourceId(file);
      map.addSource(id, { type: "vector", url: this.tilesUrl(file) });
      const common = { type: "line" as const, source: id, "source-layer": this.tileLayer,
        layout: { "line-join": "round" as const, "line-cap": "round" as const } };
      map.addLayer({ ...common, id: `${id}-casing`, paint: {
        "line-color": AGE_MARKS.casing_color,
        "line-width": ["interpolate", ["linear"], ["zoom"], ...stops(2.5)] as ExpressionSpecification,
        "line-opacity": ["case", aged, 1, 0],
      } }, at);
      map.addLayer({ ...common, id: `${id}-line`, paint: {
        "line-color": ["to-color", ["coalesce", ["feature-state", "color"], "rgba(0,0,0,0)"]],
        "line-width": ["interpolate", ["linear"], ["zoom"], ...stops(0)] as ExpressionSpecification,
        "line-opacity": ["case", aged, 1, 0],
      } }, at);
    }
    map.addSource(BADGE_SOURCE, { type: "geojson", data: { type: "FeatureCollection", features: [] } });
    const [z0, z1] = AGE_MARKS.badge_fade_zoom;
    const fade: ExpressionSpecification = ["interpolate", ["linear"], ["zoom"], z0, 1, z1, 0];
    map.addLayer({
      id: BADGE_LAYER,
      type: "symbol",
      source: BADGE_SOURCE,
      maxzoom: z1,
      layout: {
        "text-field": ["get", "text"],
        "text-font": this.font,
        "text-size": ["interpolate", ["linear"], ["zoom"], 2, 10.5, 6, 12.5],
        "icon-image": ["get", "pill"],
        "icon-text-fit": "both",
        "icon-text-fit-padding": [1, 4, 1, 4],
        // Badges never hide each other (Andorra beside Spain, Monaco beside France). They are the top layer, so they
        // are placed first and the reference map's place names make room for them instead of running under them.
        "text-allow-overlap": true,
        "icon-allow-overlap": true,
        "symbol-sort-key": ["get", "order"],
      },
      paint: { "text-color": AGE_MARKS.badge_text_color, "text-opacity": fade, "icon-opacity": fade },
    });
  }

  private pill(color: string): string {
    const id = `age-pill:${color}`;
    if (!this.map.hasImage(id)) {
      const p = pillImage(color);
      this.map.addImage(id, p.data, p.options);
    }
    return id;
  }

  /** Show `marks` (unit key -> mark); an empty map clears everything. */
  update(marks: Map<string, AgeMark>): void {
    if (!this.ready || !this.map.getSource(BADGE_SOURCE)) return;
    const want = new Map<string, Map<number, string>>();
    const features: { type: "Feature"; geometry: { type: "Point"; coordinates: [number, number] }; properties: Record<string, unknown> }[] = [];
    for (const u of this.units) {
      const m = marks.get(u.key);
      if (!m) continue;
      for (const [file, i] of u.members) {
        let f = want.get(file);
        if (!f) want.set(file, (f = new Map()));
        f.set(i, m.level.color);
      }
      // Older data drawn on top when badges touch.
      features.push({ type: "Feature", geometry: { type: "Point", coordinates: u.point },
        properties: { text: m.text, pill: this.pill(m.level.color), order: m.level.years } });
    }
    for (const file of this.files) {
      const source = this.sourceId(file);
      const next = want.get(file) ?? new Map<number, string>();
      const had = this.state.get(file) ?? new Map<number, string>();
      for (const [id, color] of next) {
        if (had.get(id) !== color) this.map.setFeatureState({ source, sourceLayer: this.tileLayer, id }, { aged: true, color });
      }
      for (const id of had.keys()) {
        if (!next.has(id)) this.map.setFeatureState({ source, sourceLayer: this.tileLayer, id }, { aged: false });
      }
      this.state.set(file, next);
    }
    (this.map.getSource(BADGE_SOURCE) as GeoJSONSource).setData({ type: "FeatureCollection", features });
  }
}
