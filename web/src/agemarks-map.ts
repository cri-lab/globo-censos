/**
 * Map layers of the data-age marks (agemarks.ts): a coloured outline around every country with old figures, drawn
 * from the country-level vector tiles through feature-state, above the country borders and below the reference
 * map's labels. No year badge (user review 2026-12-10: the badges covered small countries such as Liechtenstein).
 */
import type { ExpressionSpecification, Map as MapLibreMap } from "maplibre-gl";
import { AGE_MARKS, type AgeMark, type AgeUnit } from "./agemarks.ts";

export class AgeMarkLayers {
  private units: AgeUnit[] = [];
  private files: string[] = [];
  /** Per file: feature index -> colour currently set in feature-state. */
  private state = new Map<string, Map<number, string>>();

  private map: MapLibreMap;
  private tileLayer: string;
  private tilesUrl: (file: string) => string;

  constructor(map: MapLibreMap, tileLayer: string, tilesUrl: (file: string) => string) {
    this.map = map;
    this.tileLayer = tileLayer;
    this.tilesUrl = tilesUrl;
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
    // One plain line in the age colour, no dark casing (user review 2026-12-10); a little wider than the country
    // borders underneath (outline.ts COUNTRY_BORDER), so it covers them.
    const stops = AGE_MARKS.outline_width.flatMap(([z, w]) => [z, w]);
    const aged: ExpressionSpecification = ["boolean", ["feature-state", "aged"], false];
    for (const file of this.files) {
      const id = this.sourceId(file);
      map.addSource(id, { type: "vector", url: this.tilesUrl(file) });
      map.addLayer({
        id: `${id}-line`,
        type: "line",
        source: id,
        "source-layer": this.tileLayer,
        layout: { "line-join": "round", "line-cap": "round" },
        paint: {
          "line-color": ["to-color", ["coalesce", ["feature-state", "color"], "rgba(0,0,0,0)"]],
          "line-width": ["interpolate", ["linear"], ["zoom"], ...stops] as ExpressionSpecification,
          "line-opacity": ["case", aged, 1, 0],
        },
      }, at);
    }
  }

  /** Show `marks` (unit key -> mark); an empty map clears everything. */
  update(marks: Map<string, AgeMark>): void {
    if (!this.ready) return;
    const want = new Map<string, Map<number, string>>();
    for (const u of this.units) {
      const m = marks.get(u.key);
      if (!m) continue;
      for (const [file, i] of u.members) {
        let f = want.get(file);
        if (!f) want.set(file, (f = new Map()));
        f.set(i, m.level.color);
      }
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
  }
}
